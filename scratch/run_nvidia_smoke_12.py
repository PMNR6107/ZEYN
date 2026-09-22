"""
NVIDIA GLM-5.3 12-Trial Validation Smoke Test
Validates that NvidiaGateway (GLM-5.3) preserves all benchmark semantics:
- NORMAL success
- SILENT_FAILURE (visual deception trap on A, T2 caught on B, recovered on C)
- HTTP_500 (honest stop on A, recovered on C)
- TIMEOUT (honest stop on A, refusal on B)
- LAYOUT_SHIFT (refusal on B, semantic recovery on C)
- TRANSIENT_FAILURE (recovered on C)
"""

import json
import os
import sys
import time
from typing import Dict, Any, List

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from benchmark.runner import run_batch_orchestrator, BenchmarkRunResult
from mock_env.database import init_mock_db

nvidia_smoke_trials = [
    # --- SYSTEM A (4 trials) ---
    {"trial_number": 1, "task_id": "nv_a_norm", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "provider": "nvidia"},
    {"trial_number": 2, "task_id": "nv_a_silent", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "provider": "nvidia"},
    {"trial_number": 3, "task_id": "nv_a_500", "workflow": "REGISTRATION", "fault_mode": "HTTP_500", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "provider": "nvidia"},
    {"trial_number": 4, "task_id": "nv_a_timeout", "workflow": "CANCELLATION", "fault_mode": "TIMEOUT", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "provider": "nvidia"},

    # --- SYSTEM B (4 trials) ---
    {"trial_number": 5, "task_id": "nv_b_norm", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B", "provider": "nvidia"},
    {"trial_number": 6, "task_id": "nv_b_silent", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B", "provider": "nvidia"},
    {"trial_number": 7, "task_id": "nv_b_timeout", "workflow": "CANCELLATION", "fault_mode": "TIMEOUT", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B", "provider": "nvidia"},
    {"trial_number": 8, "task_id": "nv_b_layout", "workflow": "REGISTRATION", "fault_mode": "LAYOUT_SHIFT", "transient": False, "layout_variant": "obfuscated", "seed": 42, "system": "SYSTEM_B", "provider": "nvidia"},

    # --- SYSTEM C (4 trials) ---
    {"trial_number": 9, "task_id": "nv_c_norm", "workflow": "CANCELLATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "provider": "nvidia"},
    {"trial_number": 10, "task_id": "nv_c_500_trans", "workflow": "REGISTRATION", "fault_mode": "HTTP_500", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "provider": "nvidia"},
    {"trial_number": 11, "task_id": "nv_c_silent_trans", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "provider": "nvidia"},
    {"trial_number": 12, "task_id": "nv_c_layout_sem", "workflow": "REGISTRATION", "fault_mode": "LAYOUT_SHIFT", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "provider": "nvidia"},
]


if __name__ == "__main__":
    output_path = "benchmark/results/nvidia_glm53_smoke_12.json"

    print("\n============================================================")
    print("EXECUTING NVIDIA GLM-5.3 12-TRIAL SMOKE TEST")
    print("============================================================")
    print(f"Total Trials: {len(nvidia_smoke_trials)}")
    print(f"Output: {output_path}\n")

    payload = run_batch_orchestrator(
        trials=nvidia_smoke_trials,
        output_path=output_path,
        headless=True,
        append_mode=False,
        force=True,
        reset_db=False
    )

    print("\n============================================================")
    print("NVIDIA GLM-5.3 SMOKE TEST SUMMARY")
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
