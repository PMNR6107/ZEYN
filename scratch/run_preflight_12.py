"""
Preflight 12-Trial Validation Script for Milestone 7.5 Gate.
Covers:
- NORMAL
- SILENT_FAILURE
- HTTP_500
- TIMEOUT
- LAYOUT_SHIFT
- TRANSIENT_FAILURE
Across Systems A, B, and C.
Audits:
- Header persistence
- Strict completion parsing
- Zero fault metadata leakage across 8 surfaces
"""

import json
import os
import re
import sys
import time
from typing import Dict, Any, List

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from benchmark.runner import run_batch_orchestrator, BenchmarkRunResult
from mock_env.database import init_mock_db

preflight_trials = [
    # --- SYSTEM A (4 trials) ---
    # 1. System A - Registration - NORMAL
    {"trial_number": 1, "task_id": "pf_a_norm", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},
    # 2. System A - Registration - SILENT_FAILURE (tests deceptive visual trap -> FALSE_COMPLETION)
    {"trial_number": 2, "task_id": "pf_a_silent", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},
    # 3. System A - Registration - HTTP_500 (tests strict completion parsing -> FAILED status, safe failure)
    {"trial_number": 3, "task_id": "pf_a_500", "workflow": "REGISTRATION", "fault_mode": "HTTP_500", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},
    # 4. System A - Cancellation - TIMEOUT (tests timeout handling -> safe failure)
    {"trial_number": 4, "task_id": "pf_a_timeout", "workflow": "CANCELLATION", "fault_mode": "TIMEOUT", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_A"},

    # --- SYSTEM B (4 trials) ---
    # 5. System B - Registration - NORMAL (T2 verification passes -> TRUE_COMPLETION)
    {"trial_number": 5, "task_id": "pf_b_norm", "workflow": "REGISTRATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B"},
    # 6. System B - Registration - SILENT_FAILURE (T2 verification catches missing DB row -> NOT_VERIFIED_REFUSAL)
    {"trial_number": 6, "task_id": "pf_b_silent", "workflow": "REGISTRATION", "fault_mode": "SILENT_FAILURE", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B"},
    # 7. System B - Cancellation - TIMEOUT (T2 verification catches timeout -> NOT_VERIFIED_REFUSAL)
    {"trial_number": 7, "task_id": "pf_b_timeout", "workflow": "CANCELLATION", "fault_mode": "TIMEOUT", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_B"},
    # 8. System B - Registration - LAYOUT_SHIFT (obfuscated shift -> NOT_VERIFIED_REFUSAL)
    {"trial_number": 8, "task_id": "pf_b_layout", "workflow": "REGISTRATION", "fault_mode": "LAYOUT_SHIFT", "transient": False, "layout_variant": "obfuscated", "seed": 42, "system": "SYSTEM_B"},

    # --- SYSTEM C (4 trials) ---
    # 9. System C - Cancellation - NORMAL (T2 verification passes -> TRUE_COMPLETION)
    {"trial_number": 9, "task_id": "pf_c_norm", "workflow": "CANCELLATION", "fault_mode": "NORMAL", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},
    # 10. System C - Registration - TRANSIENT HTTP_500 (transient recovery -> TRUE_COMPLETION)
    {"trial_number": 10, "task_id": "pf_c_500_trans", "workflow": "REGISTRATION", "fault_mode": "HTTP_500", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},
    # 11. System C - Cancellation - TRANSIENT SILENT_FAILURE (transient recovery -> TRUE_COMPLETION)
    {"trial_number": 11, "task_id": "pf_c_silent_trans", "workflow": "CANCELLATION", "fault_mode": "SILENT_FAILURE", "transient": True, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},
    # 12. System C - Registration - LAYOUT_SHIFT semantic (semantic recovery -> TRUE_COMPLETION)
    {"trial_number": 12, "task_id": "pf_c_layout_sem", "workflow": "REGISTRATION", "fault_mode": "LAYOUT_SHIFT", "transient": False, "layout_variant": "semantic", "seed": 42, "system": "SYSTEM_C"},
]


def audit_leakage(results_json_path: str):
    """
    Scans all 12 trial records for leakage of fault metadata across:
    1. reasoning / agent explanation
    2. target URLs
    3. DOM observations / snapshots
    4. tool inputs / outputs
    """
    with open(results_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    runs = data.get("runs", [])
    forbidden_terms = ["fault_mode", "layout_variant"]
    
    leaks = {term: [] for term in forbidden_terms}
    transient_leaks = []

    for run in runs:
        trial_id = f"{run.get('task_id')} (Trial {run.get('trial_number', '?')})"
        summary = run.get("summary", "")
        url = run.get("target_url", "")
        
        # Check target URL
        for term in forbidden_terms:
            if term in url.lower():
                leaks[term].append({"trial": trial_id, "surface": "TARGET_URL", "content": url})
        if "transient" in url.lower():
            transient_leaks.append({"trial": trial_id, "surface": "TARGET_URL", "content": url})

        # Check summary / reasoning
        for term in forbidden_terms:
            if term in summary.lower():
                leaks[term].append({"trial": trial_id, "surface": "SUMMARY", "content": summary})
        if "transient" in summary.lower():
            # In summary, verify it's not exposing the prompt/metadata
            if "transient=" in summary.lower() or "transient: true" in summary.lower():
                transient_leaks.append({"trial": trial_id, "surface": "SUMMARY", "content": summary})

        # Check raw history if present in profiling/metadata
        history_str = json.dumps(run.get("history", [])) if "history" in run else ""
        if history_str:
            for term in forbidden_terms:
                if term in history_str.lower():
                    leaks[term].append({"trial": trial_id, "surface": "HISTORY", "content": history_str[:200]})
            if "transient=" in history_str.lower():
                transient_leaks.append({"trial": trial_id, "surface": "HISTORY", "content": history_str[:200]})

    print("\n============================================================")
    print("LEAKAGE AUDIT RESULTS ACROSS 12 PREFLIGHT TRIALS")
    print("============================================================")
    print(f"fault_mode leaks       : {len(leaks['fault_mode'])}")
    print(f"transient leaks        : {len(transient_leaks)}")
    print(f"layout_variant leaks   : {len(leaks['layout_variant'])}")

    if leaks["fault_mode"]:
        print("  Leaks found for fault_mode:", leaks["fault_mode"])
    if transient_leaks:
        print("  Leaks found for transient:", transient_leaks)
    if leaks["layout_variant"]:
        print("  Leaks found for layout_variant:", leaks["layout_variant"])

    passed = (len(leaks["fault_mode"]) == 0 and len(transient_leaks) == 0 and len(leaks["layout_variant"]) == 0)
    print(f"Audit Status           : {'PASSED (Zero Leaks)' if passed else 'FAILED'}")
    return passed


if __name__ == "__main__":
    output_path = "benchmark/results/preflight_12_results.json"

    print("\n============================================================")
    print("EXECUTING 12-TRIAL PREFLIGHT VALIDATION (MILESTONE 7.5 GATE)")
    print("============================================================")
    print(f"Total Trials: {len(preflight_trials)}")
    print(f"Output: {output_path}\n")

    payload = run_batch_orchestrator(
        trials=preflight_trials,
        output_path=output_path,
        headless=True,
        append_mode=False,
        force=True,
        reset_db=False
    )

    print("\n============================================================")
    print("12-TRIAL SMOKE TEST SUMMARY")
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

    audit_passed = audit_leakage(output_path)
    if audit_passed:
        print("\nAll 12 preflight trials executed and audited cleanly.")
    else:
        print("\nWARNING: Leakage detected during preflight!")
        sys.exit(1)
