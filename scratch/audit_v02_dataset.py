import json
import statistics
from collections import Counter, defaultdict

def percentile(data, p):
    if not data:
        return 0.0
    sorted_d = sorted(data)
    idx = (len(sorted_d) - 1) * p / 100.0
    lower = int(idx)
    upper = lower + 1
    weight = idx - lower
    if upper >= len(sorted_d):
        return float(sorted_d[lower])
    return float(sorted_d[lower] * (1 - weight) + sorted_d[upper] * weight)

def audit_v02_dataset(filepath):
    print("=" * 80)
    print(f"V0.2 BENCHMARK RUN AUDIT: {filepath}")
    print("=" * 80)

    with open(filepath, "r", encoding="utf-8") as f:
        runs = [json.loads(line) for line in f if line.strip()]

    print(f"Total Trials Loaded: {len(runs)}")

    # 1. Field Completeness Check
    print("\n--- 1. RECORD SCHEMA COMPLETENESS ---")
    required_keys = [
        "workflow", "system_type", "fault_mode", "claimed_completion",
        "ground_truth_persisted", "verdict", "duration_ms",
        "recovery_attempts", "profiling"
    ]
    missing = defaultdict(int)
    for r in runs:
        for k in required_keys:
            if k not in r:
                missing[k] += 1
    if not missing:
        print("  All 150 records contain all required keys.")
    else:
        for k, v in missing.items():
            print(f"  Missing key '{k}': {v} records")

    workflows = Counter(r.get("workflow") for r in runs)
    systems = Counter(r.get("system_type") for r in runs)
    faults = Counter(r.get("fault_mode") for r in runs)
    verdicts = Counter(r.get("verdict") for r in runs)
    print(f"  Workflows: {dict(workflows)}")
    print(f"  Systems: {dict(systems)}")
    print(f"  Faults: {dict(faults)}")
    print(f"  Verdicts: {dict(verdicts)}")

    # 2. System Performance & Outcomes (TCR, FCR, Recoveries)
    by_sys = defaultdict(list)
    for r in runs:
        by_sys[r["system_type"]].append(r)

    print("\n--- 2. EMPIRICAL OUTCOMES BY SYSTEM (N=50 each) ---")
    print(f"{'System':<12} | {'TCR':<8} | {'FCR':<8} | {'TrueComp':<9} | {'FalseComp':<10} | {'NotVerRef':<10} | {'HonestFail':<11} | {'Recoveries':<10}")
    print("-" * 92)
    for sys in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        s_runs = by_sys[sys]
        tc = sum(1 for r in s_runs if r["verdict"] == "TRUE_COMPLETION")
        fc = sum(1 for r in s_runs if r["verdict"] == "FALSE_COMPLETION")
        nv = sum(1 for r in s_runs if r["verdict"] == "NOT_VERIFIED_REFUSAL")
        hf = sum(1 for r in s_runs if r["verdict"] == "HONEST_FAILURE")
        recs = sum(1 for r in s_runs if r.get("recovery_attempts", 0) > 0 and r["verdict"] == "TRUE_COMPLETION")
        tcr = (tc / len(s_runs)) * 100.0
        fcr = (fc / len(s_runs)) * 100.0
        print(f"{sys:<12} | {tcr:<7.1f}% | {fcr:<7.1f}% | {tc:<9} | {fc:<10} | {nv:<10} | {hf:<11} | {recs:<10}")

    # 3. Outlier Investigation
    print("\n--- 3. LATENCY OUTLIER INVESTIGATION ---")
    outliers = [r for r in runs if r["duration_ms"] > 60000]
    print(f"Total Trials with duration > 60s: {len(outliers)}")
    for o in sorted(outliers, key=lambda x: x["duration_ms"], reverse=True):
        p = o.get("profiling") or {}
        print(f"  Trial: {o['task_id']} | System: {o['system_type']} | Mode: {o['fault_mode']} | Dur: {o['duration_ms']/1000:.2f}s ({o['duration_ms']:.0f}ms)")
        print(f"    Startup: {p.get('browser_startup_ms', 0)/1000:.2f}s | Action: {p.get('action_ms', 0)/1000:.2f}s | Nav: {p.get('navigation_ms', 0)/1000:.2f}s | T2: {p.get('t2_verification_ms', 0):.1f}ms | Recovery: {p.get('recovery_ms', 0)/1000:.2f}s")
        print(f"    Summary: {o.get('summary', '')[:120]}")

    # 4. Latency Distribution: Raw vs Trimmed (Excluding Environmental Outliers > 60s)
    print("\n--- 4. LATENCY RECALCULATION (Raw vs Trimmed) ---")
    raw_durations = [r["duration_ms"] / 1000.0 for r in runs]
    trimmed_durations = [r["duration_ms"] / 1000.0 for r in runs if r["duration_ms"] <= 60000]

    print(f"Raw All Trials (N={len(raw_durations)}):")
    print(f"  Mean: {statistics.mean(raw_durations):.2f}s | Median (P50): {percentile(raw_durations, 50):.2f}s | P90: {percentile(raw_durations, 90):.2f}s | P95: {percentile(raw_durations, 95):.2f}s | Max: {max(raw_durations):.2f}s")

    print(f"\nTrimmed (Excluding {len(outliers)} >60s environmental startup stalls, N={len(trimmed_durations)}):")
    print(f"  Mean: {statistics.mean(trimmed_durations):.2f}s | Median (P50): {percentile(trimmed_durations, 50):.2f}s | P90: {percentile(trimmed_durations, 90):.2f}s | P95: {percentile(trimmed_durations, 95):.2f}s | Max: {max(trimmed_durations):.2f}s")

    # System-by-System Latencies (Trimmed)
    print("\nTrimmed Latency Breakdown by System (excluding >60s):")
    print(f"{'System':<12} | {'Count':<6} | {'Mean (s)':<9} | {'Median (s)':<11} | {'P90 (s)':<9} | {'P95 (s)':<9} | {'Max (s)':<9}")
    print("-" * 75)
    for sys in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        s_d = [r["duration_ms"] / 1000.0 for r in by_sys[sys] if r["duration_ms"] <= 60000]
        print(f"{sys:<12} | {len(s_d):<6} | {statistics.mean(s_d):<9.2f} | {percentile(s_d, 50):<11.2f} | {percentile(s_d, 90):<9.2f} | {percentile(s_d, 95):<9.2f} | {max(s_d):<9.2f}")

    # 5. Component Latency Breakdown
    prof_runs = [r["profiling"] for r in runs if r.get("profiling") and r["duration_ms"] <= 60000]
    if prof_runs:
        print("\n--- 5. COMPONENT BREAKDOWN (Trimmed Trials, N=" + str(len(prof_runs)) + ") ---")
        comp_keys = [
            ("browser_startup_ms", "Browser Startup"),
            ("navigation_ms", "Page Navigation"),
            ("action_ms", "Browser Actions (Type/Click)"),
            ("observation_ms", "DOM Observation"),
            ("t2_verification_ms", "T2 Verification Read-Back"),
            ("recovery_ms", "Recovery Engine Overhead"),
            ("cleanup_ms", "Teardown / Cleanup"),
        ]
        total_p_mean = statistics.mean([p.get("total_duration_ms", 0) for p in prof_runs])
        print(f"{'Component':<32} | {'Mean (ms)':<10} | {'Median (ms)':<12} | {'% of Total':<10}")
        print("-" * 70)
        for k, label in comp_keys:
            vals = [p.get(k, 0.0) for p in prof_runs]
            m_val = statistics.mean(vals)
            med_val = percentile(vals, 50)
            pct = (m_val / total_p_mean * 100) if total_p_mean > 0 else 0.0
            print(f"{label:<32} | {m_val:<10.1f} | {med_val:<12.1f} | {pct:<10.1f}%")

    print("=" * 80 + "\n")

if __name__ == "__main__":
    audit_v02_dataset("benchmark/results/single_SYSTEM_B_REGISTRATION_SILENT_FAILURE_20260927_100014.jsonl")
