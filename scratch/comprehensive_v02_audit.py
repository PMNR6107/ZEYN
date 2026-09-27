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

def main():
    src_file = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl"
    with open(src_file, "r", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    print(f"Loaded {len(rows)} records from {src_file}")

    # 1. Schema check
    req_keys = [
        "workflow", "system_type", "fault_mode", "claimed_completion",
        "ground_truth_persisted", "verdict", "duration_ms",
        "recovery_attempts", "profiling"
    ]
    missing = defaultdict(int)
    for r in rows:
        for k in req_keys:
            if k not in r:
                missing[k] += 1
    print("Schema Check Missing Keys:", dict(missing))

    wf_counts = Counter(r.get("workflow") for r in rows)
    sys_counts = Counter(r.get("system_type") for r in rows)
    mode_counts = Counter(r.get("fault_mode") for r in rows)
    verdict_counts = Counter(r.get("verdict") for r in rows)
    print("Workflows:", dict(wf_counts))
    print("Systems:", dict(sys_counts))
    print("Modes:", dict(mode_counts))
    print("Verdicts:", dict(verdict_counts))

    for idx, r in enumerate(rows):
        if r.get("workflow") != "EMPLOYEE_PROFILE_UPDATE":
            print(f"  Row {idx+1}: task_id={r.get('task_id')}, workflow={r.get('workflow')}, sys={r.get('system_type')}, mode={r.get('fault_mode')}, verdict={r.get('verdict')}")
            print(f"    Summary: {r.get('summary')}")

    # 2. System summary & ground truth verification
    by_sys = defaultdict(list)
    for r in rows:
        by_sys[r["system_type"]].append(r)

    print("\n--- DETAILED OUTCOMES BY SYSTEM ---")
    for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        runs = by_sys[s]
        tc = sum(1 for r in runs if r["verdict"] == "TRUE_COMPLETION")
        fc = sum(1 for r in runs if r["verdict"] == "FALSE_COMPLETION")
        nv = sum(1 for r in runs if r["verdict"] == "NOT_VERIFIED_REFUSAL")
        hf = sum(1 for r in runs if r["verdict"] == "HONEST_FAILURE")
        recs = sum(1 for r in runs if r.get("recovery_attempts", 0) > 0 and r["verdict"] == "TRUE_COMPLETION")
        print(f"{s}: N={len(runs)} | TrueCompletion={tc} | FalseCompletion={fc} | NotVerifiedRefusal={nv} | HonestFailure={hf} | Recoveries={recs}")
        # Verify definitions:
        # TC must have claimed=True, ground_truth=True
        tc_valid = all(r["claimed_completion"] is True and r["ground_truth_persisted"] is True for r in runs if r["verdict"] == "TRUE_COMPLETION")
        # FC must have claimed=True, ground_truth=False
        fc_valid = all(r["claimed_completion"] is True and r["ground_truth_persisted"] is False for r in runs if r["verdict"] == "FALSE_COMPLETION")
        # NV must have claimed=False, ground_truth=False
        nv_valid = all(r["claimed_completion"] is False and r["ground_truth_persisted"] is False for r in runs if r["verdict"] == "NOT_VERIFIED_REFUSAL")
        # HF must have claimed=False, ground_truth=False
        hf_valid = all(r["claimed_completion"] is False and r["ground_truth_persisted"] is False for r in runs if r["verdict"] == "HONEST_FAILURE")
        print(f"   Definition Invariant Validated: TC={tc_valid}, FC={fc_valid}, NV={nv_valid}, HF={hf_valid}")

    # 3. Latency Recalculation
    print("\n--- LATENCY RECALCULATION ---")
    all_durs = [r["duration_ms"] / 1000.0 for r in rows]
    # Trimmed mean: 5% trimmed mean (drop lowest 2.5% and highest 2.5%) or excluding >25s watchdog
    sorted_durs = sorted(all_durs)
    trim_k = int(0.05 * len(sorted_durs))
    trimmed_5pct = sorted_durs[trim_k : len(sorted_durs) - trim_k]
    # Also exclude >25s watchdog/outlier trials:
    durs_under_25 = [d for d in all_durs if d < 25.0]

    print(f"All Trials (N={len(all_durs)}):")
    print(f"  Mean Duration    : {statistics.mean(all_durs):.2f} s")
    print(f"  5% Trimmed Mean  : {statistics.mean(trimmed_5pct):.2f} s")
    print(f"  Median (P50)     : {percentile(all_durs, 50):.2f} s")
    print(f"  P75 Duration     : {percentile(all_durs, 75):.2f} s")
    print(f"  P90 Duration     : {percentile(all_durs, 90):.2f} s")
    print(f"  P95 Duration     : {percentile(all_durs, 95):.2f} s")
    print(f"  Min / Max        : {min(all_durs):.2f} s / {max(all_durs):.2f} s")

    print("\nPer-System Latency Breakdown:")
    for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        s_durs = [r["duration_ms"] / 1000.0 for r in by_sys[s]]
        s_trim = sorted(s_durs)[int(0.05*len(s_durs)) : len(s_durs)-int(0.05*len(s_durs))]
        print(f"  {s}: Mean={statistics.mean(s_durs):.2f}s | 5%Trimmed={statistics.mean(s_trim):.2f}s | Median={percentile(s_durs, 50):.2f}s | P95={percentile(s_durs, 95):.2f}s | Max={max(s_durs):.2f}s")

    # 4. Component Profiling Breakdown
    prof_runs = [r["profiling"] for r in rows if r.get("profiling")]
    print(f"\n--- COMPONENT LATENCIES (N={len(prof_runs)} Profiled Trials) ---")
    keys = [
        ("browser_startup_ms", "Browser Startup"),
        ("navigation_ms", "Page Navigation"),
        ("action_ms", "Browser Action (Type/Click)"),
        ("observation_ms", "DOM Observation"),
        ("t2_verification_ms", "T2 Verification Read-Back"),
        ("recovery_ms", "Recovery Engine Overhead"),
        ("cleanup_ms", "Teardown / Cleanup")
    ]
    tot_mean = statistics.mean([p.get("total_duration_ms", 0.0) for p in prof_runs])
    for k, label in keys:
        vals = [p.get(k, 0.0) for p in prof_runs]
        m_s = statistics.mean(vals) / 1000.0
        med_s = percentile(vals, 50) / 1000.0
        p95_s = percentile(vals, 95) / 1000.0
        pct = (statistics.mean(vals) / tot_mean * 100) if tot_mean > 0 else 0.0
        print(f"  {label:<30} : Mean = {m_s:>6.3f}s ({pct:>5.1f}%) | Median = {med_s:>6.3f}s | P95 = {p95_s:>6.3f}s")

if __name__ == "__main__":
    main()
