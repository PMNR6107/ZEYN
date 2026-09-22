"""
Deep timing breakdown for System B vs System C
"""

import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json
import statistics

with open("benchmark/results/benchmark_live_gemini_seed42.json", "r", encoding="utf-8") as f:
    data = json.load(f)

runs = data.get("runs", [])
b_runs = [r for r in runs if r.get("system_type") == "SYSTEM_B"]
c_runs = [r for r in runs if r.get("system_type") == "SYSTEM_C"]

print(f"Loaded {len(b_runs)} System B runs and {len(c_runs)} System C runs.")

# Extract System B profiling keys
keys = [
    "total_duration_ms", "planning_model_ms", "browser_startup_ms",
    "navigation_ms", "action_ms", "observation_ms",
    "t2_verification_ms", "cleanup_ms"
]

print("\n--- SYSTEM B TIMING TELEMETRY (Mean & p95) ---")
for k in keys:
    vals = [r.get("profiling", {}).get(k, 0.0) / 1000.0 for r in b_runs if r.get("profiling")]
    vals_sorted = sorted(vals)
    p95_idx = min(int(0.95 * len(vals_sorted)), len(vals_sorted) - 1)
    mean_v = statistics.mean(vals)
    p95_v = vals_sorted[p95_idx]
    pct = (mean_v / (statistics.mean([r.get("duration_ms", 0.0)/1000.0 for r in b_runs]))) * 100.0
    print(f"  {k:<20}: Mean = {mean_v:>6.2f}s ({pct:>5.1f}%) | p95 = {p95_v:>6.2f}s")

# Let's inspect System C latency by outcome and attempts
c_nom = [r for r in c_runs if r.get("recovery_attempts") == 0]
c_rec = [r for r in c_runs if r.get("recovery_attempts") > 0 and r.get("verdict") == "TRUE_COMPLETION"]
c_fail = [r for r in c_runs if r.get("verdict") != "TRUE_COMPLETION"]

print(f"\n--- SYSTEM C COHORT LATENCIES ---")
for name, cohort in [("Nominal (18)", c_nom), ("Recovered (27)", c_rec), ("Unrecoverable Refusals (5)", c_fail), ("Overall System C (50)", c_runs)]:
    durations = sorted([r.get("duration_ms", 0.0)/1000.0 for r in cohort])
    steps = [r.get("steps_executed", 0) for r in cohort]
    p95_idx = min(int(0.95 * len(durations)), len(durations) - 1)
    print(f"  {name:<28}: Mean = {statistics.mean(durations):>6.2f}s | Median = {statistics.median(durations):>6.2f}s | p95 = {durations[p95_idx]:>6.2f}s | Avg Steps = {statistics.mean(steps):>4.1f}")

# Calculate recovery overhead:
# Overhead of recovery = Latency of Recovered C - Latency of System B
rec_c_mean = statistics.mean([r.get("duration_ms", 0.0)/1000.0 for r in c_rec])
b_mean = statistics.mean([r.get("duration_ms", 0.0)/1000.0 for r in b_runs])
print(f"\nAutonomous Recovery Overhead:")
print(f"  System B Average Latency : {b_mean:.2f}s")
print(f"  System C Recovered Trial : {rec_c_mean:.2f}s")
print(f"  Delta (Recovery Overhead): +{rec_c_mean - b_mean:.2f}s (due to re-navigation, re-fill, and 2nd model pass)")
