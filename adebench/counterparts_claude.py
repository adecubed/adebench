"""Counterparts with Claude writing (registry entry `counterparts-claude`): the same memory, door and
mapping as adebench/counterparts.py, with one difference: who writes. There, every history item
goes in word for word through `remember`, with no model. Here, every write is one Claude Code turn,
as users run it: `claude -p --model sonnet` with the user message

    Please remember this: <text>                         (+ " (it happened on <YYYY-MM-DD>)" when dated)

and Counterparts as the only MCP server, its stdio entry point (src/adapters/mcp/bin/serve.mjs, the
`counterparts-mcp` bin) pointed at the build's store. Claude sees the server's own instructions and
tool text as installed, calls `remember` itself, and, when remember answers with neighbours and its
hint to settle an older one, may settle it in the same turn, as it would for a user. Nothing in the
message mentions this benchmark, ports, staleness or the probes. The door is unchanged: `recall
{mode: "facts"}` through the bridge, read by CounterpartsAdapter.

The turn, sealed off from the user's own Claude Code setup (the pattern of the Nemp row):
  --setting-sources ""         no user, project or local settings: no hooks, no plugins
  --strict-mcp-config          only the server in --mcp-config (one: counterparts)
  --no-session-persistence     no session folder written under ~/.claude/projects
  --tools ""                   no built-in tools (no Bash, Read, Write...): the memory's tools only
  --allowedTools mcp__counterparts   every tool of that server allowed without a prompt
  no --system-prompt, thinking at the CLI's default: Claude Code's own print mode, as Nemp's row
  every ANTHROPIC_* variable, CLAUDE_CODE_USE_BEDROCK, CLAUDE_CODE_USE_VERTEX, MAX_THINKING_TOKENS and
  CLAUDE_CODE_MAX_OUTPUT_TOKENS removed, so the CLI bills the logged-in subscription (`apiKeySource: none`)
  CLAUDE_CODE_DISABLE_AUTO_MEMORY=1   Claude Code's own auto memory off: no second memory beside this one
Every turn's init event is checked: exactly one MCP server, `counterparts`, connected; no plugin;
`apiKeySource` none. A turn that fails the check raises SealError and the run stops.

The server is the bin's script run by bun the way its sh line runs it (bun --no-env-file
--config=<pkg>/src/adapters/empty-bunfig.toml serve.mjs ...), with --dir <store>, --config <store>/../claude-code.json ({"timeZone": "UTC"},
the zone the bridge fixes; the explicit-dir guard refuses an unnamed configuration), --session (the
engine row's sessions: adebench-import for cards, facts and aliases, adebench-episode-<n> for each
episode, the adapter's session for the harness's own writes) and --scope (the same neutral label).
Its HOME (and USERPROFILE) is a folder inside the build, so the server reads no file of the user's.
Not excluded, and not testable here: hooks or settings an organisation's managed policy imposes
(none on the machine measured).

Not run, and disclosed: hooks (so no wake, no per-turn recall, no session-end write-up) and the
nightly dream. Forgetting (the probes' cleanup) goes through the bridge, as in the engine row; it is
not a write of the history.

What write_fact / import_memory return (the harness needs an id; it uses it only to clean up):
  1. the live memories that are new after the turn (SQL diff of ids, read-only), several as a list
  2. else (Claude stored nothing new: a duplicate refusal, or it chose not to) the newest live
     memory whose text contains the request's text as whole words (case, spacing and punctuation ignored)
  3. else the memory named in the turn's tool results with the most word overlap with the
     request's text, if it shares at least half its words. This can return a neighbour rather
     than the memory the turn meant; the harness then removes that neighbour in its cleanup,
     after scoring, so it can only lower a later score, never raise one
  4. else None (the harness then marks the probe ERROR)

    COUNTERPARTS_CLAUDE_MODEL   the model of the writing turn (default sonnet)
    COUNTERPARTS_CLAUDE_LOG     the JSONL every turn is appended to (default: the system temp folder,
                                adebench-counterparts-claude-turns-<build>.jsonl; never committed)
    CLAUDE_BIN                  the Claude Code CLI (default claude)
Plus the engine adapter's COUNTERPARTS_PKG, COUNTERPARTS_DATA, COUNTERPARTS_SESSION, COUNTERPARTS_SCOPE.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import time
from pathlib import Path

import tempfile

from adebench.counterparts import CounterpartsAdapter, CounterpartsError, bun_path, check_version

MODEL = os.environ.get("COUNTERPARTS_CLAUDE_MODEL", "sonnet")
SERVER = "counterparts"
SEAL = ["--setting-sources", "", "--strict-mcp-config", "--no-session-persistence", "--tools", ""]
_LIMIT = re.compile(r"usage limit|hit your limit|limit reached|rate.?limit|overloaded|\b529\b|too many requests", re.I)
# anything that would route the CLI to another account, an API key or another provider
# (every ANTHROPIC_* is dropped as well), and the knobs that would change the model's turn
_BILLING = ("CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "MAX_THINKING_TOKENS", "CLAUDE_CODE_MAX_OUTPUT_TOKENS")
_MEM = re.compile(r"mem_[0-9a-f]+")
_WORD = re.compile(r"[a-z0-9]+")


class SealError(CounterpartsError):
    """The turn was not sealed (another server, a plugin, an API key, a hook notice): the run stops."""


def claude_bin() -> str:
    return os.environ.get("CLAUDE_BIN") or shutil.which("claude") or "claude"


def request(text: str, day: str | None = None) -> str:
    """The user message of one write: a plain request, as a user asks."""
    return f"Please remember this: {text}" + (f" (it happened on {day})" if day else "")


def assert_sealed(args: list[str]) -> None:
    i = args.index("--setting-sources") if "--setting-sources" in args else -1
    if i < 0 or args[i + 1] != "":
        raise SealError('--setting-sources "" missing: the user\'s hooks would run')
    for flag in ("--strict-mcp-config", "--no-session-persistence", "--mcp-config"):
        if flag not in args:
            raise SealError(f"{flag} missing")


def claude_env(base: dict | None = None) -> dict:
    """The CLI's environment: no API key (the subscription bills), no COUNTERPARTS_* but the guard,
    nothing that names the calling session's project."""
    env = {}
    for k, v in (base if base is not None else os.environ).items():
        if k.startswith("ANTHROPIC_") or k in _BILLING or k.startswith("COUNTERPARTS_") \
                or k == "CLAUDE_PROJECT_DIR" or k.startswith("CLAUDE_CODE_SESSION"):
            continue
        env[k] = v
    env["COUNTERPARTS_REQUIRE_EXPLICIT_DIR"] = "1"
    # Claude Code's own auto memory off: otherwise the CLI makes a memory folder for the turn's
    # working directory under ~/.claude/projects (even with --no-session-persistence) and tells the
    # model about it: a second memory beside the one measured
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def check_init(init: dict | None) -> dict:
    """The seal, read off the turn's own init event."""
    if not init:
        raise SealError("no init event in the turn's output")
    servers = init.get("mcp_servers") or []
    names = [(s.get("name"), s.get("status")) for s in servers]
    if names != [(SERVER, "connected")]:
        raise SealError(f"MCP servers {names}: want exactly [({SERVER!r}, 'connected')]")
    # the CLI's own built-in plugins (path "builtin") ship inside Claude Code; any other is a user's
    users = [pl for pl in init.get("plugins") or [] if pl.get("path") != "builtin"]
    if users:
        raise SealError(f"plugins loaded: {users}")
    if init.get("apiKeySource") not in (None, "none"):
        raise SealError(f"apiKeySource {init.get('apiKeySource')!r}: an API key would bill")
    if "sonnet" in MODEL and "sonnet" not in str(init.get("model") or ""):
        raise SealError(f"model {init.get('model')!r}, asked for {MODEL}")
    tools = init.get("tools") or []
    other = [t for t in tools if not str(t).startswith(f"mcp__{SERVER}__")]
    if other:
        raise SealError(f"tools beyond the memory's: {other}")
    if f"mcp__{SERVER}__remember" not in tools:
        raise SealError("mcp__counterparts__remember not offered to the model")
    return {"model": init.get("model"), "apiKeySource": init.get("apiKeySource"), "mcp_servers": names,
            "tools": tools, "plugins": [pl.get("name") for pl in init.get("plugins") or []],
            "hooks": init.get("hooks"), "memory_paths": init.get("memory_paths"), "claude_code_version": init.get("claude_code_version"),
            "permissionMode": init.get("permissionMode")}


def parse_stream(stdout: str) -> dict:
    """The turn's stream-json: its init event, every tool call with its result, and the result event."""
    init, result, calls, by_id = None, None, [], {}
    for line in stdout.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get("type")
        if t == "system" and e.get("subtype") == "init":
            init = e
        elif t == "assistant":
            for c in (e.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    call = {"name": c.get("name"), "input": c.get("input"), "result": None, "is_error": None}
                    by_id[c.get("id")] = call
                    calls.append(call)
        elif t == "user":
            content = (e.get("message") or {}).get("content")
            for c in content if isinstance(content, list) else []:
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    cont = c.get("content")
                    if isinstance(cont, list):
                        cont = "\n".join(x.get("text", "") for x in cont if isinstance(x, dict))
                    call = by_id.get(c.get("tool_use_id"))
                    if call is not None:
                        call["result"] = str(cont or "")
                        call["is_error"] = bool(c.get("is_error"))
        elif t == "result":
            result = e
    return {"init": init, "result": result, "calls": calls}


def _norm(s: str) -> str:
    return " ".join(_WORD.findall((s or "").lower()))


class Turns:
    """One store's writing turns: the CLI call, the seal, the id diff, the log."""

    def __init__(self, pkg: str, data: str, scope: str, log: str | None = None) -> None:
        self.pkg, self.data, self.scope = pkg, os.path.abspath(data), scope
        self.base = Path(self.data).parent
        self.db = os.path.join(self.data, "counterparts.sqlite")
        # outside the store and the repository: the system temp folder, beside the runner's build logs
        self.log = log or os.environ.get("COUNTERPARTS_CLAUDE_LOG") or str(
            Path(tempfile.gettempdir()) / f"adebench-counterparts-claude-turns-{self.base.name}.jsonl")
        live = Path.home() / ".counterparts"
        if Path(self.data) == live or live in Path(self.data).parents:
            raise CounterpartsError(f"refusing a user's own store: {self.data}")

    # ── the server's launch ───────────────────────────────────────────────
    def config_path(self) -> Path:
        p = self.base / "claude-code.json"
        if not p.exists():
            self.base.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"timeZone": "UTC"}) + "\n", encoding="utf-8")
        return p

    def mcp_config(self, session: str) -> dict:
        home = self.base / "server-home"
        home.mkdir(parents=True, exist_ok=True)
        serve = str(Path(self.pkg) / "src" / "adapters" / "mcp" / "bin" / "serve.mjs")
        bunfig = str(Path(self.pkg) / "src" / "adapters" / "empty-bunfig.toml")
        bun = bun_path()
        # bun itself, as the bin's own sh line runs it (--no-env-file, the package's empty bunfig),
        # so the launch does not depend on sh or on which bun PATH finds
        return {"mcpServers": {SERVER: {
            "type": "stdio", "command": bun,
            "args": ["--no-env-file", f"--config={bunfig}", serve, "--dir", self.data, "--config", str(self.config_path()), "--session", session,
                     "--scope", self.scope],
            "env": {"COUNTERPARTS_REQUIRE_EXPLICIT_DIR": "1", "HOME": str(home), "USERPROFILE": str(home),
                    "TZ": "UTC", "PATH": os.path.dirname(bun) + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin")}}}}

    def command(self, session: str) -> list[str]:
        cfg = self.base / f"mcp-{re.sub(r'[^A-Za-z0-9_.-]+', '-', session)}.json"
        cfg.write_text(json.dumps(self.mcp_config(session), indent=1), encoding="utf-8")
        args = ["-p", "--model", MODEL, "--mcp-config", str(cfg), *SEAL,
                "--allowedTools", f"mcp__{SERVER}", "--output-format", "stream-json", "--verbose"]
        assert_sealed(args)
        return [claude_bin(), *args]

    # ── the store, read-only ──────────────────────────────────────────────
    def _sql(self, q: str, params: tuple = ()) -> list[sqlite3.Row]:
        if not os.path.exists(self.db):
            return []
        with sqlite3.connect(Path(self.db).resolve().as_uri() + "?mode=ro", uri=True, timeout=10) as conn:
            conn.row_factory = sqlite3.Row
            return list(conn.execute(q, params))

    def live_ids(self) -> set[str]:
        return {r["id"] for r in self._sql(
            "SELECT id FROM memories WHERE type='memory' AND archived=0 "
            "AND id NOT IN (SELECT memory_id FROM removal_record)")}

    def all_ids(self) -> set[str]:
        return {r["id"] for r in self._sql("SELECT id FROM memories WHERE type='memory'")}

    def resolve(self, text: str, new: list[str], calls: list[dict]) -> tuple[str | list | None, str]:
        """The pre-registered id rule (module docstring)."""
        if new:
            return (new[0] if len(new) == 1 else list(new)), "new"
        want = _norm(text)
        for r in self._sql("SELECT id, coalesce(title,'') AS title, body FROM memories WHERE type='memory' "
                           "AND archived=0 AND id NOT IN (SELECT memory_id FROM removal_record) "
                           "ORDER BY created_at DESC"):
            if want and f" {want} " in f" {_norm(r['body'])} ":
                return r["id"], "contains-text"
        named = []
        for c in calls:
            for m in _MEM.findall(c.get("result") or ""):
                if m not in named:
                    named.append(m)
        live = self.live_ids()
        words = set(want.split())
        best, score = None, 0.0
        if named and words:
            rows = {r["id"]: r for r in self._sql(
                f"SELECT id, body FROM memories WHERE id IN ({','.join('?' * len(named))})", tuple(named))}
            for m in named:
                if m in live and m in rows:
                    s = len(words & set(_norm(rows[m]["body"]).split())) / len(words)
                    if s > score:
                        best, score = m, s
        if best is not None and score >= 0.5:
            return best, f"named-overlap-{score:.2f}"
        return None, "none"

    def cwd(self) -> Path:
        """The turn's working directory, inside the build. Refused when a CLAUDE.md or .claude folder
        sits in it or any folder above it: the CLI may read those whatever --setting-sources says."""
        cwd = self.base / "cwd"
        cwd.mkdir(parents=True, exist_ok=True)
        for d in [cwd, *cwd.resolve().parents]:
            for name in ("CLAUDE.md", "CLAUDE.local.md", ".claude"):
                if (d / name).exists() and not (name == ".claude" and d == Path.home()):
                    raise SealError(f"{d / name} is above the turn's working directory")
        return cwd

    # ── one turn ──────────────────────────────────────────────────────────
    def turn(self, text: str, day: str | None, session: str, kind: str, timeout: float = 900) -> dict:
        prompt = request(text, day)
        cmd = self.command(session)
        cwd = self.cwd()
        before = self.all_ids()
        waited, attempt = 0.0, 0
        while True:
            attempt += 1
            t0 = time.perf_counter()
            p = subprocess.run(cmd, cwd=cwd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout, env=claude_env())
            ms = (time.perf_counter() - t0) * 1000
            s = parse_stream(p.stdout)
            res = s["result"] or {}
            reply = str(res.get("result") or "")
            failed = bool(res.get("is_error")) or not s["result"]
            why = reply or p.stderr[-400:]
            # a usage limit before any tool call: wait and send the same turn again (nothing was written)
            if failed and not s["calls"] and _LIMIT.search(why) and waited < 6 * 3600:
                self._append({"kind": "wait", "session": session, "why": why[:200], "attempt": attempt})
                time.sleep(600)
                waited += 600
                continue
            break
        rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "store": self.data, "kind": kind, "session": session,
               "prompt": prompt, "ms": round(ms), "exit": p.returncode, "attempts": attempt, "init": s["init"]}
        try:
            rec["seal"] = check_init(s["init"])
            if re.search(r"counterparts:(wake|recall)", reply + "".join(c.get("result") or "" for c in s["calls"])):
                raise SealError("a Counterparts hook notice reached the turn")
        except SealError as e:
            rec["seal_error"] = str(e)
            rec["stderr"] = p.stderr[-800:]
            self._append(rec)
            raise
        new = sorted(self.all_ids() - before)
        live = self.live_ids()
        new_live = [i for i in new if i in live]
        ids, how = self.resolve(text, new_live, s["calls"])
        usage = res.get("usage") or {}
        rec.update({"reply": reply, "is_error": failed, "calls": s["calls"], "new_ids": new, "new_live": new_live,
                    "ids": ids, "id_rule": how, "cost_usd": float(res.get("total_cost_usd") or 0),
                    "usage": usage, "model_usage": res.get("modelUsage"), "num_turns": res.get("num_turns"),
                    "duration_ms": res.get("duration_ms"), "stderr": p.stderr[-400:] if failed else ""})
        self._append(rec)
        if failed:
            raise CounterpartsError(f"turn failed ({kind}): {why[:300]}")
        return rec

    def _append(self, rec: dict) -> None:
        Path(self.log).parent.mkdir(parents=True, exist_ok=True)
        with open(self.log, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def totals(self) -> dict:
        n, cost, tin, tout, tcr, tcc, ms, calls = 0, 0.0, 0, 0, 0, 0, 0, {}
        models, versions, rules = set(), set(), {}
        try:
            lines = Path(self.log).read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
        for line in lines:
            r = json.loads(line)
            if r.get("store") != self.data or "cost_usd" not in r:
                continue
            n += 1
            cost += r["cost_usd"]
            u = r.get("usage") or {}
            tin += int(u.get("input_tokens") or 0)
            tout += int(u.get("output_tokens") or 0)
            tcr += int(u.get("cache_read_input_tokens") or 0)
            tcc += int(u.get("cache_creation_input_tokens") or 0)
            ms += int(r.get("ms") or 0)
            for c in r.get("calls") or []:
                calls[c.get("name")] = calls.get(c.get("name"), 0) + 1
            seal = r.get("seal") or {}
            models.add(str(seal.get("model")))
            versions.add(str(seal.get("claude_code_version")))
            rules[r.get("id_rule")] = rules.get(r.get("id_rule"), 0) + 1
        return {"turns": n, "cost_usd": round(cost, 4), "input_tokens": tin, "output_tokens": tout,
                "cache_read_tokens": tcr, "cache_creation_tokens": tcc, "turn_ms": ms, "tool_calls": calls,
                "models": sorted(models), "claude_code_versions": sorted(versions), "id_rules": rules}


class CounterpartsClaudeAdapter(CounterpartsAdapter):
    def __init__(self) -> None:
        super().__init__()
        check_version(self.pkg)
        self.turns = Turns(self.pkg, self.data, self.scope)

    def _write(self, text: str, day: str | None, kind: str):
        # the bridge is closed while Claude's server writes, and opens again at the next read: the
        # door then reads the store as the writing process left it
        if self._bridge is not None:
            self._bridge.close()
            self._bridge = None
        return self.turns.turn(text, day, self.session, kind)["ids"]

    def write_fact(self, text: str):
        return self._write(text, None, "write_fact")

    def import_memory(self, text: str, written_at: str):
        return self._write(text, str(written_at)[:10], "import_memory")

    def health_report(self) -> tuple[dict, list[str]]:
        measures, notes = super().health_report()
        measures["model_on_write"] = f"claude -p --model {MODEL} (Claude Code print mode), one turn per write"
        measures.update({f"claude_{k}": v for k, v in self.turns.totals().items()})
        notes = [n for n in notes if "neither runs here" not in n] + [
            "every write is a Claude Code turn: Claude decides what to store and whether to settle an older memory",
            "hooks off and no nightly dream: the session start, per-turn recall and the night's settling do not run"]
        return measures, notes
