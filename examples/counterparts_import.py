"""Put an adebench set (sets/quick unless --set <folder> or ADEBENCH_SET) into a FRESH Counterparts
store, through the memory's own write tool, `remember`, the way a Claude Code session writes:

    COUNTERPARTS_PKG=.../node_modules/counterparts COUNTERPARTS_DATA=<fresh dir>/store \
        python examples/counterparts_import.py --set sets/quick

Nothing is rewritten on the way in, and no model runs: every text goes in word for word.
  - a card is one memory, its text as it is, titled with its entity's name, `occurredOn` = the
    card's date
  - a fact is one memory, its sentence as it is, `occurredOn` = its event date (the two undated
    'travel' facts go in without one)
  - an alias is the sentence every importer writes: "'the brain' is another name for brain."
  - an episode is a session of its own (adebench-episode-<n>): one memory, "<request> → <result>"
    (the two as they are, joined; a bare result such as "Cache refreshed" is under remember's
    content floor), `occurredOn` = the episode's day
  - corrections are not written (they concern entity cards, which this store does not have)
Cards, facts and aliases are written from one session (adebench-import); the questions are later
asked from another (the adapter's), as a user's memories come from earlier sessions.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adebench import sets  # noqa: E402
from adebench.counterparts import EPISODE_SESSION, Bridge, CounterpartsError  # noqa: E402


REFUSED: list[dict] = []


def remember(b: Bridge, args: dict) -> str | None:
    out = b.call("remember", args)
    data = out.get("structured") or {}
    if not data.get("stored") and data.get("reason") in ("gate-rejected", "duplicate-content"):
        # the tool refused it: its gate (e.g. the content floor, 20 characters / 3 words), or the same
        # words already stored. It is not written again, and nothing here rewrites it to get it in.
        # Said in the import log and counted; the import goes on.
        why = data.get("gate") if data.get("reason") == "gate-rejected" else "duplicate-content"
        REFUSED.append({"args": args, "gate": why})
        print(f"  REFUSED by remember ({why}): {args}")
        return None
    if not data.get("stored"):
        raise CounterpartsError(f"not stored: {args} -> {out.get('text', '')[:300]}")
    dropped = (data.get("facts") or {}).get("dropped")
    if dropped:
        print(f"  note: fields dropped for {args.get('title') or args['text'][:40]!r}: {dropped}")
    return str(data["id"])


def items(c: dict) -> list[tuple[str, dict]]:
    """Every history item as (session, remember arguments), in the order they are written. Shared with
    examples/counterparts_claude_import.py, where Claude is asked to remember the same texts."""
    out: list[tuple[str, dict]] = []
    for entity, text in c["CARDS"].items():
        out.append(("adebench-import", {"text": text, "title": entity, "occurredOn": c["CARD_DATES"][entity]}))
    for f in c["FACTS"]:
        args = {"text": f["content"]}
        if f["event_date"]:
            args["occurredOn"] = f["event_date"]
        out.append(("adebench-import", args))
    for al in c["ALIASES"]:
        out.append(("adebench-import", {"text": f"'{al['alias'].replace('_', ' ')}' is another name for {al['canonical']}."}))
    for i, e in enumerate(c["EPISODES"], 1):
        out.append((f"{EPISODE_SESSION}{i}", {"text": f"{e['input_summary']} → {e['output_summary']}",
                                             "occurredOn": e["created_at"][:10]}))
    return out


def main() -> int:
    pkg, data = os.environ.get("COUNTERPARTS_PKG", ""), os.environ.get("COUNTERPARTS_DATA", "")
    scope = os.environ.get("COUNTERPARTS_SCOPE", "/adebench/project")
    if not pkg or not data:
        print("set COUNTERPARTS_PKG and COUNTERPARTS_DATA")
        return 2
    if os.path.exists(os.path.join(data, "counterparts.sqlite")):
        print(f"refusing: {data} already holds a store (a build starts from a fresh one)")
        return 2
    w = sets.current()
    c = w.constants()
    n = 0
    bridges: dict[str, Bridge] = {}
    try:
        for session, args in items(c):
            if session not in bridges:   # one session at a time, as the sessions that wrote them
                for old in bridges.values():
                    old.close()
                bridges = {session: Bridge(pkg, data, session, scope)}
            n += bool(remember(bridges[session], args))
    finally:
        for b in bridges.values():
            b.close()
    print(f"set {w.name}: {n} memories written through remember, {len(REFUSED)} refused by it "
          f"({len(c['CARDS'])} cards, {len(c['FACTS'])} facts, {len(c['ALIASES'])} aliases, {len(c['EPISODES'])} episodes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
