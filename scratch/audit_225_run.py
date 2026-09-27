import json

with open("benchmark/results/benchmark_live_gemini_225.jsonl", "r", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

print(f"Total records in 225.jsonl: {len(records)}")

# Group by system
from collections import Counter
verdicts_by_sys = {"SYSTEM_A": Counter(), "SYSTEM_B": Counter(), "SYSTEM_C": Counter()}
seeds_by_sys = {"SYSTEM_A": Counter(), "SYSTEM_B": Counter(), "SYSTEM_C": Counter()}

for r in records:
    st = r["system_type"]
    verdicts_by_sys[st][r["verdict"]] += 1
    seeds_by_sys[st][r["seed"]] += 1

print("\n--- Verdicts by System ---")
for st in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
    print(f"\n{st} (total={sum(verdicts_by_sys[st].values())}):")
    for v, c in verdicts_by_sys[st].items():
        print(f"  {v}: {c}")

print("\n--- Seeds by System ---")
for st in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
    print(f"{st}: {dict(seeds_by_sys[st])}")

# Check when HTTP 402 started affecting calls
# In records, let's see which records have summary or error indicating 402
records_402 = []
for i, r in enumerate(records, 1):
    sum_text = (r.get("summary") or "").lower()
    if "402" in sum_text or "credit" in sum_text:
        records_402.append((i, r["task_id"], r["system_type"], r["verdict"], r["summary"][:80]))

print(f"\nRecords mentioning 402/credit in summary: {len(records_402)}")
for rec in records_402[:5]:
    print(f"  Trial {rec[0]} | {rec[1]} | {rec[2]} | {rec[3]} | {rec[4]}")
