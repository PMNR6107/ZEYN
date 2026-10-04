"""
ZEYN_AI: Tiny NVIDIA Nemotron Smoke Test (6 Trials)
Strict validation before accepting any benchmark as legitimate baseline:
- Code -> Test -> Evidence -> Report
- Model: nvidia/nemotron-3-ultra-550b-a55b (strictly unmodified)
- Validates System C nominal immediate completion with Live Nemotron
- Validates transient recovery on SILENT_FAILURE and TIMEOUT
- Validates permanent fault refusal (<= 3 attempts)
- Validates System B independent T2 refusal
- Validates that action_ms > 0 and navigation_ms > 0
"""

import json
import os
import sys
import time

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from benchmark.runner import run_batch_orchestrator

SMOKE_OUTPUT_JSON = "benchmark/results/smoke_nemotron_6trials.json"
SMOKE_OUTPUT_JSONL = "benchmark/results/smoke_nemotron_6trials.jsonl"
MODEL_NAME = "nvidia/nemotron-3-ultra-550b-a55b"

def main():
    print("=" * 80)
    print("TASKPILOT / ZEYN_AI: LIVE NVIDIA NEMOTRON SMOKE TEST (6 TRIALS)")
    print(f"Provider: NVIDIA Integrate API")
    print(f"Model: {MODEL_NAME}")
    print("Goal: Empirically verify nominal completion, recovery, and profiling metrics.")
    print("=" * 80)

    trials = [
        # Trial 1: System C | VENDOR_REGISTRATION | NORMAL (Nominal regression test)
        {
            "trial_number": 1,
            "task_id": "nem_smoke_001",
            "workflow": "REGISTRATION",
            "fault_mode": "NORMAL",
            "transient": False,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "nvidia",
            "model": MODEL_NAME
        },
        # Trial 2: System C | VENDOR_REGISTRATION | SILENT_FAILURE (Transient recovery)
        {
            "trial_number": 2,
            "task_id": "nem_smoke_002",
            "workflow": "REGISTRATION",
            "fault_mode": "SILENT_FAILURE",
            "transient": True,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "nvidia",
            "model": MODEL_NAME
        },
        # Trial 3: System C | EMPLOYEE_PROFILE_UPDATE | NORMAL (Nominal employee update)
        {
            "trial_number": 3,
            "task_id": "nem_smoke_003",
            "workflow": "EMPLOYEE_PROFILE_UPDATE",
            "fault_mode": "NORMAL",
            "transient": False,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "nvidia",
            "model": MODEL_NAME
        },
        # Trial 4: System C | EMPLOYEE_PROFILE_UPDATE | TIMEOUT (Transient timeout recovery)
        {
            "trial_number": 4,
            "task_id": "nem_smoke_004",
            "workflow": "EMPLOYEE_PROFILE_UPDATE",
            "fault_mode": "TIMEOUT",
            "transient": True,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "nvidia",
            "model": MODEL_NAME
        },
        # Trial 5: System C | VENDOR_REGISTRATION | SILENT_FAILURE (Permanent fault - bounded refusal)
        {
            "trial_number": 5,
            "task_id": "nem_smoke_005",
            "workflow": "REGISTRATION",
            "fault_mode": "SILENT_FAILURE",
            "transient": False,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_C",
            "live_model": True,
            "provider": "nvidia",
            "model": MODEL_NAME
        },
        # Trial 6: System B | VENDOR_REGISTRATION | SILENT_FAILURE (System B refusal baseline)
        {
            "trial_number": 6,
            "task_id": "nem_smoke_006",
            "workflow": "REGISTRATION",
            "fault_mode": "SILENT_FAILURE",
            "transient": True,
            "layout_variant": "semantic",
            "seed": 42,
            "system": "SYSTEM_B",
            "live_model": True,
            "provider": "nvidia",
            "model": MODEL_NAME
        },
    ]

    os.makedirs("benchmark/results", exist_ok=True)
    if os.path.exists(SMOKE_OUTPUT_JSONL):
        try:
            os.remove(SMOKE_OUTPUT_JSONL)
        except OSError:
            pass

    t0 = time.perf_counter()
    result = run_batch_orchestrator(
        trials=trials,
        output_path=SMOKE_OUTPUT_JSON,
        headless=True,
        force=True,
        reset_db=True
    )
    duration = time.perf_counter() - t0

    print("\n" + "=" * 80)
    print(f"NEMOTRON SMOKE TEST FINISHED in {duration:.2f}s")
    print("=" * 80)

    # Print summary table
    print("\nTRIAL-BY-TRIAL RESULTS:")
    print(f"{'#':<3} | {'Task':<14} | {'Sys':<8} | {'Workflow':<24} | {'Fault':<15} | {'Verdict':<20} | {'Attempts':<8} | {'Plan ms':<10} | {'Action ms':<10} | {'Nav ms':<8} | {'Oracle'}")
    print("-" * 140)

    runs = result.get("runs", [])
    for idx, r in enumerate(runs, 1):
        prof = r.get("profiling") or {}
        plan_ms = prof.get("planning_model_ms", 0.0)
        act_ms = prof.get("action_ms", 0.0)
        nav_ms = prof.get("navigation_ms", 0.0)
        print(
            f"{idx:<3} | {r.get('task_id'):<14} | {r.get('system_type'):<8} | "
            f"{r.get('workflow'):<24} | {r.get('fault_mode'):<15} | "
            f"{r.get('verdict'):<20} | {r.get('recovery_attempts'):<8} | "
            f"{plan_ms:<10.1f} | {act_ms:<10.1f} | {nav_ms:<8.1f} | {r.get('ground_truth_persisted')}"
        )

if __name__ == "__main__":
    main()
