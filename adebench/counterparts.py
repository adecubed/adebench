"""Adapter for Counterparts (https://counterparts.ai, npm `counterparts`): long-term memory for
Claude Code, written by Claude itself, through a local MCP server over SQLite with a local static
embedder (potion-base-8M, no key). There is no model inside the memory: the model that writes is
the host's own (Claude, in the session), and the night's dream that settles contradictions is a
model run too. Neither runs here: this row measures the engine alone.

The door is the memory's own MCP tool, `recall`, as a Claude Code session calls it for a question
that wants facts: `{"question": <q>, "mode": "facts"}`, page 1. The bridge
(adebench/counterparts_bridge.ts) opens the published package's MCP server in process
(`openServer`, the composition its stdio entry point uses, with the local embedder) bound to one
session, and forwards each call to `McpServer.call(tool, args)`; `door_text` is the tool result's
text exactly as the client gets it (a JSON object whose `answer` holds the ranked list). Nothing is
re-rendered. The adapter parses that text, plus read-only SQL on the store for each listed id's own
fields (its date, its session), only to fill the `semantic` / `episodic` lists the time and
abstention checks read.

The package is TypeScript run as published, under bun (no build step). The version measured is
pinned once, `COUNTERPARTS_VERSION` in adebench/registry.py; the adapter refuses a package of
another version.

    mkdir counterparts && cd counterparts && npm install counterparts@<COUNTERPARTS_VERSION>
    export COUNTERPARTS_PKG=$PWD/node_modules/counterparts COUNTERPARTS_DATA=/tmp/cp-fresh/store
    export COUNTERPARTS_REQUIRE_EXPLICIT_DIR=1
    python examples/counterparts_import.py --set sets/quick
    python -m adebench --adapter adebench.counterparts:CounterpartsAdapter --cases sets/quick/cases \
        --sections door updates time abstention --no-sandbox-test
    # or, from the registry, fresh stores and three builds: python -m adebench.builds --memory counterparts --set quick

    COUNTERPARTS_PKG     the installed npm package (node_modules/counterparts)
    COUNTERPARTS_DATA    the store directory: a FRESH one per build (deletes wait 24 h before erasing).
                         Its parent gets the scopes file, so give it a folder of its own
    COUNTERPARTS_VERSION the version the package must be (default: registry.COUNTERPARTS_VERSION)
    COUNTERPARTS_SESSION the session the questions are asked from (default adebench-ask); the import
                         writes from other sessions, as a user's memories come from earlier sessions
    COUNTERPARTS_SCOPE   the project label sessions belong to (default /adebench/project, a neutral
                         label: recall prints it in each item's "learned ... in" line)
    COUNTERPARTS_BUN     the bun binary, for a standalone run (default: bun on PATH, else ~/.bun/bin/bun).
                         The registry's runs drop COUNTERPARTS_* from the parent: there bun is found
                         on PATH, with ADEBENCH_BUN_DIR put first, as for gbrain
    COUNTERPARTS_DOOR_LOG  optional: a JSONL file every recall question and its text is appended to

Doors:
  facts    recall, mode facts, page 1 (the default and the one scored)
  meaning  recall, mode meaning, page 1 (measured only)

What maps and what does not (SKIP is honest, not a zero):
  write path     `remember` with the set's text word for word; a dated item's date in `occurredOn`
                 (the field the tool has for when something happened); a card titled with its
                 entity's name; an alias as the sentence other adapters write; an episode as its
                 own session: one memory whose text is the request and the result joined as they are
                 ("<request> → <result>"; a result alone, e.g. "Cache refreshed", is under the
                 tool's content floor of 20 characters and 3 words, and a session would not
                 keep it without what it was the result of). Corrections
                 are not written (they are about cards). No model writes or rewrites anything.
  cards          none: a fresh store has no entity cards (Counterparts' are built at night from
                 memories, by a model). cards() is [], so the door's card checks and the cards
                 section SKIP. Corrections, aliases: [].
  fact updates   write_fact is `remember` with the text and no `updates` id. The engine does not
                 replace anything by itself: it returns the nearest memories and, when the new
                 one reads as the newer state of an old one, marks the old one "unsettled - may
                 be out of date" (a provisional slot); settling it is the writing model's call
                 (`settle`), or the night's. The probe gives neither, so the old value stays
                 served, labelled. A restated value is refused as duplicate content; write_fact
                 then returns the id of the memory that already holds those words (read-only SQL).
                 forget_memory is `remember {remove: {id}}`: hidden at once, erased after 24 h.
                 No settle(): writes and their vectors are synchronous.
  time           a memory's own date is its `occurredOn`; recall prints it as "happened <day>"
                 (the year only when it is not this year). The `[YYYY-MM-DD]` prefix on a
                 semantic item is the adapter's: added exactly when the door printed "happened"
                 for that item, with that memory's stored occurredOn; an item the door shows with
                 "no event date" gets none. The write time ("learned") never counts.
                 recent_days: the most recent days of the episode memories' own dates.
                 episodes_of_day asks the door ("What happened on <day>?", which recall filters by
                 date) and returns EVERY item it lists, each with its own date (none when it has
                 none: the write date never stands in), not only episodes. import_memory:
                 `remember` with occurredOn.
  abstention     no relevance floor or "unknown" line is added by the adapter. An item is
                 `semantic_vec` exactly when recall's own match label for it lacks "words" (it came
                 by meaning or time only); an episode item is `_fallback` under the same rule.
  live state     Counterparts has no key/value working memory with a TTL: not implemented.
  files, graph   none: SKIP. write-back (ingest_exchange): not implemented; in Counterparts an
                 exchange is kept only if the host model writes it.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import threading
import time
from pathlib import Path

from adebench import registry
from adebench.ade import competing_payload
from adebench.config import CFG

DOORS = ("facts", "meaning")
EPISODE_SESSION = "adebench-episode-"
# a live memory: not archived, and not removed (a removal hides it at once; the row waits 24 h for erasure)
_LIVE = ("type='memory' AND archived=0 "
         "AND id NOT IN (SELECT memory_id FROM removal_record)")
_ITEM = re.compile(r"^(\d+)\. (.*) · (mem_[0-9a-f]+) · ([^\n]*)$", re.M)


class CounterpartsError(RuntimeError):
    pass


def bridge_path() -> str:
    return str(Path(__file__).resolve().parent / "counterparts_bridge.ts")


def bun_path() -> str:
    return (os.environ.get("COUNTERPARTS_BUN") or shutil.which("bun")
            or str(Path.home() / ".bun" / "bin" / ("bun.exe" if os.name == "nt" else "bun")))


def check_version(pkg: str) -> str:
    """The package's own version, refused when it is not the pinned one: a row measures one version."""
    want = os.environ.get("COUNTERPARTS_VERSION") or registry.COUNTERPARTS_VERSION
    try:
        got = json.loads((Path(pkg) / "package.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError) as e:
        raise CounterpartsError(f"no counterparts package at COUNTERPARTS_PKG ({e})") from e
    if got != want:
        raise CounterpartsError(f"COUNTERPARTS_PKG is counterparts {got}, this row measures {want}")
    return got


class Bridge:
    """One counterparts_bridge.ts process (one session), line-JSON over stdio."""

    def __init__(self, pkg: str, data: str, session: str, scope: str) -> None:
        check_version(pkg)
        env = dict(os.environ, COUNTERPARTS_REQUIRE_EXPLICIT_DIR="1")
        Path(data).parent.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen([bun_path(), bridge_path(), pkg, data, session, scope], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                     env=env, cwd=str(Path(data).parent))
        self.lock = threading.Lock()
        self.n = 0
        first = self.proc.stdout.readline()
        if not first:
            raise CounterpartsError(f"bridge did not start (exit {self.proc.poll()}): run counterparts_bridge.ts by hand to see why")
        hello = json.loads(first)
        if not hello.get("ready"):
            raise CounterpartsError(f"bridge not ready: {first[:200]}")

    def request(self, payload: dict) -> dict:
        with self.lock:
            self.n += 1
            payload = dict(payload, id=self.n)
            self.proc.stdin.write(json.dumps(payload) + "\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
        if not line:
            raise CounterpartsError(f"bridge died (exit {self.proc.poll()})")
        out = json.loads(line)
        if not out.get("ok"):
            raise CounterpartsError(out.get("error", "bridge error"))
        return out

    def call(self, tool: str, args: dict) -> dict:
        return self.request({"tool": tool, "args": args})

    def close(self) -> None:
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            self.proc.kill()


_INDEX_HEAD = re.compile(r"^next \d+, titles only.*$", re.M)
_INDEX_LINE = re.compile(r"^(\d+)\. (.*) · (mem_[0-9a-f]+) · ([^\n]*)$", re.M)


def parse_items(answer: str) -> list[dict]:
    """The ranked items of a facts (or meaning) answer, shown whole: rank, title as printed, id, match
    label ("words, meaning", "meaning", "time"...), and the block's text (the meta lines and the body).
    A page can end with an index ("next 20, titles only (open any by id):"), one line per further
    memory with a date and no match label: those are parse_index's, not items."""
    answer = answer or ""
    head = _INDEX_HEAD.search(answer)
    body = answer[:head.start()] if head else answer
    items = []
    ms = list(_ITEM.finditer(body))
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(body)
        block = body[m.end():end]
        items.append({"rank": int(m.group(1)), "title": m.group(2), "id": m.group(3), "label": m.group(4),
                      "block": block, "happened": bool(re.search(r"\bhappened\b", block.split("\n   learned")[0]))})
    return items


def parse_index(answer: str) -> list[dict]:
    """The titles-only index at the end of a page: rank, title as printed (often cut), id, the date shown."""
    answer = answer or ""
    head = _INDEX_HEAD.search(answer)
    if not head:
        return []
    return [{"rank": int(m.group(1)), "title": m.group(2), "id": m.group(3), "shown": m.group(4)}
            for m in _INDEX_LINE.finditer(answer[head.end():])]


class CounterpartsAdapter:
    def __init__(self) -> None:
        self.pkg = os.environ.get("COUNTERPARTS_PKG", "")
        self.data = os.environ.get("COUNTERPARTS_DATA", "")
        if not self.pkg or not self.data:
            raise CounterpartsError("set COUNTERPARTS_PKG and COUNTERPARTS_DATA (a fresh store dir)")
        self.session = os.environ.get("COUNTERPARTS_SESSION", "adebench-ask")
        self.scope = os.environ.get("COUNTERPARTS_SCOPE", "/adebench/project")
        self.db = os.path.join(self.data, "counterparts.sqlite")
        self._bridge: Bridge | None = None
        self._traces: list[dict] = []

    # ── plumbing ──────────────────────────────────────────────────────────
    def _b(self) -> Bridge:
        if self._bridge is None:
            self._bridge = Bridge(self.pkg, self.data, self.session, self.scope)
        return self._bridge

    def _tool(self, name: str, args: dict, door: str | None = None) -> dict:
        t0 = time.perf_counter()
        try:
            out = self._b().call(name, args)
        except CounterpartsError:
            self._traces.append({"door": door or name, "ms": (time.perf_counter() - t0) * 1000, "chars": 0, "http": 500})
            raise
        self._traces.append({"door": door or name, "ms": out.get("ms", (time.perf_counter() - t0) * 1000),
                             "chars": len(out.get("text", "")), "http": 500 if out.get("isError") else 200})
        return out

    def _sql(self, query: str, params: tuple = ()) -> list[sqlite3.Row]:
        if not os.path.exists(self.db):
            raise CounterpartsError("no counterparts.sqlite in COUNTERPARTS_DATA")
        with sqlite3.connect(Path(self.db).resolve().as_uri() + "?mode=ro", uri=True, timeout=10) as conn:
            conn.row_factory = sqlite3.Row
            return list(conn.execute(query, params))

    def _rows(self, ids: list[str]) -> dict[str, sqlite3.Row]:
        if not ids:
            return {}
        q = ("SELECT id, title, body, occurred_on, origin_session FROM memories "
             f"WHERE id IN ({','.join('?' * len(ids))})")
        return {r["id"]: r for r in self._sql(q, tuple(ids))}

    # ── liveness ──────────────────────────────────────────────────────────
    def health(self) -> bool:
        try:
            out = self._tool("status", {})
        except CounterpartsError:
            return False
        return not out.get("isError") and os.path.exists(self.db)

    def warm_up(self) -> float | None:
        t0 = time.perf_counter()
        try:
            self._recall("hello", "facts")
        except CounterpartsError:
            return None
        return (time.perf_counter() - t0) * 1000

    # ── doors ─────────────────────────────────────────────────────────────
    def doors(self) -> list[str]:
        return list(DOORS)

    def door_cut(self, door: str) -> int | None:
        # recall pages its answer (page 1 here) instead of cutting it; the server's result ceiling
        # (40,000 characters) is far above a page of this set
        return None

    def _door(self, door: str | None) -> str:
        return door if door in DOORS else "facts"

    def _recall(self, query: str, door: str) -> dict:
        out = self._tool("recall", {"question": query, "mode": door}, door=f"recall {door}")
        log = os.environ.get("COUNTERPARTS_DOOR_LOG")
        if log:   # every door text as returned, for reading the probes afterwards (changes nothing)
            with open(log, "a", encoding="utf-8") as f:
                f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "door": door, "query": query,
                                    "text": out.get("text", "")}, ensure_ascii=False) + "\n")
        return out

    def _answer(self, query: str, door: str) -> dict:
        out = self._recall(query, door)
        text = out.get("text", "")
        data = out.get("structured") or {}
        answer = str(data.get("answer") or "")
        items = parse_items(answer)
        rows = self._rows([it["id"] for it in items])
        semantic, episodic = [], []
        for it in items:
            row = rows.get(it["id"])
            words = "words" in it["label"]
            title = row["title"] if row is not None and row["title"] else it["title"]
            body = row["body"] if row is not None else ""
            own = row["occurred_on"] if row is not None else None
            dated = bool(it["happened"] and own)
            words_of = body if (not title or title.strip() == body.strip()) else f"{title}: {body}"
            content = f"[{str(own)[:10]}] {words_of}" if dated else words_of
            semantic.append({"source": ("counterparts:" if words else "semantic_vec:") + it["label"].replace(", ", "+"),
                             "key": it["id"], "content": content})
            if row is not None and str(row["origin_session"] or "").startswith(EPISODE_SESSION):
                episodic.append({"created_at": str(own or "")[:10], "input_summary": title,
                                 "output_summary": body, "_fallback": not words})
        for ix in parse_index(answer):
            # a title delivered without its words, its date or a match label: delivered all the same, so it
            # counts as a hit, never as a by-meaning one (the door does not say how it matched)
            semantic.append({"source": "counterparts:index-title", "key": ix["id"], "content": ix["title"]})
        return {"summary": text, "semantic": semantic, "cards": [], "episodic": episodic, "working": [],
                "unknown_terms": [], "_ms": out.get("ms", 0), "_items": items, "_raw": data}

    def door_text(self, query: str, door: str) -> tuple[str, dict]:
        r = self._answer(query, self._door(door))
        return competing_payload(CFG.pressure) + r["summary"], r

    def ask(self, query: str) -> dict:
        return self._answer(query, self._door(CFG.door))

    # ── cards, corrections, aliases: none in a fresh store ────────────────
    def cards(self) -> list[dict]:
        return []

    def corrections(self) -> list[dict]:
        return []

    def aliases(self) -> list[dict]:
        return []

    # ── facts and their lifecycle ─────────────────────────────────────────
    def update_trace(self) -> dict:
        live = self._sql(f"SELECT count(*) AS n FROM memories WHERE {_LIVE}")[0]["n"]
        sup = self._sql(f"SELECT count(*) AS n FROM memories WHERE {_LIVE} AND superseded_by IS NOT NULL")[0]["n"]
        out = {"superseded_live": int(sup), "memories_live": int(live)}
        try:
            out["contradictions"] = {f"{r['state']}": r["n"] for r in self._sql(
                "SELECT state, count(*) AS n FROM contradictions GROUP BY 1")}
        except sqlite3.Error:
            pass
        return out

    def event_date_share(self) -> tuple[int, int]:
        r = self._sql(f"SELECT count(*) AS n, sum(occurred_on IS NOT NULL) AS d FROM memories WHERE {_LIVE}")[0]
        return (int(r["d"] or 0), int(r["n"] or 0))

    # ── episodes and time ─────────────────────────────────────────────────
    def recent_days(self, n: int) -> list[str]:
        rows = self._sql("SELECT DISTINCT substr(occurred_on, 1, 10) AS d FROM memories "
                         "WHERE type='memory' AND archived=0 AND occurred_on IS NOT NULL AND origin_session LIKE ? "
                         "ORDER BY d DESC",
                         (EPISODE_SESSION + "%",))
        return [r["d"] for r in rows][:n]

    def episodes_of_day(self, day: str, limit: int) -> list[dict]:
        # the door's own date filter: every item it lists for that day, with that item's own date
        r = self._answer(f"What happened on {day}?", "facts")
        rows = self._rows([it["id"] for it in r["_items"]])
        out = []
        for it in r["_items"][:limit]:
            row = rows.get(it["id"])
            when = str((row["occurred_on"] or "") if row is not None else "")[:10]   # never the write date
            out.append({"created_at": when, "input_summary": it["title"], "output_summary": row["body"] if row else ""})
        return out

    def signed_episodes(self, prefix: str) -> int:
        like = f"%{prefix.lower()}%"
        return int(self._sql("SELECT count(*) AS n FROM memories WHERE type='memory' AND archived=0 "
                             "AND origin_session LIKE ? AND (lower(coalesce(title,'')) LIKE ? OR lower(body) LIKE ?)",
                             (EPISODE_SESSION + "%", like, like))[0]["n"])

    # ── live state: not a feature of Counterparts ─────────────────────────
    def working_write(self, session: str, key: str, value: str, ttl_hours: int) -> bool:
        raise NotImplementedError("Counterparts has no key/value working memory")

    def working_read(self, session: str, key: str):
        raise NotImplementedError("Counterparts has no key/value working memory")

    def working_clear(self, session: str) -> None:
        return None

    def working_age_minutes(self, session: str, key: str) -> float | None:
        return None

    # ── files and graph: not exposed ──────────────────────────────────────
    def file_search(self, query: str, limit: int) -> list[str]:
        return []

    def graph_edges(self, entity: str) -> int:
        return 0

    def graph_orphans(self) -> tuple[int, int]:
        return (0, 0)

    def graph_counts(self) -> dict:
        return {}

    # ── report-only ───────────────────────────────────────────────────────
    def health_report(self) -> tuple[dict, list[str]]:
        measures: dict = {"door": "recall {question, mode: facts}, page 1",
                          "server_time_zone": "UTC (fixed in the bridge)",
                          "embedder": "potion-base-8M@256 (local, static; the package default)",
                          "model_on_write": "none in the memory (the host model writes; none runs here)"}
        try:
            measures["package_version"] = json.loads((Path(self.pkg) / "package.json").read_text(encoding="utf-8"))["version"]
            measures.update(self.update_trace())
        except Exception as e:  # noqa: BLE001
            return measures, [str(e)[:160]]
        return measures, ["cards, live state, files and entity graph are not features of this store: "
                          "those sections are SKIP or not run",
                          "the update probe's old value stays served, labelled 'unsettled - may be out of date': "
                          "settling is the writing model's or the night's, and neither runs here"]

    def measured_doors(self) -> list[str]:
        return ["recall facts", "recall meaning"]

    def traces(self) -> list[dict]:
        return list(self._traces)

    def probe_doors(self, questions: list[str]) -> None:
        other = "meaning" if self._door(CFG.door) == "facts" else "facts"
        for q in questions:
            try:
                self._recall(q, other)
            except CounterpartsError:
                continue

    # ── optional ──────────────────────────────────────────────────────────
    def stored_mentions(self, phrase: str) -> int:
        like = f"%{phrase.lower()}%"
        return int(self._sql("SELECT count(*) AS n FROM memories WHERE type='memory' AND archived=0 "
                             "AND (lower(coalesce(title,'')) LIKE ? OR lower(body) LIKE ?)", (like, like))[0]["n"])

    def _remember(self, args: dict) -> str | None:
        out = self._tool("remember", args)
        data = out.get("structured") or {}
        if data.get("stored") and data.get("id"):
            return str(data["id"])
        if data.get("reason") == "duplicate-content":
            # refused as the same content twice: the memory already holding these words is the write's
            rows = self._sql("SELECT id FROM memories WHERE type='memory' AND archived=0 AND body = ? "
                             "ORDER BY created_at DESC LIMIT 1", (args.get("text", ""),))
            return rows[0]["id"] if rows else None
        raise CounterpartsError(f"remember refused: {out.get('text', '')[:200]}")

    def write_fact(self, text: str):
        return self._remember({"text": text})

    def import_memory(self, text: str, written_at: str):
        return self._remember({"text": text, "occurredOn": str(written_at)[:10]})

    def forget_memory(self, memory_id) -> bool:
        # the tool deletes only a memory shown in this conversation (its guard): open it by id first,
        # as a session would before deleting, then remove; confirmed when recall no longer returns it
        mid = str(memory_id)
        self._tool("recall", {"ids": [mid]})
        out = self._tool("remember", {"remove": {"id": mid}})
        rm = (out.get("structured") or {}).get("remove") or {}
        if out.get("isError") or rm.get("ok") is False:
            return False
        again = self._tool("recall", {"ids": [mid]})
        mems = (again.get("structured") or {}).get("memories") or []
        return not any(m.get("id") == mid for m in mems)

    def declared_bytes(self) -> int | None:
        try:
            return int(self._b().request({"op": "tools_list"})["bytes"])
        except (CounterpartsError, KeyError, ValueError):
            return None
