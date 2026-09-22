"""
Phase 8 Forensic Audit and Latency Profiling Extraction Script
Reads benchmark_live_gemini_seed42.json / .jsonl and extracts exact statistics.
"""

import json
import os
import statistics

def run_analysis():
    json_path = "benchmark/results/benchmark_live_gemini_seed42.json"
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    runs = data.get("runs", [])
    print(f"Total runs loaded: {len(runs)}")

    c_runs = [r for r in runs if r.get("system_type") == "SYSTEM_C"]
    b_runs = [r for r in runs if r.get("system_type") == "SYSTEM_B"]
    a_runs = [r for r in runs if r.get("system_type") == "SYSTEM_A"]

    print(f"System A runs: {len(a_runs)}")
    print(f"System B runs: {len(b_runs)}")
    print(f"System C runs: {len(c_runs)}")

    # 1. Forensic Audit of the 5 Failed System C Trials
    failed_c = [r for r in c_runs if r.get("verdict") != "TRUE_COMPLETION"]
    print(f"\n--- FAILED SYSTEM C TRIALS ({len(failed_c)}) ---")
    for i, r in enumerate(failed_c, 1):
        # find trial number in runs
        trial_idx = runs.index(r) + 1
        print(f"\n[Failure {i}]")
        print(f"  Trial Number: {trial_idx}")
        print(f"  Task ID     : {r.get('task_id')}")
        print(f"  Workflow    : {r.get('workflow')}")
        print(f"  Fault Mode  : {r.get('fault_mode')}")
        print(f"  Transient   : {r.get('is_transient')}")
        print(f"  Variant     : {r.get('layout_variant')}")
        print(f"  Verdict     : {r.get('verdict')}")
        print(f"  Claimed     : {r.get('claimed_completion')}")
        print(f"  Oracle      : {r.get('ground_truth_persisted')}")
        print(f"  Attempts    : {r.get('recovery_attempts')}")
        print(f"  Steps       : {r.get('steps_executed')}")
        print(f"  Duration    : {r.get('duration_ms'):.2f} ms ({r.get('duration_ms')/1000.0:.2f} s)")
        print(f"  Summary     : {r.get('summary')}")

    # 2. Dissection of the 45 Successful System C Recoveries
    successful_c = [r for r in c_runs if r.get("verdict") == "TRUE_COMPLETION"]
    print(f"\n--- SUCCESSFUL SYSTEM C TRIALS ({len(successful_c)}) ---")
    
    nominal_c = [r for r in successful_c if r.get("recovery_attempts") == 0]
    recovered_c = [r for r in successful_c if r.get("recovery_attempts") > 0]
    
    print(f"Nominal (No recovery needed) : {len(nominal_c)}")
    print(f"Recovered via Recovery Loop  : {len(recovered_c)}")
    
    # Breakdown of recovered trials by fault mode
    recovered_by_mode = {}
    for r in recovered_c:
        fm = r.get("fault_mode")
        recovered_by_mode[fm] = recovered_by_mode.get(fm, 0) + 1
    print(f"Recovered breakdown by mode: {recovered_by_mode}")

    # Breakdown of attempts needed in recovered trials
    attempts_dist = {}
    for r in recovered_c:
        att = r.get("recovery_attempts")
        attempts_dist[att] = attempts_dist.get(att, 0) + 1
    print(f"Distribution of recovery attempts needed: {attempts_dist}")

    # Semantic selector fallback count
    layout_shift_recovered = [r for r in recovered_c if r.get("fault_mode") == "LAYOUT_SHIFT"]
    print(f"Recovered via Semantic Fallback Selector: {len(layout_shift_recovered)}")

    # Transient re-submission count
    transient_recovered = [r for r in recovered_c if r.get("fault_mode") in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT"]]
    print(f"Recovered via Transient Re-submission: {len(transient_recovered)}")

    # 3. Granular Latency Profiling
    print(f"\n--- LATENCY PROFILING (SYSTEM C vs SYSTEM B) ---")
    
    def get_latencies(run_list):
        if not run_list:
            return {"mean": 0, "median": 0, "p95": 0, "min": 0, "max": 0, "raw": []}
        durations = sorted([r.get("duration_ms", 0.0) / 1000.0 for r in run_list])
        p95_idx = int(0.95 * len(durations))
        p95_idx = min(p95_idx, len(durations) - 1)
        return {
            "mean": statistics.mean(durations),
            "median": statistics.median(durations),
            "p95": durations[p95_idx],
            "min": min(durations),
            "max": max(durations),
            "raw": durations
        }

    c_lat = get_latencies(c_runs)
    b_lat = get_latencies(b_runs)
    a_lat = get_latencies(a_runs)

    print(f"System A Latency: Mean={c_lat['mean']:.2f}s, Median={a_lat['median']:.2f}s, p95={a_lat['p95']:.2f}s")
    print(f"System B Latency: Mean={b_lat['mean']:.2f}s, Median={b_lat['median']:.2f}s, p95={b_lat['p95']:.2f}s")
    print(f"System C Latency: Mean={c_lat['mean']:.2f}s, Median={c_lat['median']:.2f}s, p95={c_lat['p95']:.2f}s")

    # Inspect profiling dictionaries where present
    c_prof = [r.get("profiling") for r in c_runs if r.get("profiling")]
    b_prof = [r.get("profiling") for r in b_runs if r.get("profiling")]
    print(f"System B profiling records: {len(b_prof)}/{len(b_runs)}")
    print(f"System C profiling records: {len(c_prof)}/{len(c_runs)}")

    # Latency comparison: nominal C vs recovered C vs failed C
    nom_c_lat = get_latencies(nominal_c)
    rec_c_lat = get_latencies(recovered_c)
    fail_c_lat = get_latencies(failed_c)

    print(f"System C Nominal Trials (18) Latency  : Mean={nom_c_lat['mean']:.2f}s, Median={nom_c_lat['median']:.2f}s, p95={nom_c_lat['p95']:.2f}s")
    print(f"System C Recovered Trials (27) Latency: Mean={rec_c_lat['mean']:.2f}s, Median={rec_c_lat['median']:.2f}s, p95={rec_c_lat['p95']:.2f}s")
    print(f"System C Failed Trials (5) Latency    : Mean={fail_c_lat['mean']:.2f}s, Median={fail_c_lat['median']:.2f}s, p95={fail_c_lat['p95']:.2f}s")

if __name__ == "__main__":
    run_analysis()
