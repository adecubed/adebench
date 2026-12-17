"""Six isolated public builds for the optional Python source-file search."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adebench.repeats import write
from examples.ai_memory_book_run import core_result, digest, preflight, require, run_child, write_new

PLAN = ROOT / "examples/ai_memory_book_report/document_search/plan.json"
ADAPTER = "examples.ai_memory_book_search:SourceSearchAdapter"
SECTIONS = ["door", "updates", "time", "abstention", "file_search"]


def evaluate(output, spec):
    name, trial = spec["set"], spec["trial"]
    require(name in {"quick", "public2"} and trial in (1, 2, 3), "Unexpected build")
    base = Path("sets") / name
    work = output / f"{name}-trial{trial}"
    work.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("ADEBENCH_")}
    env.update(MEMORY_BOOK_TEXT_BACKEND="native", PYTHONHASHSEED="0", ADEBENCH_TZ="UTC",
               ADEBENCH_LIVE_STATE_KEY="", ADEBENCH_AI_MEMORY_BOOK_WORLD=str(base / "world.json"))
    run_child([sys.executable, "-B", "-m", "adebench", "--adapter", ADAPTER,
               "--brain", "ai-memory-book:local", "--door", "topic-catalog",
               "--cases", str(base / "cases"), "--repo", str(base / "repo"),
               "--history", str(work), "--sections", *SECTIONS, "--no-sandbox-test", "--write-back"],
              env, work / "evaluation.log")
    report, = work.glob("*.json")
    data = json.loads(report.read_bytes())
    sections = {s["name"]: s for s in data["sections"]}
    health = sections["health"]["measures"]
    require(data["config"]["sections"] == SECTIONS and data["measured_weight"] == 65,
            "Unexpected section coverage")
    require(data["config"]["updates_probe"] and health["catalog_sources_unchanged"],
            "Update probe or cleanup failed")
    require(health["door"] == "topic-catalog" and health["file_search"].endswith("DocumentIndex.search"),
            "Unexpected search provider")
    require(sections["file_search"]["measures"]["tried"] > 0, "No file probe")
    for section, filename in (("door", "questions.json"), ("abstention", "abstention.json")):
        expected = len(json.loads((ROOT / base / "cases" / filename).read_bytes()))
        require(len(sections[section]["cases"]) == expected, "Incomplete public set")
    core = core_result(data)
    folder = output / ("runs" if name == "quick" else "runs_public2")
    for path in [report, report.with_suffix(".md")]:
        shutil.copyfile(path, folder / f"{path.stem}-trial{trial}{path.suffix}")
    print(name, trial, "Core", core["points"], "Full", data["total"], "File search",
          sections["file_search"]["counts"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    for folder in ("runs", "runs_public2"):
        (output / folder).mkdir()
    plan = json.loads(PLAN.read_bytes())
    require(sorted((s["set"], s["trial"]) for s in plan["runs"]) ==
            [(n, i) for n in ("public2", "quick") for i in (1, 2, 3)], "Expected six fresh builds")
    before = preflight(plan)
    write_new(output / "preflight.json", before)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda spec: evaluate(output, spec), plan["runs"]))
    require(before == preflight(json.loads(PLAN.read_bytes())), "Inputs or runtime changed during run")
    for folder in ("runs", "runs_public2"):
        write(output, folder)
    write_new(output / "report_hashes.json", {
        p.relative_to(output).as_posix(): digest(p)
        for p in sorted(output.glob("runs*/*")) if p.is_file()})
