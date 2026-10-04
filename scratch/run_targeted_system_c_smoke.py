"""
ZEYN_AI: Targeted System C Smoke Test (3 Trials)
Validates the updated System C recovery loop and idempotency guard:
1. Nominal immediate verification (R=0)
2. Transient fault recovery (R=1)
3. Permanent fault bounded refusal (R=3, FCR=0%)
"""

import json
import os
import sys
import time

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmark.runner import run_batch_orchestrator

OUTPUT_JSON = "benchmark/results/targeted_smoke_system_c_3trials.json"
OUTPUT_JSONL = "benchmark/results/targeted_smoke_system_c_3trials.jsonl"


def main():
    print("=" * 80)
    print("TASKPILOT / ZEYN_AI: TARGETED SYSTEM C SMOKE TEST (3 TRIALS)")
    print("Provider: Mistral (codestral-latest)")
    print("Validating: Nominal, Transient Recovery, and Bounded Refusal")
    print("=" * 80)

    trials = [
        # Trial 1: Nominal immediate verification
        {
            "trial_number": 1,
            "task_id": "targeted_smoke_001",
            "workflow": "REGISTRATION",
            "fault_mode": "NORMAL",
            "transient": False,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "mistral"
        },
        # Trial 2: Transient silent failure recovery
        {
            "trial_number": 2,
            "task_id": "targeted_smoke_002",
            "workflow": "REGISTRATION",
            "fault_mode": "SILENT_FAILURE",
            "transient": True,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "mistral"
        },
        # Trial 3: Permanent silent failure bounded refusal (R=3, 0 false completion)
        {
            "trial_number": 3,
            "task_id": "targeted_smoke_003",
            "workflow": "REGISTRATION",
            "fault_mode": "SILENT_FAILURE",
            "transient": False,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "mistral"
        }
    ]

    os.makedirs("benchmark/results", exist_ok=True)
    if os.path.exists(OUTPUT_JSONL):
        try:
            os.remove(OUTPUT_JSONL)
        except OSError:
            pass

    t0 = time.perf_counter()
    result = run_batch_orchestrator(
        trials=trials,
        output_path=OUTPUT_JSON,
        headless=True,
        force=True,
        reset_db=True
    )
    duration = time.perf_counter() - t0

    print("\n" + "=" * 80)
    print(f"TARGETED SMOKE TEST COMPLETED in {duration:.2f}s")
    print("=" * 80)

    print(f"{'#':<3} | {'Task':<20} | {'Fault':<16} | {'Transient':<10} | {'Verdict':<22} | {'Attempts':<9} | {'Oracle'}")
    print("-" * 105)

    runs = result.get("runs", [])
    for idx, r in enumerate(runs, 1):
        print(
            f"{idx:<3} | {r.get('task_id'):<20} | {r.get('fault_mode'):<16} | "
            f"{str(r.get('is_transient')):<10} | {r.get('verdict'):<22} | "
            f"{r.get('recovery_attempts'):<9} | {r.get('ground_truth_persisted')}"
        )


if __name__ == "__main__":
    main()
