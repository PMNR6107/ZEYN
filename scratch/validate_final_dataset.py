"""
Comprehensive Programmatic Validation of Final 150-Trial Benchmark Dataset.
Validates:
1. Row count = 150
2. System balance = 50 A, 50 B, 50 C
3. Workflow = EMPLOYEE_PROFILE_UPDATE across all rows
4. No duplicate (task_id, system_type) pairs
5. Required fields completeness
6. Zero missing profiling
7. Valid non-negative durations
8. Cohort metrics (Nominal N=14, Recoverable N=26, Unrecoverable N=10)
9. Statistical latencies (P50, P75, P90, P95, mean, min, max)
"""

import json
import statistics
import sys
from typing import Dict, List, Any

path = "benchmark/results/benchmark_resilience_v3_seed42_20260928_140252.jsonl"
with open(path, "r", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]

print("=" * 60)
print("TASKPILOT V0.2 FINAL BENCHMARK DATASET VALIDATION")
print("=" * 60)
print(f"Dataset path: {path}")
print(f"Total records: {len(rows)}")
assert len(rows) == 150, f"Expected 150 rows, got {len(rows)}"

# 1. System Representation
systems = {s: sum(1 for r in rows if r["system_type"] == s) for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]}
print(f"System distribution: {systems}")
assert systems["SYSTEM_A"] == 50, f"Expected 50 SYSTEM_A, got {systems['SYSTEM_A']}"
assert systems["SYSTEM_B"] == 50, f"Expected 50 SYSTEM_B, got {systems['SYSTEM_B']}"
assert systems["SYSTEM_C"] == 50, f"Expected 50 SYSTEM_C, got {systems['SYSTEM_C']}"

# 2. Workflow Consistency
workflows = set(r["workflow"] for r in rows)
print(f"Workflows present: {workflows}")
assert workflows == {"EMPLOYEE_PROFILE_UPDATE"}, f"Unexpected workflows: {workflows}"

# 3. Duplicate Task Check
task_sys_pairs = [f"{r['system_type']}:{r['task_id']}" for r in rows]
unique_pairs = set(task_sys_pairs)
print(f"Unique (system, task) pairs: {len(unique_pairs)} / 150")
assert len(unique_pairs) == 150, f"Found {150 - len(unique_pairs)} duplicate pairs!"

# 4. Required Fields & Schema Integrity
required_fields = [
    "task_id", "workflow", "system_type", "fault_mode", "claimed_completion",
    "ground_truth_persisted", "verdict", "duration_ms", "recovery_attempts", "profiling"
]
for i, r in enumerate(rows):
    for f_name in required_fields:
        assert f_name in r, f"Row {i} ({r.get('task_id')}) missing field '{f_name}'"
    assert r["duration_ms"] > 0, f"Row {i} has invalid duration: {r['duration_ms']}"
    assert r["profiling"] is not None, f"Row {i} has null profiling!"
    assert isinstance(r["profiling"], dict), f"Row {i} profiling is not a dict!"
print("Schema & Field Completeness: 100% (all 150 records contain required fields & profiling)")

# 5. Fault Modes
fault_distribution = {}
for r in rows:
    fm = r["fault_mode"]
    fault_distribution[fm] = fault_distribution.get(fm, 0) + 1
print(f"Fault mode distribution (total across 3 systems): {fault_distribution}")

# 6. Task Cohorts Ground Truth
# V3 Catalog task breakdown: Nominal (14), Recoverable (26), Unrecoverable (10)
# Check task definitions across tasks
task_ids = sorted(list(set(r["task_id"] for r in rows)))
print(f"Total unique tasks: {len(task_ids)}")
assert len(task_ids) == 50, f"Expected 50 tasks, got {len(task_ids)}"

# Identify cohorts by task properties
# Nominal: fault_mode == NORMAL
# Recoverable: transient == True OR (LAYOUT_SHIFT and layout_variant == 'semantic')
# Unrecoverable: persistent HTTP_500, TIMEOUT, VALIDATION_ERROR, or (LAYOUT_SHIFT and layout_variant == 'obfuscated')
task_cohorts = {}
for r in rows:
    tid = r["task_id"]
    if tid not in task_cohorts:
        fm = r["fault_mode"]
        is_trans = r.get("is_transient", False)
        lv = r.get("layout_variant", "semantic")
        if fm == "NORMAL":
            cohort = "NOMINAL"
        elif is_trans or (fm == "LAYOUT_SHIFT" and lv == "semantic"):
            cohort = "RECOVERABLE"
        else:
            cohort = "UNRECOVERABLE"
        task_cohorts[tid] = cohort

cohort_counts = {}
for tid, c in task_cohorts.items():
    cohort_counts[c] = cohort_counts.get(c, 0) + 1
print(f"Predefined Task Cohorts (N=50 tasks): {cohort_counts}")
assert cohort_counts["NOMINAL"] == 14, f"Expected 14 Nominal tasks, got {cohort_counts.get('NOMINAL')}"
assert cohort_counts["RECOVERABLE"] == 26, f"Expected 26 Recoverable tasks, got {cohort_counts.get('RECOVERABLE')}"
assert cohort_counts["UNRECOVERABLE"] == 10, f"Expected 10 Unrecoverable tasks, got {cohort_counts.get('UNRECOVERABLE')}"

# 7. Metrics Calculation per System
print("\n" + "=" * 60)
print("SYSTEM PERFORMANCE METRICS")
print("=" * 60)

metrics = {}
for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
    s_rows = [r for r in rows if r["system_type"] == s]
    n = len(s_rows)
    
    # Outcomes
    tc = sum(1 for r in s_rows if r["verdict"] == "TRUE_COMPLETION")
    fc = sum(1 for r in s_rows if r["verdict"] == "FALSE_COMPLETION")
    hf = sum(1 for r in s_rows if r["verdict"] == "HONEST_FAILURE")
    ref = sum(1 for r in s_rows if r["verdict"] == "NOT_VERIFIED_REFUSAL")
    fn = sum(1 for r in s_rows if r["verdict"] == "FALSE_NEGATIVE")
    infra = sum(1 for r in s_rows if r.get("infrastructure_failure", False) or r["verdict"] == "INFRASTRUCTURE_TIMEOUT")

    # Rates
    tcr = (tc / n) * 100.0
    fcr = (fc / n) * 100.0
    refusal_rate = ((hf + ref) / n) * 100.0

    # Cohort Breakdown
    nom_rows = [r for r in s_rows if task_cohorts[r["task_id"]] == "NOMINAL"]
    rec_rows = [r for r in s_rows if task_cohorts[r["task_id"]] == "RECOVERABLE"]
    unrec_rows = [r for r in s_rows if task_cohorts[r["task_id"]] == "UNRECOVERABLE"]

    nom_tc = sum(1 for r in nom_rows if r["verdict"] == "TRUE_COMPLETION")
    rec_tc = sum(1 for r in rec_rows if r["verdict"] == "TRUE_COMPLETION")
    unrec_ref = sum(1 for r in unrec_rows if r["verdict"] in ["NOT_VERIFIED_REFUSAL", "HONEST_FAILURE"])

    # Recovery metrics
    tot_rec_attempts = sum(r["recovery_attempts"] for r in s_rows)
    rec_success_trials = sum(1 for r in rec_rows if r["verdict"] == "TRUE_COMPLETION" and r["recovery_attempts"] > 0)
    rec_success_rate = (rec_success_trials / len(rec_rows) * 100.0) if rec_rows else 0.0

    # Latencies in seconds
    durations = [r["duration_ms"] / 1000.0 for r in s_rows]
    durations_sorted = sorted(durations)
    
    # Quantiles
    p50 = statistics.median(durations)
    p75 = statistics.quantiles(durations, n=4)[2]
    p90 = statistics.quantiles(durations, n=10)[8]
    p95 = statistics.quantiles(durations, n=20)[18]
    mean_lat = statistics.mean(durations)
    min_lat = min(durations)
    max_lat = max(durations)

    # 5% trimmed mean (drop lowest 2 and highest 2 of 50 = 4% / 5%)
    trim_k = int(len(durations_sorted) * 0.05)
    trimmed_sample = durations_sorted[trim_k:len(durations_sorted)-trim_k] if trim_k > 0 else durations_sorted
    trimmed_mean = statistics.mean(trimmed_sample)

    metrics[s] = {
        "N": n,
        "true_completions": tc,
        "false_completions": fc,
        "honest_failures": hf,
        "refusals": ref,
        "infra_failures": infra,
        "tcr_pct": tcr,
        "fcr_pct": fcr,
        "refusal_rate_pct": refusal_rate,
        "nominal_completion": f"{nom_tc}/{len(nom_rows)} ({nom_tc/len(nom_rows)*100:.1f}%)",
        "recoverable_completion": f"{rec_tc}/{len(rec_rows)} ({rec_tc/len(rec_rows)*100:.1f}%)",
        "unrecoverable_refusal": f"{unrec_ref}/{len(unrec_rows)} ({unrec_ref/len(unrec_rows)*100:.1f}%)",
        "total_recovery_attempts": tot_rec_attempts,
        "recovery_successful_trials": rec_success_trials,
        "recovery_success_rate_pct": rec_success_rate,
        "latency_p50": p50,
        "latency_p75": p75,
        "latency_p90": p90,
        "latency_p95": p95,
        "latency_mean": mean_lat,
        "latency_trimmed_mean": trimmed_mean,
        "latency_min": min_lat,
        "latency_max": max_lat,
    }

    print(f"\n--- {s} ---")
    print(f"  TCR (Total Completion Rate)  : {tc}/50 ({tcr:.1f}%)")
    print(f"  FCR (False Completion Rate)  : {fc}/50 ({fcr:.1f}%)")
    print(f"  Refusal / Honest Failure     : {hf + ref}/50 ({refusal_rate:.1f}%)")
    print(f"  Nominal Cohort (N=14)        : {nom_tc}/14 ({nom_tc/14*100:.1f}%)")
    print(f"  Recoverable Cohort (N=26)    : {rec_tc}/26 ({rec_tc/26*100:.1f}%)")
    print(f"  Unrecoverable Cohort (N=10)  : {unrec_ref}/10 ({unrec_ref/10*100:.1f}%)")
    print(f"  Total Recovery Attempts      : {tot_rec_attempts}")
    print(f"  Successful Recoveries        : {rec_success_trials}/26 ({rec_success_rate:.1f}%)")
    print(f"  Infrastructure Failures      : {infra}")
    print(f"  Latency P50 (Median)         : {p50:.2f} s")
    print(f"  Latency P75                  : {p75:.2f} s")
    print(f"  Latency P90                  : {p90:.2f} s")
    print(f"  Latency P95                  : {p95:.2f} s")
    print(f"  Latency Mean                 : {mean_lat:.2f} s")
    print(f"  Latency 5% Trimmed Mean      : {trimmed_mean:.2f} s")
    print(f"  Latency Range [Min, Max]     : [{min_lat:.2f} s, {max_lat:.2f} s]")

# Profiling Breakdown Averages
print("\n" + "=" * 60)
print("PROFILING COMPONENT AVERAGES (ms)")
print("=" * 60)
for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
    s_rows = [r for r in rows if r["system_type"] == s]
    prof_keys = [
        "total_duration_ms", "browser_startup_ms", "navigation_ms",
        "action_ms", "observation_ms", "t2_verification_ms", "recovery_ms", "cleanup_ms"
    ]
    avg_prof = {k: statistics.mean(r["profiling"].get(k, 0.0) for r in s_rows) for k in prof_keys}
    print(f"\n{s}:")
    for k, v in avg_prof.items():
        print(f"  {k:<22}: {v:8.2f} ms")

with open("scratch/validation_summary_output.json", "w", encoding="utf-8") as f_out:
    json.dump(metrics, f_out, indent=2)

print("\nValidation completed successfully and saved to scratch/validation_summary_output.json")
