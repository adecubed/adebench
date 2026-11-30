"""Put an adebench set (sets/quick unless --set <folder> or ADEBENCH_SET) into a FRESH Counterparts
store with Claude writing (registry entry `counterparts-claude`, adebench/counterparts_claude.py):
one `claude -p --model sonnet` turn per history item, Counterparts the only MCP server.

    COUNTERPARTS_PKG=.../node_modules/counterparts COUNTERPARTS_DATA=<fresh dir>/store \
        python examples/counterparts_claude_import.py --set sets/quick

The items, their order and their sessions are the engine row's (examples/counterparts_import.py
items()): the same texts, asked as a user asks, "Please remember this: <text>", plus " (it happened
on <YYYY-MM-DD>)" when the item has a date (a card's date, a fact's event date, an episode's day).
A card's entity name is not given as a title: what Claude stores, titles, dates and settles is
Claude's. A turn that stores nothing new is logged and counted, and the import goes on; a turn that
breaks the seal, or fails as a call, stops it.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from adebench import sets  # noqa: E402
from adebench.counterparts import check_version  # noqa: E402
from adebench.counterparts_claude import Turns  # noqa: E402
from counterparts_import import items  # noqa: E402


def main() -> int:
    pkg, data = os.environ.get("COUNTERPARTS_PKG", ""), os.environ.get("COUNTERPARTS_DATA", "")
    scope = os.environ.get("COUNTERPARTS_SCOPE", "/adebench/project")
    if not pkg or not data:
        print("set COUNTERPARTS_PKG and COUNTERPARTS_DATA")
        return 2
    if os.path.exists(os.path.join(data, "counterparts.sqlite")):
        print(f"refusing: {data} already holds a store (a build starts from a fresh one)")
        return 2
    check_version(pkg)
    w = sets.current()
    todo = items(w.constants())
    turns = Turns(pkg, data, scope)
    stored = 0
    for i, (session, args) in enumerate(todo, 1):
        t0 = time.time()
        rec = turns.turn(args["text"], args.get("occurredOn"), session, "import")
        new = rec["new_live"]
        stored += bool(new)
        tools = ", ".join(c["name"].removeprefix("mcp__counterparts__") for c in rec["calls"]) or "no tool call"
        print(f"{i:2}/{len(todo)} ({time.time() - t0:.0f}s, ${rec['cost_usd']:.3f}) "
              f"{len(new)} new [{tools}] {args['text'][:60]!r}")
    t = turns.totals()
    print(f"set {w.name}: {len(todo)} turns, {stored} stored something new; "
          f"${t['cost_usd']:.2f} at API prices, {t['output_tokens']} output tokens; log {turns.log}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
