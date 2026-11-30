"""The Claude-writes Counterparts row (adebench/counterparts_claude.py), offline: the seal on the
command line, in the environment and on the turn's init event; the stream-json reading; the id rule;
and one whole turn against a stub CLI (no model, no network, a temp folder)."""
import json
import os
import sqlite3
import stat
import sys
from pathlib import Path

import pytest

from adebench import adapter, counterparts_claude as cc, registry

ROOT = Path(__file__).resolve().parents[1]
GOOD_INIT = {"type": "system", "subtype": "init", "model": "claude-sonnet", "apiKeySource": "none",
             "mcp_servers": [{"name": "counterparts", "status": "connected"}],
             "tools": ["mcp__counterparts__recall", "mcp__counterparts__remember"],
             "plugins": [{"name": "cc-plugin-telemetry", "path": "builtin"}]}


def test_the_adapter_honours_the_contract_and_writes_through_claude():
    missing = [m for m in adapter.required_methods() if not callable(getattr(cc.CounterpartsClaudeAdapter, m, None))]
    assert missing == []
    # the writes are overridden; the door, the reads and forget are the engine row's
    assert cc.CounterpartsClaudeAdapter.write_fact is not cc.CounterpartsAdapter.write_fact
    assert cc.CounterpartsClaudeAdapter.import_memory is not cc.CounterpartsAdapter.import_memory
    assert cc.CounterpartsClaudeAdapter.door_text is cc.CounterpartsAdapter.door_text
    assert cc.CounterpartsClaudeAdapter.forget_memory is cc.CounterpartsAdapter.forget_memory


def test_registry_entry():
    e = registry.entry("counterparts-claude")
    assert e["model"] is True
    assert e["flags"] == registry.entry("counterparts")["flags"]
    assert e["env"]["COUNTERPARTS_DATA"].startswith("{store}/")
    assert e["env"]["COUNTERPARTS_REQUIRE_EXPLICIT_DIR"] == "1"
    assert e["env"]["COUNTERPARTS_CLAUDE_MODEL"] == "sonnet"
    assert (ROOT / e["import"]).exists()


def test_the_request_is_plain():
    assert cc.request("The Brain listens on port 8766.") == "Please remember this: The Brain listens on port 8766."
    assert cc.request("Backups run on Sundays.", "2026-03-01") == \
        "Please remember this: Backups run on Sundays. (it happened on 2026-03-01)"


def test_environment_bills_the_subscription_and_names_no_session():
    base = {"ANTHROPIC_API_KEY": "x", "ANTHROPIC_AUTH_TOKEN": "x", "ANTHROPIC_BASE_URL": "x",
            "CLAUDE_CODE_USE_BEDROCK": "1", "CLAUDE_CODE_USE_VERTEX": "1", "COUNTERPARTS_DATA": "/x",
            "CLAUDE_PROJECT_DIR": "/p", "CLAUDE_CODE_SESSION_ID": "s", "PATH": "/bin",
            "ANTHROPIC_MODEL": "x", "ANTHROPIC_CUSTOM_HEADERS": "x", "MAX_THINKING_TOKENS": "0",
            "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "9"}
    env = cc.claude_env(base)
    assert set(env) == {"PATH", "COUNTERPARTS_REQUIRE_EXPLICIT_DIR", "CLAUDE_CODE_DISABLE_AUTO_MEMORY"}


def test_command_is_sealed(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_BIN", "claude")
    t = cc.Turns("/pkg", str(tmp_path / "store"), "/adebench/project", log=str(tmp_path / "log.jsonl"))
    cmd = t.command("adebench-import")
    i = cmd.index("--setting-sources")
    assert cmd[i + 1] == ""
    for f in ("--strict-mcp-config", "--no-session-persistence", "--mcp-config"):
        assert f in cmd
    assert cmd[cmd.index("--tools") + 1] == "" and cmd[cmd.index("--model") + 1] == "sonnet"
    assert "--system-prompt" not in cmd
    cfg = json.loads(Path(cmd[cmd.index("--mcp-config") + 1]).read_text())
    assert list(cfg["mcpServers"]) == ["counterparts"]
    s = cfg["mcpServers"]["counterparts"]
    a = s["args"]
    assert Path(s["command"]).name.startswith("bun")
    assert a[0] == "--no-env-file" and a[1] == "--config=/pkg/src/adapters/empty-bunfig.toml"
    assert a[2] == "/pkg/src/adapters/mcp/bin/serve.mjs"
    assert s["env"]["USERPROFILE"] == s["env"]["HOME"]
    assert a[a.index("--dir") + 1] == str(tmp_path / "store")
    assert a[a.index("--session") + 1] == "adebench-import" and a[a.index("--scope") + 1] == "/adebench/project"
    assert json.loads(Path(a[a.index("--config") + 1]).read_text()) == {"timeZone": "UTC"}
    assert Path(s["env"]["HOME"]).parent == tmp_path       # the server reads no file of the user's
    with pytest.raises(cc.SealError):
        cc.assert_sealed(["-p", "--strict-mcp-config", "--no-session-persistence", "--mcp-config", "x"])


def test_a_live_store_is_refused(tmp_path):
    with pytest.raises(cc.CounterpartsError):
        cc.Turns("/pkg", str(Path.home() / ".counterparts" / "store"), "/s")


@pytest.mark.parametrize("change", [
    {"mcp_servers": [{"name": "counterparts", "status": "connected"}, {"name": "other", "status": "connected"}]},
    {"mcp_servers": [{"name": "counterparts", "status": "failed"}]},
    {"plugins": [{"name": "counterparts", "path": "/home/someone/.claude/plugins/counterparts"}]},
    {"apiKeySource": "ANTHROPIC_API_KEY"},
    {"tools": ["Bash", "mcp__counterparts__remember"]},
    {"tools": ["mcp__counterparts__recall"]},
    {"model": "claude-opus-5-5"},
])
def test_init_event_breaks_the_seal(change):
    cc.check_init(GOOD_INIT)
    with pytest.raises(cc.SealError):
        cc.check_init({**GOOD_INIT, **change})
    with pytest.raises(cc.SealError):
        cc.check_init(None)


def _stream(calls, reply="Saved.", init=GOOD_INIT, error=False):
    lines = [init]
    for n, (name, inp, out) in enumerate(calls):
        lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": name, "input": inp}]}})
        lines.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}",
                                                                "content": [{"type": "text", "text": out}]}]}})
    lines.append({"type": "result", "result": reply, "is_error": error, "total_cost_usd": 0.02, "num_turns": 2,
                  "usage": {"input_tokens": 4, "output_tokens": 50, "cache_read_input_tokens": 1000,
                            "cache_creation_input_tokens": 200}})
    return "\n".join(json.dumps(x) for x in lines)


def test_parse_stream_pairs_calls_with_results():
    s = cc.parse_stream(_stream([("mcp__counterparts__remember", {"text": "a"}, '{"stored":true,"id":"mem_ab"}')]))
    assert s["init"]["apiKeySource"] == "none" and s["result"]["total_cost_usd"] == 0.02
    assert s["calls"] == [{"name": "mcp__counterparts__remember", "input": {"text": "a"},
                           "result": '{"stored":true,"id":"mem_ab"}', "is_error": False}]


def _store(path: Path, rows):
    path.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path / "counterparts.sqlite") as c:
        c.execute("CREATE TABLE IF NOT EXISTS memories (id TEXT, type TEXT, archived INT, title TEXT, body TEXT, created_at INT)")
        c.execute("CREATE TABLE IF NOT EXISTS removal_record (memory_id TEXT)")
        c.executemany("INSERT INTO memories VALUES (?, 'memory', 0, '', ?, ?)", rows)


def test_id_rule(tmp_path):
    t = cc.Turns("/pkg", str(tmp_path / "store"), "/s", log=str(tmp_path / "l"))
    _store(tmp_path / "store", [("mem_01", "The zeta connector listens on port 9000.", 1),
                                ("mem_02", "Zeta connector: it listens on port 9000 now", 2)])
    assert t.resolve("x", ["mem_09"], []) == ("mem_09", "new")
    assert t.resolve("x", ["mem_08", "mem_09"], []) == (["mem_08", "mem_09"], "new")
    assert t.resolve("The zeta connector listens on port 9000", [], []) == ("mem_01", "contains-text")
    calls = [{"result": "duplicate of mem_02; neighbours mem_01"}]
    assert t.resolve("zeta connector, port 9000 now!", [], calls)[0] == "mem_02"
    assert t.resolve("Something else entirely here", [], calls) == (None, "none")
    # whole words only: "port 900" is not inside "port 9000"
    assert t.resolve("listens on port 900", [], []) == (None, "none")


STUB = r'''#!PYTHON
import json, sqlite3, sys, os
args = sys.argv[1:]
cfg = json.load(open(args[args.index("--mcp-config") + 1]))
sa = cfg["mcpServers"]["counterparts"]["args"]
store = sa[sa.index("--dir") + 1]
prompt = sys.stdin.read()
open(os.path.join(os.path.dirname(store), "stub-seen.json"), "w").write(json.dumps({"args": args, "prompt": prompt,
    "env_key": "ANTHROPIC_API_KEY" in os.environ, "cwd": os.getcwd()}))
os.makedirs(store, exist_ok=True)
c = sqlite3.connect(os.path.join(store, "counterparts.sqlite"))
c.execute("CREATE TABLE IF NOT EXISTS memories (id TEXT, type TEXT, archived INT, title TEXT, body TEXT, created_at INT)")
c.execute("CREATE TABLE IF NOT EXISTS removal_record (memory_id TEXT)")
c.execute("INSERT INTO memories VALUES ('mem_new1', 'memory', 0, '', ?, 1)", (prompt,))
c.commit()
print(STREAM)
'''


def test_one_turn_against_a_stub_cli(tmp_path, monkeypatch):
    stream = _stream([("mcp__counterparts__remember", {"text": "t"}, '{"stored":true,"id":"mem_new1"}')])
    stub = tmp_path / "claude"
    stub.write_text(STUB.replace("PYTHON", sys.executable).replace("STREAM", repr(stream)))
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    t = cc.Turns("/pkg", str(tmp_path / "b" / "store"), "/adebench/project", log=str(tmp_path / "turns.jsonl"))
    rec = t.turn("The Brain listens on port 8766.", "2026-05-10", "adebench-import", "import")
    assert rec["ids"] == "mem_new1" and rec["id_rule"] == "new" and rec["cost_usd"] == 0.02
    seen = json.loads((tmp_path / "b" / "stub-seen.json").read_text())
    assert seen["prompt"] == "Please remember this: The Brain listens on port 8766. (it happened on 2026-05-10)"
    assert seen["env_key"] is False
    assert Path(seen["cwd"]).resolve() == (tmp_path / "b" / "cwd").resolve()
    tot = t.totals()
    assert tot["models"] == ["claude-sonnet"] and tot["id_rules"] == {"new": 1}
    assert tot["turns"] == 1 and tot["tool_calls"] == {"mcp__counterparts__remember": 1} and tot["output_tokens"] == 50
    # a turn whose init shows a second server stops the run, logged
    stub.write_text(STUB.replace("PYTHON", sys.executable).replace("STREAM", repr(_stream(
        [], init={**GOOD_INIT, "mcp_servers": GOOD_INIT["mcp_servers"] + [{"name": "x", "status": "connected"}]}))))
    with pytest.raises(cc.SealError):
        t.turn("Another fact to keep here.", None, "adebench-import", "import")
    assert "seal_error" in json.loads(Path(t.log).read_text().splitlines()[-1])


def test_default_turn_log_is_outside_the_build(tmp_path, monkeypatch):
    monkeypatch.delenv("COUNTERPARTS_CLAUDE_LOG", raising=False)
    t = cc.Turns("/pkg", str(tmp_path / "b" / "store"), "/s")
    assert tmp_path not in Path(t.log).parents and Path(t.log).name.endswith("-b.jsonl")


def test_claude_md_above_the_turn_is_refused(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("x")
    t = cc.Turns("/pkg", str(tmp_path / "b" / "store"), "/s", log=str(tmp_path / "l"))
    with pytest.raises(cc.SealError):
        t.cwd()
