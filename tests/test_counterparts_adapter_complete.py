"""The Counterparts adapter implements the whole adebench contract, runs only the Core
sections, and reads its door as the tool prints it.

The first tests are offline: methods read off the class, the registry entry, and a recall
answer as Counterparts printed it (0.3.54 and 0.4.0 alike). The last two go through the real path (the npm
package under bun, a fresh store in a temp folder): a write through `remember`, the
question through `recall`, and one whole build from the registry. They are skipped when
bun or the pinned package is not installed (`npm install counterparts@<version>` in
BENCH/counterparts, or ADEBENCH_COUNTERPARTS_PKG).
"""
import json
import shutil
from pathlib import Path

import pytest

from adebench import adapter, builds, counterparts, registry

ROOT = Path(__file__).resolve().parents[1]


def test_counterparts_adapter_honours_the_contract():
    missing = [m for m in adapter.required_methods()
               if not callable(getattr(counterparts.CounterpartsAdapter, m, None))]
    assert missing == [], f"CounterpartsAdapter is missing: {missing}"


def test_counterparts_adapter_has_the_write_probes():
    # no settle(): remember stores and embeds synchronously, nothing is pending
    for m in ("write_fact", "forget_memory", "import_memory", "declared_bytes", "stored_mentions"):
        assert callable(getattr(counterparts.CounterpartsAdapter, m, None)), m


def test_counterparts_runs_the_core_sections_only():
    """No key/value working memory: working_write raises, so live_state must never run
    (it would be ERROR, not SKIP). The entry names the Core sections, as synthetic does."""
    e = registry.entry("counterparts")
    assert e["flags"] == ["--sections", "door", "updates", "time", "abstention", "--no-sandbox-test"]
    assert "--write-back" not in e["flags"]
    assert e["model"] is False and registry.builds_for("counterparts", private=False) == 3
    with pytest.raises(NotImplementedError):
        counterparts.CounterpartsAdapter.working_write(object(), "s", "k", "v", 1)


def test_counterparts_store_is_fresh_and_inside_the_build():
    e = registry.entry("counterparts")
    assert e["env"]["COUNTERPARTS_DATA"].startswith("{store}/")   # the scopes file lands beside it
    assert e["env"]["COUNTERPARTS_REQUIRE_EXPLICIT_DIR"] == "1"
    assert "COUNTERPARTS_" in registry.DROP_ENV
    assert (ROOT / e["import"]).exists()


def test_counterparts_version_is_pinned_once(tmp_path, monkeypatch):
    e = registry.entry("counterparts")
    assert e["env"]["COUNTERPARTS_VERSION"] == registry.COUNTERPARTS_VERSION
    memory = ROOT / "examples" / e["folder"] / "memory.json"
    assert registry.COUNTERPARTS_VERSION in json.loads(memory.read_text(encoding="utf-8"))["version"]
    (tmp_path / "package.json").write_text('{"name": "counterparts", "version": "0.0.1"}', encoding="utf-8")
    monkeypatch.delenv("COUNTERPARTS_VERSION", raising=False)
    with pytest.raises(counterparts.CounterpartsError, match="0.0.1"):
        counterparts.check_version(str(tmp_path))


# The `answer` of recall {question: "When do backups run?", mode: "facts"} as Counterparts 0.3.54
# and 0.4.0 printed it on the quick set: two items shown whole, each with its match label and event date
# (the first one marked unsettled by the later episode that restates it).
RECORDED_ANSWER = (
    "2 match · showing 2\n"
    "may not be everything: 7 weak matches not shown\n\n"
    "1. Backups run on Sundays at 03:00. · mem_883c962ea925 · words, meaning\n"
    "   speaker unknown · status unknown · happened Sun 03-01\n"
    "   learned 11-26 in /adebench/project · session adebench · CURRENT · unsettled \u2014 may be out of date, "
    "see mem_6575b463cb3c\n"
    "   Backups run on Sundays at 03:00.\n\n"
    "2. Set backup schedule \u2192 Backups on Sundays at 03:00 · mem_6575b463cb3c · words, meaning\n"
    "   speaker unknown · status unknown · happened Thu 09-10\n"
    "   learned 11-26 in /adebench/project · session adebench · CURRENT\n"
    "   Set backup schedule \u2192 Backups on Sundays at 03:00"
)
# A page with more matches than it shows whole ends with a titles-only index: the tail of
# "What port does the Nexus API listen on?" on public2 (11 matched, 10 shown whole).
INDEX_TAIL = ("\n\nnext 1, titles only (open any by id):\n"
              "11. lyra_scheduler · mem_09114b5f2ed2 · 09-30\n\n"
              "read any whole with ids: [...] (up to 10) · page: 2 for the next.")


def test_counterparts_recall_answer_is_parsed_offline():
    items = counterparts.parse_items(RECORDED_ANSWER)
    assert [(i["rank"], i["id"], i["label"], i["happened"]) for i in items] == [
        (1, "mem_883c962ea925", "words, meaning", True), (2, "mem_6575b463cb3c", "words, meaning", True)]
    assert items[0]["title"] == "Backups run on Sundays at 03:00."
    assert "unsettled" in items[0]["block"] and "Set backup schedule" not in items[0]["block"]
    assert counterparts.parse_index(RECORDED_ANSWER) == []
    with_index = RECORDED_ANSWER + INDEX_TAIL
    assert len(counterparts.parse_items(with_index)) == 2   # index lines are not items
    assert counterparts.parse_index(with_index) == [
        {"rank": 11, "title": "lyra_scheduler", "id": "mem_09114b5f2ed2", "shown": "09-30"}]


# ─── the real path: the npm package under bun, a fresh store ─────────────────

def _installed() -> bool:
    pkg, bun = Path(registry.COUNTERPARTS_PKG), counterparts.bun_path()
    if not (pkg / "package.json").exists() or not (shutil.which(bun) or Path(bun).exists()):
        return False
    return json.loads((pkg / "package.json").read_text(encoding="utf-8"))["version"] == registry.COUNTERPARTS_VERSION


needs_package = pytest.mark.skipif(not _installed(), reason="bun or the pinned counterparts package is not installed")


@needs_package
def test_counterparts_remember_then_recall_then_forget(tmp_path, monkeypatch):
    """A memory written with an old date through remember reaches recall's text with that date;
    the adapter dates it from the store only because the door printed "happened"; forget hides it."""
    monkeypatch.setenv("COUNTERPARTS_PKG", registry.COUNTERPARTS_PKG)
    monkeypatch.setenv("COUNTERPARTS_DATA", str(tmp_path / "store"))
    monkeypatch.setenv("COUNTERPARTS_REQUIRE_EXPLICIT_DIR", "1")
    monkeypatch.delenv("COUNTERPARTS_VERSION", raising=False)
    monkeypatch.delenv("COUNTERPARTS_DOOR_LOG", raising=False)
    ada = counterparts.CounterpartsAdapter()
    try:
        mid = ada.import_memory("The Quillon backup job copies the archive to the cold store", "2021-03-14T09:30:00")
        assert mid and mid.startswith("mem_")
        text, r = ada.door_text("Where does the Quillon backup job copy the archive?", "facts")
        assert mid in text and "2021-03-14" in text
        hit = next(s for s in r["semantic"] if s["key"] == mid)
        assert hit["content"].startswith("[2021-03-14] ") and hit["source"].startswith("counterparts:")
        # the same words again are refused as a duplicate: the write returns the memory that holds them
        assert ada.write_fact("The Quillon backup job copies the archive to the cold store") == mid
        assert ada.forget_memory(mid) is True
        text, _ = ada.door_text("Where does the Quillon backup job copy the archive?", "facts")
        assert mid not in text
    finally:
        if ada._bridge:
            ada._bridge.close()


@needs_package
def test_counterparts_one_build_from_the_registry(tmp_path):
    """One build as the board runs it: the import script through remember, the Core sections
    through recall, a report with no ERROR and no live_state."""
    (tmp_path / "store").mkdir()
    (tmp_path / "runs").mkdir()
    with open(tmp_path / "log.txt", "w", encoding="utf-8") as log:
        new = builds.build_once(registry.entry("counterparts"), ROOT / "sets" / "quick", tmp_path / "store",
                                tmp_path / "runs", log, registry.clean_env())
    report = json.loads(new.read_text(encoding="utf-8"))
    assert report["counts"]["ERROR"] == 0
    assert report["config"]["adapter"] == "adebench.counterparts:CounterpartsAdapter"
    assert "live_state" not in report["config"]["sections"]
    log_text = (tmp_path / "log.txt").read_text(encoding="utf-8")
    assert "memories written through remember" in log_text
