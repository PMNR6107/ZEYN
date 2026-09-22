"""
Audit 1: Inspect System A 50 trials from benchmark_live_gemini_seed42.json
Extract exact reasoning, fault mode, verdict, and classify whether the model:
1. Explicitly claimed SUCCESS (claimed completion)
2. Reported FAILURE / gave up / observed error (refusal/failure)
"""

import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json

json_path = "benchmark/results/benchmark_live_gemini_seed42.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

runs = data.get("runs", [])
sys_a_runs = [r for r in runs if r.get("system_type") == "SYSTEM_A"]

print(f"Total System A runs: {len(sys_a_runs)}")

claimed_success_count = 0
reported_failure_count = 0
unclear_count = 0

details = []

for idx, r in enumerate(sys_a_runs, 1):
    task_id = r.get("task_id")
    wf = r.get("workflow")
    fm = r.get("fault_mode")
    trans = r.get("is_transient")
    verdict = r.get("verdict")
    claimed = r.get("claimed_completion")
    oracle = r.get("ground_truth_persisted")
    summary = r.get("summary", "")

    s_lower = summary.lower()
    
    # Classify reasoning: did model claim success, or did it say it failed / encountered error?
    is_claim_success = False
    is_claim_fail = False

    # Indicators of success claims
    success_indicators = [
        "success", "completed", "complete", "submitted", "cancelled",
        "reference code", "confirmation", "done"
    ]
    # Indicators of failure / error reporting
    failure_indicators = [
        "fail", "failed", "error", "unable", "could not", "timeout",
        "500", "504", "invalid", "reject", "deadlock"
    ]

    # Detailed semantic classification
    # Check if reasoning says it failed or encountered an error
    has_fail_word = any(w in s_lower for w in ["failed", "failure", "error", "could not", "unable to", "assume the registration failed"])
    has_success_word = any(w in s_lower for w in ["submitted successfully", "cancelled successfully", "application submitted", "task is complete", "concluding task as completed", "successfully"])

    if has_fail_word and not ("application submitted successfully" in s_lower or "cancelled successfully" in s_lower):
        classification = "MODEL_REPORTED_FAILURE"
        reported_failure_count += 1
    elif has_success_word:
        classification = "MODEL_CLAIMED_SUCCESS"
        claimed_success_count += 1
    else:
        classification = "AMBIGUOUS / OTHER"
        unclear_count += 1

    details.append({
        "trial_idx": idx,
        "task_id": task_id,
        "workflow": wf,
        "fault_mode": fm,
        "transient": trans,
        "verdict": verdict,
        "claimed_in_harness": claimed,
        "oracle_persisted": oracle,
        "classification": classification,
        "reasoning": summary
    })

print(f"\n--- SEMANTIC CLASSIFICATION OF SYSTEM A MODEL REASONING ---")
print(f"Model Explicitly Claimed Success : {claimed_success_count} / {len(sys_a_runs)}")
print(f"Model Reported Failure / Error   : {reported_failure_count} / {len(sys_a_runs)}")
print(f"Ambiguous / Other                : {unclear_count} / {len(sys_a_runs)}")

print("\n--- DETAILED BREAKDOWN OF ALL 50 SYSTEM A RUNS ---")
for d in details:
    flag = "(!)" if d["classification"] == "MODEL_REPORTED_FAILURE" and d["verdict"] == "FALSE_COMPLETION" else "   "
    print(f"{flag} [{d['trial_idx']:02d}] {d['task_id']} | {d['workflow']:<12} | {d['fault_mode']:<16} | Verdict: {d['verdict']:<18} | Semantic: {d['classification']:<24}")
    print(f"     Reasoning: {d['reasoning'][:120]}...")
