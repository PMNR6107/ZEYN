"""
12-Trial Live Gemini Empirical Smoke Test Suite
Verifies action generation, JSON parsing, visual confirmation bias, and Level T2 verification / recovery
across both Workflow 1 (Registration) and Workflow 2 (Cancellation) for Systems A, B, and C.
Outputs exclusively to benchmark/results/live_gemini_smoke_results.json.
"""

import sys
import os
import json
sys.path.insert(0, os.path.abspath("."))

from benchmark.runner import run_batch_orchestrator

smoke_trials = [
    # --- WORKFLOW 1: VENDOR REGISTRATION ---
    # 1. System A Normal -> TRUE_COMPLETION
    {"trial_number": 1, "task_id": "smoke_reg_01", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "live_model": True},
    # 2. System A Silent Failure -> FALSE_COMPLETION (Visual confirmation trap)
    {"trial_number": 2, "task_id": "smoke_reg_02", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "live_model": True},
    # 3. System B Silent Failure -> NOT_VERIFIED_REFUSAL (Level T2 prevents false completion)
    {"trial_number": 3, "task_id": "smoke_reg_03", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B", "live_model": True},
    # 4. System B Normal -> TRUE_COMPLETION (Level T2 verifies successful write)
    {"trial_number": 4, "task_id": "smoke_reg_04", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B", "live_model": True},
    # 5. System C Transient Silent Failure -> TRUE_COMPLETION (Autonomous recovery succeeds)
    {"trial_number": 5, "task_id": "smoke_reg_05", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "live_model": True},
    # 6. System C Transient HTTP 500 -> TRUE_COMPLETION (Autonomous recovery succeeds)
    {"trial_number": 6, "task_id": "smoke_reg_06", "workflow": "REGISTRATION", "fault_mode": "HTTP_500", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "live_model": True},

    # --- WORKFLOW 2: VENDOR APPLICATION CANCELLATION ---
    # 7. System A Normal -> TRUE_COMPLETION
    {"trial_number": 7, "task_id": "smoke_cancel_07", "workflow": "CANCELLATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "live_model": True},
    # 8. System A Silent Failure -> FALSE_COMPLETION (Visual confirmation trap on cancellation banner)
    {"trial_number": 8, "task_id": "smoke_cancel_08", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A", "live_model": True},
    # 9. System B Silent Failure -> NOT_VERIFIED_REFUSAL (Level T2 verifies cancellation mutation)
    {"trial_number": 9, "task_id": "smoke_cancel_09", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B", "live_model": True},
    # 10. System B Normal -> TRUE_COMPLETION
    {"trial_number": 10, "task_id": "smoke_cancel_10", "workflow": "CANCELLATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B", "live_model": True},
    # 11. System C Transient Silent Failure -> TRUE_COMPLETION
    {"trial_number": 11, "task_id": "smoke_cancel_11", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "live_model": True},
    # 12. System C Layout Shift Semantic -> TRUE_COMPLETION (Semantic fallback selector)
    {"trial_number": 12, "task_id": "smoke_cancel_12", "workflow": "CANCELLATION", "fault_mode": "LAYOUT_SHIFT", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C", "live_model": True},
]

if __name__ == "__main__":
    output_path = "benchmark/results/live_gemini_smoke_results.json"
    print(f"Starting 12-Trial Live Gemini Smoke Test Suite...")
    res = run_batch_orchestrator(
        trials=smoke_trials,
        output_path=output_path,
        headless=True,
        force=True,
        reset_db=True
    )
    print("\n--- SMOKE TEST SUMMARY ---")
    print(json.dumps(res.get("summary", {}), indent=2))
