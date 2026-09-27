import json
import statistics
from collections import defaultdict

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

def analyze_dataset_latencies(filepath):
    print("=" * 80)
    print(f"LATENCY & PERFORMANCE PROFILING: {filepath}")
    print("=" * 80)

    with open(filepath, "r", encoding="utf-8") as f:
        runs = [json.loads(line) for line in f if line.strip()]

    print(f"Total Trials Analyzed: {len(runs)}")

    # 1. Overall Duration Metrics
    durations = [r["duration_ms"] for r in runs]
    print(f"\n--- 1. OVERALL TRIAL DURATION DISTRIBUTION (All Systems, N={len(runs)}) ---")
    print(f"  Mean Duration   : {statistics.mean(durations):.1f} ms ({statistics.mean(durations)/1000:.2f}s)")
    print(f"  Std Deviation   : {statistics.stdev(durations):.1f} ms")
    print(f"  Median (P50)    : {percentile(durations, 50):.1f} ms ({percentile(durations, 50)/1000:.2f}s)")
    print(f"  P75 Duration    : {percentile(durations, 75):.1f} ms ({percentile(durations, 75)/1000:.2f}s)")
    print(f"  P90 Duration    : {percentile(durations, 90):.1f} ms ({percentile(durations, 90)/1000:.2f}s)")
    print(f"  P95 Duration    : {percentile(durations, 95):.1f} ms ({percentile(durations, 95)/1000:.2f}s)")
    print(f"  P99 Duration    : {percentile(durations, 99):.1f} ms ({percentile(durations, 99)/1000:.2f}s)")
    print(f"  Min Duration    : {min(durations):.1f} ms")
    print(f"  Max Duration    : {max(durations):.1f} ms ({max(durations)/1000:.2f}s)")

    # 2. System-by-System Latency Breakdown
    by_sys = defaultdict(list)
    for r in runs:
        by_sys[r["system_type"]].append(r)

    print("\n--- 2. LATENCY BREAKDOWN BY SYSTEM (N=150 each) ---")
    print(f"{'System':<12} | {'Mean (s)':<9} | {'Median (s)':<11} | {'P90 (s)':<9} | {'P95 (s)':<9} | {'Max (s)':<9} | {'Avg Steps':<9}")
    print("-" * 78)
    for sys in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        s_runs = by_sys[sys]
        d_s = [r["duration_ms"] / 1000.0 for r in s_runs]
        steps = [r["steps_executed"] for r in s_runs]
        print(f"{sys:<12} | {statistics.mean(d_s):<9.2f} | {percentile(d_s, 50):<11.2f} | {percentile(d_s, 90):<9.2f} | {percentile(d_s, 95):<9.2f} | {max(d_s):<9.2f} | {statistics.mean(steps):<9.2f}")

    # 3. Component Profiling Breakdown (where available)
    prof_runs = [r["profiling"] for r in runs if r.get("profiling")]
    if prof_runs:
        print("\n--- 3. COMPONENT LATENCY BREAKDOWN (Average across profiled runs) ---")
        comp_keys = [
            ("browser_startup_ms", "Browser Startup"),
            ("planning_model_ms", "Model Planning"),
            ("navigation_ms", "Page Navigation"),
            ("action_ms", "Browser Actions (Type/Click)"),
            ("observation_ms", "DOM Observation"),
            ("t2_verification_ms", "T2 Verification Read-Back"),
            ("recovery_ms", "Recovery Engine Overhead"),
            ("cleanup_ms", "Teardown / Cleanup"),
        ]
        total_p_mean = statistics.mean([p.get("total_duration_ms", 0) for p in prof_runs])
        print(f"{'Component':<32} | {'Mean (ms)':<10} | {'% of Total':<10}")
        print("-" * 58)
        for k, label in comp_keys:
            vals = [p.get(k, 0.0) for p in prof_runs]
            m_val = statistics.mean(vals)
            pct = (m_val / total_p_mean * 100) if total_p_mean > 0 else 0.0
            print(f"{label:<32} | {m_val:<10.1f} | {pct:<10.1f}%")

    # 4. Latency by Fault Mode
    by_fault = defaultdict(list)
    for r in runs:
        by_fault[r["fault_mode"]].append(r)

    print("\n--- 4. LATENCY BREAKDOWN BY FAULT MODE ---")
    print(f"{'Fault Mode':<18} | {'Count':<6} | {'Mean (s)':<9} | {'Median (s)':<11} | {'P95 (s)':<9} | {'Max (s)':<9}")
    print("-" * 72)
    for fm in sorted(by_fault.keys()):
        f_runs = by_fault[fm]
        d_s = [r["duration_ms"] / 1000.0 for r in f_runs]
        print(f"{fm:<18} | {len(f_runs):<6} | {statistics.mean(d_s):<9.2f} | {percentile(d_s, 50):<11.2f} | {percentile(d_s, 95):<9.2f} | {max(d_s):<9.2f}")

    # 5. Bottleneck Analysis Summary
    print("\n--- 5. BOTTLENECK IDENTIFICATION ---")
    t2_times = [r["profiling"].get("t2_verification_ms", 0) for r in runs if r.get("profiling")]
    startup_times = [r["profiling"].get("browser_startup_ms", 0) for r in runs if r.get("profiling")]
    
    if t2_times and startup_times:
        avg_t2 = statistics.mean(t2_times)
        avg_startup = statistics.mean(startup_times)
        print(f"  • Verification Overhead: Avg {avg_t2:.1f} ms per verification call.")
        print(f"  • Browser Startup Overhead: Avg {avg_startup:.1f} ms per trial (Major bottleneck).")
        print(f"  • Recovery Multiplier: System C executes ~{statistics.mean([r['duration_ms'] for r in by_sys['SYSTEM_C']]) / statistics.mean([r['duration_ms'] for r in by_sys['SYSTEM_B']]):.2f}x duration of System B due to multi-step self-healing attempts.")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    analyze_dataset_latencies("benchmark/results/benchmark_resilience_v2_20260921_055823.jsonl")
    analyze_dataset_latencies("benchmark/results/benchmark_live_gemini_seed42.jsonl")
