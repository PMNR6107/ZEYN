"""
Master Orchestration Script for Milestone 8 Clean GLM-5.3 Benchmark (450 Trials).
Catalog: v2 (50 tasks x 3 systems x 3 seeds = 450 trials)
Seeds: 42, 100, 2026
Model: z-ai/glm-5.3 (NVIDIA NIM)
Incremental Checkpoint Files:
  - benchmark/results/glm53_m8_seed42.json / .jsonl
  - benchmark/results/glm53_m8_seed100.json / .jsonl
  - benchmark/results/glm53_m8_seed2026.json / .jsonl
Merged Frozen Output:
  - benchmark/results/glm53_m8_final_450.json / .jsonl
  - benchmark/results/frozen_m8/glm53_m8_final_450.json / .jsonl
"""

import json
import os
import shutil
import sys
import time
from typing import Any, Dict, List

sys.path.insert(0, os.path.abspath("."))

from benchmark.runner import (
    BenchmarkRunner,
    BenchmarkRunResult,
    build_benchmark_matrix,
    run_batch_orchestrator
)


def run_seed_batch(seed: int, live_model: bool = True) -> Dict[str, Any]:
    print(f"\n{'='*70}")
    print(f"COMMENCING M8 BATCH FOR SEED {seed} (150 Trials)")
    print(f"{'='*70}")

    out_json = f"benchmark/results/glm53_m8_seed{seed}.json"
    out_jsonl = f"benchmark/results/glm53_m8_seed{seed}.jsonl"

    matrix = build_benchmark_matrix(
        profile="resilience",
        catalog="v2",
        seeds=[seed],
        live_model=live_model,
        provider="nvidia",
        model="z-ai/glm-5.3"
    )

    print(f"Constructed matrix of {len(matrix)} trials for seed {seed}.")
    print(f"Target JSON : {os.path.abspath(out_json)}")
    print(f"Target JSONL: {os.path.abspath(out_jsonl)}")

    payload = run_batch_orchestrator(
        trials=matrix,
        output_path=out_json,
        headless=True,
        resume_mode=True,
        reset_db=False
    )
    return payload


def main():
    target_seeds = [42, 100, 2026]
    all_runs: List[BenchmarkRunResult] = []
    
    start_total = time.perf_counter()

    for seed in target_seeds:
        out_json = f"benchmark/results/glm53_m8_seed{seed}.json"
        out_jsonl = f"benchmark/results/glm53_m8_seed{seed}.jsonl"
        
        # Check if seed is already completely executed (150 trials)
        if os.path.exists(out_json):
            try:
                with open(out_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if len(data.get("runs", [])) == 150:
                    print(f"\n[SEED {seed}] Found existing completed batch (150 trials). Loading from checkpoint...")
                    all_runs.extend([BenchmarkRunResult(**r) for r in data["runs"]])
                    continue
            except Exception:
                pass

        # Execute or resume seed batch
        res = run_seed_batch(seed, live_model=True)
        all_runs.extend([BenchmarkRunResult(**r) for r in res["runs"]])

    print(f"\n{'='*70}")
    print(f"ALL 3 SEEDS EXECUTED. TOTAL TRIALS: {len(all_runs)} / 450")
    print(f"{'='*70}")

    # Validate trial count
    if len(all_runs) != 450:
        print(f"[WARNING] Expected 450 runs, but gathered {len(all_runs)}. Check seed logs.")

    # 1. Generate Merged Final Files
    final_json = "benchmark/results/glm53_m8_final_450.json"
    final_jsonl = "benchmark/results/glm53_m8_final_450.jsonl"
    os.makedirs(os.path.dirname(final_json), exist_ok=True)

    # Write merged JSONL
    with open(final_jsonl, "w", encoding="utf-8") as f_jl:
        for r in all_runs:
            f_jl.write(json.dumps(r.model_dump(mode="json")) + "\n")

    # Compute comprehensive metrics
    aggregated = BenchmarkRunner.aggregate_metrics(all_runs)

    final_payload = {
        "metadata": {
            "milestone": "M8",
            "model_name": "z-ai/glm-5.3",
            "provider": "NVIDIA",
            "catalog": "v2",
            "profile": "resilience",
            "seeds": target_seeds,
            "total_configured": 450,
            "total_executed": len(all_runs),
            "execution_duration_sec": time.perf_counter() - start_total
        },
        "summary": aggregated,
        "runs": [r.model_dump(mode="json") for r in all_runs]
    }

    with open(final_json, "w", encoding="utf-8") as f_j:
        json.dump(final_payload, f_j, indent=2)

    # 2. Freeze Dataset into benchmark/results/frozen_m8/
    frozen_dir = "benchmark/results/frozen_m8"
    os.makedirs(frozen_dir, exist_ok=True)
    shutil.copy2(final_json, os.path.join(frozen_dir, "glm53_m8_final_450.json"))
    shutil.copy2(final_jsonl, os.path.join(frozen_dir, "glm53_m8_final_450.jsonl"))

    print(f"\n[ORCHESTRATOR] Merged results written to: {os.path.abspath(final_json)}")
    print(f"[ORCHESTRATOR] Frozen snapshot copied to: {os.path.abspath(frozen_dir)}")

    # 3. Print Final Metric Table
    print("\n" + "="*70)
    print("M8 GLM-5.3 450-TRIAL BENCHMARK SUMMARY REPORT")
    print("="*70)
    print(f"Total Trials          : {len(all_runs)}")
    print(f"Overall TCR           : {aggregated.get('true_completion_rate_pct', 0.0):.2f}%")
    print(f"Overall FCR           : {aggregated.get('false_completion_rate_pct', 0.0):.2f}%")
    print(f"Overall Refusals      : {aggregated.get('not_verified_refusals', 0)}")
    print(f"Recovery Success Rate : {aggregated.get('recovery_success_rate_pct', 0.0):.2f}%")
    print(f"Recovery Yield Lift   : {aggregated.get('recovery_effect', {}).get('recovery_yield_lift_pct', 0.0):+.2f}%")

    sys_sum = aggregated.get("system_summaries", {})
    print("\nSystem Breakdown:")
    for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        sub = sys_sum.get(s, {})
        print(f"  {s:<10} | TCR: {sub.get('tcr_pct', 0.0):5.1f}% | FCR: {sub.get('fcr_pct', 0.0):5.1f}% | Refusals: {sub.get('refusals', 0):3d} | Avg Latency: {sub.get('avg_duration_ms', 0.0)/1000.0:.2f}s | Avg Steps: {sub.get('avg_steps', 0.0):.1f}")

    verif = aggregated.get("verification_effect", {})
    recov = aggregated.get("recovery_effect", {})
    print(f"\nVerification Effect (B - A):")
    print(f"  TCR Delta           : {verif.get('tcr_delta_pct', 0.0):+.2f}%")
    print(f"  FCR Reduction       : {verif.get('fcr_reduction_pct', 0.0):+.2f}% (System A FCR: {verif.get('a_fcr_pct', 0.0):.1f}% -> System B: {verif.get('b_fcr_pct', 0.0):.1f}%)")

    print(f"\nRecovery Effect (C - B):")
    print(f"  TCR Lift (Yield)    : {recov.get('recovery_yield_lift_pct', 0.0):+.2f}% (System B TCR: {recov.get('b_tcr_pct', 0.0):.1f}% -> System C: {recov.get('c_tcr_pct', 0.0):.1f}%)")

    toks = aggregated.get("token_telemetry", {})
    print(f"\nToken & Model Telemetry:")
    print(f"  Total Model Calls   : {toks.get('total_model_calls', 0)}")
    print(f"  Total Tokens        : {toks.get('total_tokens', 0):,}")
    print(f"  Prompt Tokens       : {toks.get('total_prompt_tokens', 0):,}")
    print(f"  Completion Tokens   : {toks.get('total_completion_tokens', 0):,}")
    print(f"  Avg Tokens/Trial    : {toks.get('avg_tokens_per_trial', 0.0):.1f}")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
