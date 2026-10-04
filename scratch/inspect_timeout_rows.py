import json

src_file = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl"
with open(src_file, "r", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]

for idx, r in enumerate(rows):
    if r["task_id"] in ["task_020", "task_002", "task_037"] and "TimeoutError" in (r.get("summary") or ""):
        print(f"Row {idx+1}: task_id={r['task_id']} | sys={r['system_type']} | dur={r['duration_ms']}ms | verdict={r['verdict']}")
        print(f"  Summary: {r['summary']}")
