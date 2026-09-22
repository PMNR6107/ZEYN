import glob
import json
import os
import sys

def load_latest_v2_results():
    pattern = "benchmark/results/benchmark_resilience_v2_*.json"
    files = glob.glob(pattern)
    if not files:
        # Fallback to benchmark_resilience_results.json if present
        if os.path.exists("benchmark/results/benchmark_resilience_results.json"):
            return "benchmark/results/benchmark_resilience_results.json"
        return None
    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]

def compare_results():
    p5_path = "benchmark/results/benchmark_results_450_FINAL_BACKUP.json"
    v2_path = load_latest_v2_results()

    if not os.path.exists(p5_path):
        print(f"Error: Phase 5 backup file not found at {p5_path}")
        return

    if not v2_path or not os.path.exists(v2_path):
        print("Error: Catalog v2 results file not found.")
        return

    with open(p5_path, "r", encoding="utf-8") as f:
        p5_data = json.load(f)

    with open(v2_path, "r", encoding="utf-8") as f:
        v2_data = json.load(f)

    p5_sum = p5_data.get("summary", {})
    v2_sum = v2_data.get("summary", {})

    print("\n" + "="*86)
    print("ZEYN_AI: BENCHMARK CONSOLIDATED COMPARATIVE ANALYSIS")
    print("Phase 5 (Single Workflow, Unshuffled) vs. Catalog v2 (Multi-Workflow, Seed-Shuffled)")
    print("="*86)
    print(f"Baseline (Phase 5): {p5_path} (Executed: {p5_data['metadata']['total_executed']}/450)")
    print(f"Current  (Cat v2) : {v2_path} (Executed: {v2_data['metadata']['total_executed']}/450)")
    print("-"*86)

    headers = f"{'Metric / System':<28} | {'Phase 5 (Baseline)':<25} | {'Catalog v2 (Hardened)':<25}"
    print(headers)
    print("-" * len(headers))

    # Overall Metrics
    print(f"{'Workflows Evaluated':<28} | {'1 (Registration)':<25} | {'2 (Reg + Cancel)':<25}")
    print(f"{'Task Matrix Ordering':<28} | {'Fixed Sequential':<25} | {'Seed-Shuffled (PRNG)':<25}")
    print(f"{'LAYOUT_SHIFT Uncertainty':<28} | {'100% Recoverable':<25} | {'67% Recov / 33% Obfusc':<25}")
    print(f"{'Overall TCR':<28} | {p5_sum.get('true_completion_rate_pct', 0.0):.1f}%{'':<20} | {v2_sum.get('true_completion_rate_pct', 0.0):.1f}%")
    print(f"{'Overall FCR':<28} | {p5_sum.get('false_completion_rate_pct', 0.0):.1f}%{'':<20} | {v2_sum.get('false_completion_rate_pct', 0.0):.1f}%")
    print(f"{'Recovery Yield Lift (Delta TCR)':<28} | {p5_sum.get('recovery_yield_lift_pct', 0.0):+.1f}%{'':<20} | {v2_sum.get('recovery_yield_lift_pct', 0.0):+.1f}%")
    print(f"{'Recovery Success Rate':<28} | {p5_sum.get('recovery_success_rate_pct', 0.0):.1f}%{'':<20} | {v2_sum.get('recovery_success_rate_pct', 0.0):.1f}%")
    print(f"{'Average Trial Latency':<28} | {p5_sum.get('avg_duration_ms', 0.0)/1000.0:.2f}s{'':<20} | {v2_sum.get('avg_duration_ms', 0.0)/1000.0:.2f}s")
    print("-" * len(headers))

    # System Breakdown
    for sys in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        p5_s = p5_sum.get("system_summaries", {}).get(sys, {})
        v2_s = v2_sum.get("system_summaries", {}).get(sys, {})
        print(f"\n--- {sys} ---")
        print(f"  {'TCR (True Completion Rate)':<26} | {p5_s.get('tcr_pct', 0.0):.1f}% ({p5_s.get('true_completions',0)}/{p5_s.get('total',0)}){'':<10} | {v2_s.get('tcr_pct', 0.0):.1f}% ({v2_s.get('true_completions',0)}/{v2_s.get('total',0)})")
        print(f"  {'FCR (False Completion Rate)':<26} | {p5_s.get('fcr_pct', 0.0):.1f}% ({p5_s.get('false_completions',0)}/{p5_s.get('total',0)}){'':<10} | {v2_s.get('fcr_pct', 0.0):.1f}% ({v2_s.get('false_completions',0)}/{v2_s.get('total',0)})")
        print(f"  {'Refusals':<26} | {p5_s.get('refusals',0)}/{p5_s.get('total',0)}{'':<18} | {v2_s.get('refusals',0)}/{v2_s.get('total',0)}")
        if sys == "SYSTEM_C":
            print(f"  {'Recovery Success Rate':<26} | {p5_s.get('recovery_success_rate_pct', 0.0):.1f}% ({p5_s.get('recovery_successful_trials',0)}/{p5_s.get('recovery_attempted_trials',0)}){'':<10} | {v2_s.get('recovery_success_rate_pct', 0.0):.1f}% ({v2_s.get('recovery_successful_trials',0)}/{v2_s.get('recovery_attempted_trials',0)})")
        print(f"  {'Mean Trial Latency':<26} | {p5_s.get('avg_duration_ms', 0.0)/1000.0:.2f}s{'':<18} | {v2_s.get('avg_duration_ms', 0.0)/1000.0:.2f}s")

    # Workflow Breakdown for Catalog v2
    if "runs" in v2_data:
        wf_stats = {}
        for r in v2_data["runs"]:
            wf = r.get("workflow", "UNKNOWN")
            sys = r.get("system_type", "UNKNOWN")
            key = (wf, sys)
            if key not in wf_stats:
                wf_stats[key] = {"total": 0, "tc": 0, "fc": 0, "ref": 0, "dur_sum": 0.0}
            wf_stats[key]["total"] += 1
            if r["verdict"] == "TRUE_COMPLETION":
                wf_stats[key]["tc"] += 1
            elif r["verdict"] == "FALSE_COMPLETION":
                wf_stats[key]["fc"] += 1
            elif r["verdict"] in ["NOT_VERIFIED_REFUSAL", "HONEST_FAILURE"]:
                wf_stats[key]["ref"] += 1
            wf_stats[key]["dur_sum"] += r.get("duration_ms", 0.0)

        print("\n" + "="*86)
        print("CATALOG V2 WORKFLOW BREAKDOWN: REGISTRATION vs. CANCELLATION")
        print("="*86)
        wf_hdr = f"{'Workflow':<16} | {'System':<10} | {'Trials':<8} | {'TCR':<10} | {'FCR':<10} | {'Refusals':<10} | {'Avg Latency':<12}"
        print(wf_hdr)
        print("-" * len(wf_hdr))
        for (wf, sys_name) in sorted(wf_stats.keys()):
            s = wf_stats[(wf, sys_name)]
            tcr = (s["tc"] / s["total"] * 100) if s["total"] else 0.0
            fcr = (s["fc"] / s["total"] * 100) if s["total"] else 0.0
            avg_lat = (s["dur_sum"] / s["total"] / 1000.0) if s["total"] else 0.0
            print(f"{wf:<16} | {sys_name:<10} | {s['total']:<8} | {tcr:>5.1f}%    | {fcr:>5.1f}%    | {s['ref']:<10} | {avg_lat:.2f}s")
        print("="*86 + "\n")

if __name__ == "__main__":
    compare_results()
