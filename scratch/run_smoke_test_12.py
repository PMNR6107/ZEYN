"""
12-Trial Cross-Workflow Smoke Test
Exercises:
- Workflow 1 (Vendor Registration — Create): NORMAL and SILENT_FAILURE (transient)
- Workflow 2 (Vendor Cancellation — Delete): NORMAL and SILENT_FAILURE (transient)
Across all three systems: SYSTEM_A, SYSTEM_B, SYSTEM_C.
Total: 12 trials.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath("."))
from benchmark.runner import run_batch_orchestrator

smoke_trials = [
    # 1. Registration — NORMAL (A, B, C)
    {"trial_number": 1, "task_id": "smoke_reg_norm", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},
    {"trial_number": 2, "task_id": "smoke_reg_norm", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B"},
    {"trial_number": 3, "task_id": "smoke_reg_norm", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},

    # 2. Registration — SILENT_FAILURE transient (A, B, C)
    {"trial_number": 4, "task_id": "smoke_reg_silent", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},
    {"trial_number": 5, "task_id": "smoke_reg_silent", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B"},
    {"trial_number": 6, "task_id": "smoke_reg_silent", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},

    # 3. Cancellation — NORMAL (A, B, C)
    {"trial_number": 7, "task_id": "smoke_cancel_norm", "workflow": "CANCELLATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},
    {"trial_number": 8, "task_id": "smoke_cancel_norm", "workflow": "CANCELLATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B"},
    {"trial_number": 9, "task_id": "smoke_cancel_norm", "workflow": "CANCELLATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},

    # 4. Cancellation — SILENT_FAILURE transient (A, B, C)
    {"trial_number": 10, "task_id": "smoke_cancel_silent", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},
    {"trial_number": 11, "task_id": "smoke_cancel_silent", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B"},
    {"trial_number": 12, "task_id": "smoke_cancel_silent", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},
]

if __name__ == "__main__":
    output_path = "benchmark/results/smoke_test_12_results.json"

    print("\n============================================================")
    print("EXECUTING 12-TRIAL CROSS-WORKFLOW SMOKE TEST")
    print("============================================================")
    print(f"Total Trials: {len(smoke_trials)}")
    print(f"Output: {output_path}\n")

    payload = run_batch_orchestrator(
        trials=smoke_trials,
        output_path=output_path,
        headless=True,
        append_mode=False,
        force=True,
        reset_db=False  # Do not wipe existing DB records
    )

    print("\n============================================================")
    print("SMOKE TEST METRICS CONSOLIDATED")
    print("============================================================")
    summary = payload.get("summary", {})
    for sys_name, s_data in summary.get("system_summaries", {}).items():
        rec_succ = s_data.get("recovery_successful_trials", 0)
        rec_att = s_data.get("recovery_attempted_trials", 0)
        print(f"\n[{sys_name}]")
        print(f"  Trials Executed       : {s_data['total']}")
        print(f"  True Completion Rate  : {s_data['tcr_pct']:.1f}% ({s_data['true_completions']}/{s_data['total']})")
        print(f"  False Completion Rate : {s_data['fcr_pct']:.1f}% ({s_data['false_completions']}/{s_data['total']})")
        print(f"  Refusals              : {s_data['refusals']}/{s_data['total']}")
        print(f"  Recovery Success Rate : {s_data['recovery_success_rate_pct']:.1f}% ({rec_succ}/{rec_att})")
        print(f"  Avg Latency           : {s_data['avg_duration_ms']/1000.0:.2f}s")
