import json
import statistics

src_file = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl"
with open(src_file, "r", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]

c_runs = [r for r in rows if r["system_type"] == "SYSTEM_C"]
c_nominal = [r for r in c_runs if r["recovery_attempts"] == 0 and r["verdict"] == "TRUE_COMPLETION"]
c_recovered = [r for r in c_runs if r["recovery_attempts"] > 0 and r["verdict"] == "TRUE_COMPLETION"]
c_refused = [r for r in c_runs if r["verdict"] == "NOT_VERIFIED_REFUSAL"]

print(f"System C Breakdown (Total N={len(c_runs)}):")
print(f"  Nominal (0 recoveries, True Completion)   : {len(c_nominal)}")
print(f"  Recovered (>0 recoveries, True Completion): {len(c_recovered)}")
print(f"  Refused (Exhausted budget / Refusal)      : {len(c_refused)}")

nom_durs = [r["duration_ms"] / 1000.0 for r in c_nominal]
rec_durs = [r["duration_ms"] / 1000.0 for r in c_recovered]
ref_durs = [r["duration_ms"] / 1000.0 for r in c_refused]

print(f"\nNominal Latency: Mean={statistics.mean(nom_durs):.2f}s | Median={statistics.median(nom_durs):.2f}s")
print(f"Recovered Latency: Mean={statistics.mean(rec_durs):.2f}s | Median={statistics.median(rec_durs):.2f}s")
print(f"Refused Latency: Mean={statistics.mean(ref_durs):.2f}s | Median={statistics.median(ref_durs):.2f}s")

# Recovery overhead calculation
delta = statistics.mean(rec_durs) - statistics.mean(nom_durs)
print(f"\nMean Recovery Overhead (Recovered vs Nominal): +{delta:.2f}s")

# Let's inspect recovery attempts distribution
attempts_dist = {}
for r in c_recovered:
    att = r["recovery_attempts"]
    attempts_dist[att] = attempts_dist.get(att, 0) + 1
print(f"Recovery attempts distribution in successful recoveries: {attempts_dist}")
