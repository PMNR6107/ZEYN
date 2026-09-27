import json

src_file = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl"
with open(src_file, "r", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]

target_tasks = ["task_036", "task_028", "task_016"]

print(f"Inspecting target tasks: {target_tasks}")
for r in rows:
    if r.get("task_id") in target_tasks:
        print("=" * 80)
        print(f"Task: {r.get('task_id')} | Sys: {r.get('system_type')} | Mode: {r.get('fault_mode')} | Transient: {r.get('is_transient')}")
        print(f"Verdict: {r.get('verdict')} | Claimed: {r.get('claimed_completion')} | Oracle: {r.get('ground_truth_persisted')}")
print("\n--- MATRIX CONFIGURATION FOR THESE TASKS ---")
import sys
sys.path.insert(0, ".")
from benchmark.runner import build_benchmark_matrix
matrix = build_benchmark_matrix(profile='resilience', catalog='v3', seeds=[42])
for t in matrix:
    if t['task_id'] in target_tasks:
        tnum = t['trial_number']
        emp_id = 1000 + ((tnum % 50) + 1)
        print(f"Task: {t['task_id']} | Sys: {t['system']} | TrialNum: {tnum} | EmpID: {emp_id} | Mode: {t['fault_mode']} | Trans: {t['transient']}")

