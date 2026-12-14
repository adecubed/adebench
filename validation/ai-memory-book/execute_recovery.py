"""One explicitly authorized infrastructure recovery of the frozen cohort.

This launcher only checks source identity and disk availability. It calls the
unchanged six-run controller and does not inspect answers, scores or cases.
An existing attempt receipt prevents an accidental second recovery.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from examples.ai_memory_book_run import preflight, require, write_new

HERE = ROOT / "validation/ai-memory-book"
POLICY = HERE / "recovery-policy.json"
MINIMUM_FREE = 1024 ** 3


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def main() -> int:
    policy = json.loads(POLICY.read_text())
    require(policy["maximum_recovery_cohorts"] == 1, "Recovery must be a single cohort")
    plan_path = HERE / "plan.json"
    require(hashlib.sha256(plan_path.read_bytes()).hexdigest() == policy["frozen_plan_sha256"], "Frozen plan changed")
    identity = preflight(json.loads(plan_path.read_text()))
    require(shutil.disk_usage(ROOT).free >= MINIMUM_FREE, "Less than 1 GiB available; recovery not started")
    output = HERE / policy["output_directory"]
    require(not output.exists(), "Recovery output already exists")
    write_new(HERE / "recovery-attempt.json", {"started_utc": utc(), "minimum_free_bytes": MINIMUM_FREE,
              "free_bytes_before": shutil.disk_usage(ROOT).free, "identity": identity,
              "policy_sha256": hashlib.sha256(POLICY.read_bytes()).hexdigest(),
              "automatic_retry": False, "maximum_recovery_cohorts": 1})
    environment = dict(os.environ, MEMORY_BOOK_TEXT_BACKEND="native")
    command = [sys.executable, "-B", "examples/ai_memory_book_run.py", "--output", str(output.relative_to(ROOT))]
    stopped_for_disk = False
    minimum_observed = shutil.disk_usage(ROOT).free
    with (HERE / "recovery-controller.log").open("xb") as log:
        process = subprocess.Popen(command, cwd=ROOT, env=environment, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        while process.poll() is None:
            available = shutil.disk_usage(ROOT).free
            minimum_observed = min(minimum_observed, available)
            if available < MINIMUM_FREE:
                stopped_for_disk = True
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                break
            time.sleep(1)
        log.flush()
        os.fsync(log.fileno())
    receipt = {"finished_utc": utc(), "exit_code": process.returncode,
               "stopped_for_low_disk": stopped_for_disk, "minimum_free_bytes_observed": minimum_observed,
               "automatic_retry": False, "old_cohort_included_in_mean": False}
    write_new(HERE / "recovery-finished.json", receipt)
    print(json.dumps(receipt))
    return 0 if process.returncode == 0 and not stopped_for_disk else 1


if __name__ == "__main__":
    raise SystemExit(main())
