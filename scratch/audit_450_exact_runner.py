import sys, os
sys.path.insert(0, os.path.abspath("."))
import json
from benchmark.runner import BenchmarkRunner, BenchmarkRunResult

for fname in ['benchmark/results/benchmark_resilience_v2_20260921_055823.jsonl', 'benchmark/results/benchmark_resilience_v2_20260926_175954.jsonl']:
    print(f"\n============================================================")
    print(f"FILE: {fname}")
    print(f"============================================================")
    with open(fname, 'r', encoding='utf-8') as f:
        runs = [BenchmarkRunResult(**json.loads(line)) for line in f if line.strip()]
    metrics = BenchmarkRunner.aggregate_metrics(runs)
    sys_sum = metrics['system_summaries']
    for sys in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
        s = sys_sum[sys]
        print(f"\n{sys}:")
        print(f"  Total Trials           : {s['total']}")
        print(f"  True Completions       : {s['true_completions']} ({s['tcr_pct']:.2f}%)")
        print(f"  False Completions      : {s['false_completions']} ({s['fcr_pct']:.2f}%)")
        print(f"  Honest Refusals        : {s['refusals']} ({(s['refusals']/s['total']*100):.2f}%)")
        print(f"  Recovery Opportunities : {s['recovery_attempted_trials']}")
        print(f"  Autonomous Recoveries  : {s['recovery_successful_trials']}")
        print(f"  Recovery Success Rate  : {s['recovery_success_rate_pct']:.2f}%")
        print(f"  Total Recovery Retries : {s['total_recovery_attempts']}")
        print(f"  Avg Steps Executed     : {s['avg_steps']:.2f}")
        print(f"  Avg Duration (ms)      : {s['avg_duration_ms']:.1f}")

    print("\nOVERALL COMPARISONS:")
    print(f"  Verification Lift (B - A TCR) : {metrics['verification_effect']['tcr_delta_pct']:+.2f}%")
    print(f"  FCR Reduction (A - B FCR)     : {metrics['verification_effect']['fcr_reduction_pct']:+.2f}%")
    print(f"  Recovery Lift (C - B TCR)     : {metrics['recovery_effect']['recovery_yield_lift_pct']:+.2f}%")
    print(f"  Overall System A -> C TCR Lift: {metrics['system_comparison_a_vs_c']['tcr_lift_pct']:+.2f}%")
