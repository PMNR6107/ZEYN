"""
Comparative Analysis: Mock Agent (Seed 42) vs. Live Gemini 2.5 Flash (Seed 42)
Extracts Seed 42 slice from benchmark_results_450_FINAL_BACKUP.json and compares against
benchmark_live_gemini_seed42.json across Systems A, B, and C.
"""

import sys
import os
import json
sys.path.insert(0, os.path.abspath("."))

def load_data():
    mock_file = "benchmark/results/benchmark_results_450_FINAL_BACKUP.json"
    live_file = "benchmark/results/benchmark_live_gemini_seed42.json"

    with open(mock_file, "r", encoding="utf-8") as f:
        mock_full = json.load(f)

    # Filter mock runs to Seed 42 only
    mock_runs_seed42 = [r for r in mock_full.get("runs", []) if r.get("seed") == 42]

    live_data = {}
    if os.path.exists(live_file):
        with open(live_file, "r", encoding="utf-8") as f:
            live_data = json.load(f)
    live_runs = live_data.get("runs", [])

    return mock_runs_seed42, live_runs

def compute_summary(runs):
    from benchmark.runner import BenchmarkRunner, BenchmarkRunResult
    pydantic_runs = [BenchmarkRunResult(**r) for r in runs]
    return BenchmarkRunner.aggregate_metrics(pydantic_runs)

def print_comparison():
    mock_runs, live_runs = load_data()
    print(f"Loaded {len(mock_runs)} Seed 42 Mock runs and {len(live_runs)} Live Gemini runs.")

    mock_metrics = compute_summary(mock_runs)
    live_metrics = compute_summary(live_runs)

    print("\n" + "="*85)
    print("EMPIRICAL COMPARISON: MOCK AGENT (SEED 42) vs. LIVE GEMINI 2.5 FLASH (SEED 42)")
    print("="*85)

    headers = ["Metric", "System A (Mock)", "System A (Live)", "System B (Mock)", "System B (Live)", "System C (Mock)", "System C (Live)"]
    print(f"{'Metric':<25} | {'Sys A Mock':<11} {'Sys A Live':<11} | {'Sys B Mock':<11} {'Sys B Live':<11} | {'Sys C Mock':<11} {'Sys C Live':<11}")
    print("-" * 105)

    def get_sys_val(metrics, sys, field, default=0.0):
        return metrics.get("system_summaries", {}).get(sys, {}).get(field, default)

    rows = [
        ("Trials Executed",
         lambda m, s: str(get_sys_val(m, s, "total", 0))),
        ("True Completions",
         lambda m, s: str(get_sys_val(m, s, "true_completions", 0))),
        ("False Completions",
         lambda m, s: str(get_sys_val(m, s, "false_completions", 0))),
        ("Refusals (Honest)",
         lambda m, s: str(get_sys_val(m, s, "refusals", 0))),
        ("True Completion Rate",
         lambda m, s: f"{get_sys_val(m, s, 'tcr_pct', 0.0):.1f}%"),
        ("False Completion Rate",
         lambda m, s: f"{get_sys_val(m, s, 'fcr_pct', 0.0):.1f}%"),
        ("Avg Latency (s)",
         lambda m, s: f"{get_sys_val(m, s, 'avg_duration_ms', 0.0)/1000.0:.2f}s"),
        ("Recovery Success Rate",
         lambda m, s: f"{get_sys_val(m, s, 'recovery_success_rate_pct', 0.0):.1f}%"),
    ]

    for label, fn in rows:
        val_a_m = fn(mock_metrics, "SYSTEM_A")
        val_a_l = fn(live_metrics, "SYSTEM_A")
        val_b_m = fn(mock_metrics, "SYSTEM_B")
        val_b_l = fn(live_metrics, "SYSTEM_B")
        val_c_m = fn(mock_metrics, "SYSTEM_C")
        val_c_l = fn(live_metrics, "SYSTEM_C")

        print(f"{label:<25} | {val_a_m:<11} {val_a_l:<11} | {val_b_m:<11} {val_b_l:<11} | {val_c_m:<11} {val_c_l:<11}")

    print("-" * 105)
    tcr_lift_mock = mock_metrics.get("recovery_yield_lift_pct", 0.0)
    tcr_lift_live = live_metrics.get("recovery_yield_lift_pct", 0.0)
    print(f"{'Recovery Lift (Delta-TCR)':<25} | {'N/A':<11} {'N/A':<11} | {'Reference':<11} {'Reference':<11} | {f'+{tcr_lift_mock:.1f}%':<11} {f'+{tcr_lift_live:.1f}%':<11}")
    print("=" * 105)

if __name__ == "__main__":
    print_comparison()
