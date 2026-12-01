from __future__ import annotations

import gc
import json
import platform
import statistics
import sys
from argparse import ArgumentParser
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter_ns

APP_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = APP_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from expense_tracker.web.expenses import handle_new_expense_get

THRESHOLD_SECONDS = 2.0
WARMUP_ITERATIONS = 200
MEASURED_ITERATIONS_PER_SAMPLE = 1000
SAMPLE_COUNT = 7


def _measure_seconds_per_request() -> float:
    gc.collect()
    gc.disable()
    start = perf_counter_ns()
    try:
        for _ in range(MEASURED_ITERATIONS_PER_SAMPLE):
            handle_new_expense_get(session={"user_id": "perf-user"})
    finally:
        gc.enable()
    end = perf_counter_ns()
    return (end - start) / 1_000_000_000 / MEASURED_ITERATIONS_PER_SAMPLE


def _build_report(samples: list[float]) -> dict[str, object]:
    sorted_samples = sorted(samples)
    p95_index = int(round(0.95 * (len(sorted_samples) - 1)))
    median_seconds = statistics.median(sorted_samples)
    p95_seconds = sorted_samples[p95_index]
    passed = p95_seconds < THRESHOLD_SECONDS

    return {
        "task_id": "IMP-007",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "os": platform.platform(),
            "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "processor": platform.processor() or "unknown",
        },
        "method": {
            "name": "local_route_get_microbenchmark",
            "route": "/expenses/new",
            "measurement_clock": "time.perf_counter_ns",
            "warmup_iterations": WARMUP_ITERATIONS,
            "samples": SAMPLE_COUNT,
            "iterations_per_sample": MEASURED_ITERATIONS_PER_SAMPLE,
            "gc_disabled_during_timing": True,
            "fixed_session_payload": {"user_id": "perf-user"},
            "single_process_run": True,
        },
        "metric": {
            "name": "add_expense_page_load_seconds",
            "unit": "seconds_per_request",
            "threshold": {"operator": "<", "value": THRESHOLD_SECONDS},
            "sample_seconds": sorted_samples,
            "median_seconds": median_seconds,
            "p95_seconds": p95_seconds,
        },
        "result": {"pass": passed, "status": "PASS" if passed else "FAIL"},
    }


def main() -> int:
    parser = ArgumentParser(
        description="Measure local add-expense page-load latency and emit JSON evidence."
    )
    parser.add_argument(
        "--output",
        default=str(APP_ROOT / "docs" / "sdlc" / "evidence" / "imp-007-add-expense-page-load.json"),
        help="Path to write the measurement JSON artifact.",
    )
    args = parser.parse_args()

    for _ in range(WARMUP_ITERATIONS):
        handle_new_expense_get(session={"user_id": "perf-user"})

    samples = [_measure_seconds_per_request() for _ in range(SAMPLE_COUNT)]
    report = _build_report(samples)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"IMP-007 measurement {report['result']['status']}: "
        f"p95={report['metric']['p95_seconds']:.6f}s threshold<{THRESHOLD_SECONDS:.1f}s"
    )
    print(f"Artifact: {output_path}")
    return 0 if report["result"]["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
