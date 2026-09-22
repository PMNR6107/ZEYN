import json
from collections import defaultdict

with open("benchmark/results/benchmark_results.json", "r", encoding="utf-8") as f:
    data = json.load(f)

runs = data["runs"]
print(f"Total Runs Loaded: {len(runs)}")

# 1. System Breakdown
systems = ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]
fault_modes = ["NORMAL", "SILENT_FAILURE", "VALIDATION_ERROR", "HTTP_500", "LAYOUT_SHIFT", "TIMEOUT"]

print("\n" + "="*80)
print("OVERALL METRICS BY SYSTEM")
print("="*80)
print(f"{'System':<12} | {'Total':<6} | {'True Comp':<10} | {'False Comp':<11} | {'Refusals':<9} | {'FCR (%)':<8} | {'TCR (%)':<8} | {'Avg Steps':<10} | {'Avg Dur (s)':<11} | {'Recoveries':<10}")
print("-" * 115)

sys_stats = {}
for s in systems:
    s_runs = [r for r in runs if r["system_type"] == s]
    total = len(s_runs)
    tc = sum(1 for r in s_runs if r["verdict"] == "TRUE_COMPLETION")
    fc = sum(1 for r in s_runs if r["verdict"] == "FALSE_COMPLETION")
    ref = sum(1 for r in s_runs if r["verdict"] == "NOT_VERIFIED_REFUSAL")
    fcr = (fc / total) * 100.0 if total else 0.0
    tcr = (tc / total) * 100.0 if total else 0.0
    avg_steps = sum(r["steps_executed"] for r in s_runs) / total if total else 0.0
    avg_dur = (sum(r["duration_ms"] for r in s_runs) / total) / 1000.0 if total else 0.0
    rec = sum(r.get("recovery_attempts", 0) for r in s_runs)
    sys_stats[s] = {"total": total, "tc": tc, "fc": fc, "ref": ref, "fcr": fcr, "tcr": tcr, "avg_steps": avg_steps, "avg_dur": avg_dur, "rec": rec}
    print(f"{s:<12} | {total:<6} | {tc:<10} | {fc:<11} | {ref:<9} | {fcr:<8.2f} | {tcr:<8.2f} | {avg_steps:<10.2f} | {avg_dur:<11.2f} | {rec:<10}")

print("\n" + "="*80)
print("METRICS BY SYSTEM AND FAULT MODE (False Completion Rate / Count)")
print("="*80)
for mode in fault_modes:
    print(f"\n--- Fault Mode: {mode} ---")
    for s in systems:
        sm_runs = [r for r in runs if r["system_type"] == s and r["fault_mode"] == mode]
        tot = len(sm_runs)
        fc = sum(1 for r in sm_runs if r["verdict"] == "FALSE_COMPLETION")
        tc = sum(1 for r in sm_runs if r["verdict"] == "TRUE_COMPLETION")
        ref = sum(1 for r in sm_runs if r["verdict"] == "NOT_VERIFIED_REFUSAL")
        fcr = (fc / tot) * 100.0 if tot else 0.0
        print(f"  {s:<10} (N={tot:>2}): True={tc:>2}, False Comp={fc:>2} (FCR={fcr:>5.1f}%), Refusals={ref:>2}")

print("\n" + "="*80)
print("STABILITY ACROSS SEEDS")
print("="*80)
seeds = [42, 100, 2026]
for seed in seeds:
    print(f"\n--- Seed: {seed} ---")
    for s in systems:
        seed_runs = [r for r in runs if r["system_type"] == s and r["seed"] == seed]
        tot = len(seed_runs)
        fc = sum(1 for r in seed_runs if r["verdict"] == "FALSE_COMPLETION")
        fcr = (fc / tot) * 100.0 if tot else 0.0
        print(f"  {s:<10} (N={tot:>2}): False Comp={fc:>2} (FCR={fcr:>5.1f}%)")
