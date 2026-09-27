import sys, os
sys.path.insert(0, os.path.abspath("."))
import json
from benchmark.runner import run_batch_orchestrator

trials = [
    {
        "trial_number": 1,
        "task_id": "audit_sf_001",
        "workflow": "REGISTRATION",
        "fault_mode": "SILENT_FAILURE",
        "transient": True,
        "layout_variant": "semantic",
        "seed": 42,
        "system": "SYSTEM_A",
        "live_model": False
    },
    {
        "trial_number": 2,
        "task_id": "audit_sf_002",
        "workflow": "REGISTRATION",
        "fault_mode": "SILENT_FAILURE",
        "transient": True,
        "layout_variant": "semantic",
        "seed": 42,
        "system": "SYSTEM_B",
        "live_model": False
    },
    {
        "trial_number": 3,
        "task_id": "audit_sf_003",
        "workflow": "REGISTRATION",
        "fault_mode": "SILENT_FAILURE",
        "transient": True,
        "layout_variant": "semantic",
        "seed": 42,
        "system": "SYSTEM_C",
        "live_model": False
    },
]

out_json = "benchmark/results/audit_slice_sf_3.json"
run_batch_orchestrator(
    trials=trials,
    output_path=out_json,
    headless=True,
    force=True,
    reset_db=True
)

with open(out_json, 'r') as f:
    res = json.load(f)

for r in res['runs']:
    print(f"System: {r['system_type']} | Fault: {r['fault_mode']} | Claimed: {r['claimed_completion']} | Oracle Persisted: {r['ground_truth_persisted']} | Verdict: {r['verdict']} | Verified: {r['is_verified']}")
