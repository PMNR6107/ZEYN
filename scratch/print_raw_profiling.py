import json
import statistics

file = r"benchmark\results\benchmark_resilience_v3_seed42_20260927_100014.jsonl"
rows = [json.loads(line) for line in open(file, encoding="utf-8") if line.strip()]

prof_rows = [r["profiling"] for r in rows if r.get("profiling")]
print(f"Total rows in file: {len(rows)}")
print(f"Rows with profiling dict populated: {len(prof_rows)}")

keys = [
    ("browser_startup_ms", "Browser Startup"),
    ("navigation_ms", "Page Navigation"),
    ("action_ms", "Browser Action"),
    ("observation_ms", "DOM Observation"),
    ("t2_verification_ms", "T2 Verification"),
    ("recovery_ms", "Recovery"),
    ("cleanup_ms", "Teardown / Cleanup")
]

tot_dur_vals = [p.get("total_duration_ms", 0) for p in prof_rows]
tot_mean = statistics.mean(tot_dur_vals)
print(f"Mean total duration across profiled rows: {tot_mean:.1f} ms ({tot_mean/1000:.2f}s)\n")

print(f"{'Component':<22} | {'Mean (ms)':<12} | {'Median (ms)':<12} | {'Min (ms)':<10} | {'Max (ms)':<10} | {'% of Total':<10}")
print("-" * 85)
for k, label in keys:
    vals = [p.get(k, 0.0) for p in prof_rows]
    mean_v = statistics.mean(vals)
    med_v = statistics.median(vals)
    min_v = min(vals)
    max_v = max(vals)
    pct = (mean_v / tot_mean) * 100.0 if tot_mean else 0
    print(f"{label:<22} | {mean_v:>10.2f} ms | {med_v:>10.2f} ms | {min_v:>8.1f} ms | {max_v:>8.1f} ms | {pct:>8.1f} %")
