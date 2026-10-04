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

def main():
    src_file = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl"
    with open(src_file, "r", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    print(f"Total rows: {len(rows)}")

    # 1. Identify Infrastructure Failures
    infra_failures = [r for r in rows if "TimeoutError: BrowserType.launch" in (r.get("summary") or "")]
    clean_runs = [r for r in rows if "TimeoutError: BrowserType.launch" not in (r.get("summary") or "")]

    print(f"\n1. INFRASTRUCTURE FAILURE RATE:")
    print(f"  Total Infra Failures: {len(infra_failures)} / {len(rows)} ({len(infra_failures)/len(rows)*100:.1f}%)")
    for r in infra_failures:
        print(f"    Task: {r['task_id']} | Sys: {r['system_type']} | Mode: {r['fault_mode']} | Recorded Dur: {r['duration_ms']/1000:.2f}s | Summary: {r['summary'][:75]}")

    # 2. Latency Metrics: All vs Clean (Excluding 3 Infra Failures)
    durs_all = [r["duration_ms"] / 1000.0 for r in rows]
    durs_clean = [r["duration_ms"] / 1000.0 for r in clean_runs]

    print(f"\n2. LATENCY COMPARISON (All vs Clean N={len(durs_clean)}):")
    print(f"  All Trials (N=150)  : Mean={statistics.mean(durs_all):.2f}s | Median={percentile(durs_all,50):.2f}s | P95={percentile(durs_all,95):.2f}s | Max={max(durs_all):.2f}s")
    print(f"  Clean Trials (N=147): Mean={statistics.mean(durs_clean):.2f}s | Median={percentile(durs_clean,50):.2f}s | P95={percentile(durs_clean,95):.2f}s | Max={max(durs_clean):.2f}s")

    # 3. Clean Latency by System
    by_sys_clean = defaultdict(list)
    for r in clean_runs:
        by_sys_clean[r["system_type"]].append(r["duration_ms"] / 1000.0)

    print(f"\n3. CLEAN LATENCY BY SYSTEM (Excluding Infra Failures):")
    for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        d = by_sys_clean[s]
        print(f"  {s} (N={len(d)}): Mean={statistics.mean(d):.2f}s | Median={percentile(d,50):.2f}s | P95={percentile(d,95):.2f}s | Max={max(d):.2f}s")

    # 4. Asymmetric Recovery Cost (System C) by Fault Mode and Attempt Count
    c_clean = [r for r in clean_runs if r["system_type"] == "SYSTEM_C"]
    print(f"\n4. ASYMMETRIC RECOVERY COST (SYSTEM C, N={len(c_clean)}):")

    # Compare Layout Shift (1 attempt success vs 3 attempts failed)
    ls_runs = [r for r in c_clean if r["fault_mode"] == "LAYOUT_SHIFT"]
    print(f"  LAYOUT_SHIFT Trials (N={len(ls_runs)}):")
    for r in ls_runs:
        print(f"    Task: {r['task_id']} | Attempts: {r['recovery_attempts']} | Steps: {r['steps_executed']} | Dur: {r['duration_ms']/1000:.2f}s | Verdict: {r['verdict']}")

    # Compare Validation Error (3 attempts failed)
    ve_runs = [r for r in c_clean if r["fault_mode"] == "VALIDATION_ERROR"]
    print(f"\n  VALIDATION_ERROR Trials (N={len(ve_runs)}):")
    ve_durs = [r['duration_ms']/1000.0 for r in ve_runs]
    print(f"    Validation Error Durations: Mean={statistics.mean(ve_durs):.2f}s | Median={percentile(ve_durs,50):.2f}s | Min/Max={min(ve_durs):.2f}s/{max(ve_durs):.2f}s")
    for r in ve_runs[:4]:
        print(f"    Task: {r['task_id']} | Attempts: {r['recovery_attempts']} | Steps: {r['steps_executed']} | Dur: {r['duration_ms']/1000:.2f}s | Verdict: {r['verdict']}")

    # 5. Inherent Fault Delay vs System Overhead (TIMEOUT vs NORMAL vs Others)
    print(f"\n5. FAULT-MODE DELAY ANALYSIS (Clean Trials N={len(clean_runs)}):")
    by_fault = defaultdict(lambda: defaultdict(list))
    for r in clean_runs:
        by_fault[r["fault_mode"]][r["system_type"]].append(r["duration_ms"] / 1000.0)

    print(f"{'Fault Mode':<18} | {'Inherent Delay':<15} | {'Sys A Med':<10} | {'Sys B Med':<10} | {'Sys C Med':<10} | {'All Med':<10}")
    print("-" * 80)
    for fm in ["NORMAL", "SILENT_FAILURE", "HTTP_500", "VALIDATION_ERROR", "LAYOUT_SHIFT", "TIMEOUT"]:
        sys_dict = by_fault[fm]
        a_med = percentile(sys_dict["SYSTEM_A"], 50) if sys_dict["SYSTEM_A"] else 0
        b_med = percentile(sys_dict["SYSTEM_B"], 50) if sys_dict["SYSTEM_B"] else 0
        c_med = percentile(sys_dict["SYSTEM_C"], 50) if sys_dict["SYSTEM_C"] else 0
        all_d = [d for slist in sys_dict.values() for d in slist]
        all_med = percentile(all_d, 50)
        inh = "12.0s sleep" if fm == "TIMEOUT" else "0.0s"
        print(f"{fm:<18} | {inh:<15} | {a_med:>8.2f}s | {b_med:>8.2f}s | {c_med:>8.2f}s | {all_med:>8.2f}s")

if __name__ == "__main__":
    main()
