"""Run six fresh public Core builds with one explicit provider configuration."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
PROVENANCE = ROOT / "examples/ai_memory_book_report/provenance.json"
sys.path.insert(0, str(ROOT))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def write_new(path: Path, value) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def preflight(plan: dict) -> dict:
    from memory_book import MemoryBook
    from memory_book._text_backend import NATIVE
    import memory_book

    require(NATIVE is not None, "Native provider backend is required")
    provider_root = Path(memory_book.__file__).parent
    for name, expected in plan["candidate_sources"].items():
        require(digest(ROOT / name) == expected, "Candidate source changed: " + name)
    for name, expected in plan["upstream_sources"].items():
        require(digest(ROOT / name) == expected, "Upstream evaluator changed: " + name)
    for name, expected in plan["public_inputs"].items():
        require(digest(ROOT / name) == expected, "Public input changed: " + name)
    for name, expected in plan["provider_sources"].items():
        require(digest(provider_root / name) == expected, "Provider source changed: " + name)
    # Confirm native opening independently of the imported source metadata.
    with MemoryBook(":memory:") as book:
        book.stats()
    return {"python": sys.version, "sqlite": sqlite3.sqlite_version,
            "platform": platform.platform(), "machine": platform.machine(),
            "provider_version": memory_book.__version__,
            "provider_source_files": len(plan["provider_sources"]),
            "native_sha256": digest(Path(NATIVE.__file__)),
            "native_bytes": Path(NATIVE.__file__).stat().st_size,
            # Raw report hashes are added after execution. Pin the plan independently.
            "plan_sha256": hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest(),
            "model_calls": 0, "external_service_calls": 0}


def run_child(command: list[str], environment: dict, log: Path) -> dict:
    before = time.monotonic()
    with log.open("xb") as stream:
        process = subprocess.run(command, cwd=ROOT, env=environment, stdout=stream,
                                 stderr=subprocess.STDOUT, timeout=300)
        stream.flush()
        os.fsync(stream.fileno())
    receipt = {"exit_code": process.returncode, "seconds": time.monotonic() - before,
               "log_sha256": digest(log)}
    require(process.returncode == 0, f"Execution failed; original output retained in {log.name}")
    return receipt


def core_result(run: dict) -> dict:
    from adebench.site import core

    sections = {s["name"]: s for s in run["sections"]}
    names = ("door", "updates", "time", "abstention")
    require(all(n in sections for n in names), "Incomplete Core sections")
    weights = {n: sections[n]["weight"] for n in names}
    require(weights == {"door": 25, "updates": 10, "time": 10, "abstention": 10}, "Core weights changed")
    require(all(sections[n]["score"] is not None for n in names), "A Core section was not measured")
    points, measured, missing = core(run)
    require(measured == 55 and not missing, "Incomplete upstream Core calculation")
    return {"points": points, "denominator": measured, "percentage": points / measured * 100,
            "calculation": "unchanged adebench.site.core (upstream board rounding)",
            "sections": {n: {"score": sections[n]["score"], "counts": sections[n]["counts"]} for n in names},
            "door_characters_mean": sections["door"]["measures"]["mean_door_text_chars"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--door", choices=("recall", "current-snapshot", "topic-catalog"),
                        help="Override the recorded door for a separate control run")
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=1,
                        help="Concurrent isolated runs. Do not compare timings across worker counts.")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    require(not args.output.exists(), "Output directory must be new")
    args.output.mkdir(parents=True)
    output = args.output.resolve()
    plan = json.loads(PROVENANCE.read_text(encoding="utf-8"))["reproduction"]
    if args.door:
        plan["door"] = args.door
    door = plan["door"]
    require(door in {"recall", "current-snapshot", "topic-catalog"}, "Unknown door")
    before = preflight(plan)
    write_new(output / "preflight.json", before)
    if args.preflight_only:
        print(json.dumps({"status": "PREFLIGHT_PASS", "model_calls": 0, "benchmark_runs": 0}))
        return 0
    environment = {k: v for k, v in os.environ.items() if not k.startswith("ADEBENCH_")}
    environment.update({"MEMORY_BOOK_TEXT_BACKEND": "native", "ADEBENCH_TZ": "UTC",
                        "ADEBENCH_LIVE_STATE_KEY": "", "PYTHONHASHSEED": "0"})
    started = utc()
    write_new(output / "execution-started.json", {"started_utc": started, "plan_sha256": before["plan_sha256"],
                                                 "door": door, "scheduled_runs": plan["runs"], "workers": args.workers, "no_automatic_retry": True})

    def evaluate(spec):
        name, trial = spec["set"], spec["trial"]
        require(name in {"quick", "public2"}, "Only the two public sets are authorized")
        run_dir = output / f"{name}-trial{trial}"
        run_dir.mkdir()
        runtime = run_dir / "runtime"
        runtime.mkdir(parents=True, exist_ok=False)
        database = runtime / "memory.sqlite"
        if door == "topic-catalog":
            world = ROOT / "sets" / name / "world.json"
            data = json.loads(world.read_bytes())
            original_count = sum(len(data.get(k, [])) for k in ("cards", "facts", "corrections", "aliases", "episodes"))
            env = dict(environment, ADEBENCH_AI_MEMORY_BOOK_WORLD=str(world))
            imported = {"world_sha256": digest(world), "records": original_count, "mode": "in-process"}
            write_new(run_dir / "import.json", imported)
        else:
            env = dict(environment, ADEBENCH_AI_MEMORY_BOOK_DB=str(database))
            imported = run_child([sys.executable, "-B", "examples/ai_memory_book_import.py", "--set", f"sets/{name}",
                                  "--database", str(database), "--receipt", str(run_dir / "import.json")],
                                 env, run_dir / "import.log")
        evaluated = run_child([sys.executable, "-B", "-m", "adebench", "--adapter", "adebench.ai_memory_book:AiMemoryBookAdapter",
                              "--brain", "ai-memory-book:local", "--door", door, "--cases", f"sets/{name}/cases",
                              "--history", str(run_dir / "reports"), "--sections", "door", "updates", "time", "abstention",
                              "--no-sandbox-test", "--write-back"], env, run_dir / "evaluation.log")
        reports = list((run_dir / "reports").glob("*.json"))
        require(len(reports) == 1, "Expected one complete upstream JSON report")
        report_path = reports[0]
        report = json.loads(report_path.read_text())
        sections = {s["name"]: s for s in report["sections"]}
        for section, filename in (("door", "questions.json"), ("abstention", "abstention.json")):
            expected = len(json.loads((ROOT / "sets" / name / "cases" / filename).read_text()))
            require(sections[section]["measures"]["questions"] == expected, "Public question coverage mismatch")
            require(len(sections[section]["cases"]) == expected, "Public question case coverage mismatch")
        require(report["config"]["sections"] == ["door", "updates", "time", "abstention"], "Wrong evaluated scope")
        require(report["config"]["updates_probe"] is True, "Official update probe did not run")
        require(report["config"]["door"] == sections["health"]["measures"]["door"] == door,
                "Provider door differs from the requested configuration")
        from memory_book import MemoryBook
        from adebench.ai_memory_book import DEFAULT_PROJECT
        if door == "topic-catalog":
            health = sections["health"]["measures"]
            require(health["catalog_sources_unchanged"], "Probe cleanup changed catalog sources")
            remaining = health["source_sessions"]
        else:
            with MemoryBook(database) as book:
                original_count = json.loads((run_dir / "import.json").read_text())["records"]
                remaining = len(book.export(project=DEFAULT_PROJECT))
        require(remaining == original_count, "Benchmark probe cleanup changed source count")
        result = {"set": name, "trial": trial, "import": imported, "evaluation": evaluated,
                  "report": report_path.relative_to(output).as_posix(), "report_sha256": digest(report_path),
                  "original_sources_after_probe_cleanup": remaining, "core": core_result(report)}
        write_new(run_dir / "execution.json", result)
        print(json.dumps({"completed": f"{name}-{trial}", "core": result["core"]}), flush=True)
        return result

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        all_results = list(pool.map(evaluate, plan["runs"]))
    final_plan = json.loads(PROVENANCE.read_text(encoding="utf-8"))["reproduction"]
    if args.door:
        final_plan["door"] = args.door
    after = preflight(final_plan)
    require(before == after, "Runtime/source identity changed across evaluation")
    write_new(output / "postflight.json", after)
    aggregates = {}
    for name in ("quick", "public2"):
        values = [r["core"]["points"] for r in all_results if r["set"] == name]
        require(len(values) == 3, "Missing frozen repeat")
        aggregates[name] = {"runs": 3, "points": values, "mean_points": round(sum(values) / 3, 1),
                            "denominator": 55, "mean_percentage": sum(values) / 3 / 55 * 100,
                            "min_points": min(values), "max_points": max(values)}
    write_new(output / "summary.json", {"status": "COMPLETE_FROZEN_PUBLIC_BASELINE", "started_utc": started,
                                       "completed_utc": utc(), "plan_sha256": before["plan_sha256"],
                                       "door": door, "aggregates": aggregates, "runs": all_results,
                                       "organizer_acceptance": False, "private_holdout_executed": False,
                                       "scope": "community Core comparison; not an academic or organizer-confirmed rank"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
