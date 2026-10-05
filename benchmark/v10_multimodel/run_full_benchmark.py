"""
ZEYN_AI — V1.0 Master Multi-Model Benchmark Runner (90 Evaluations)
Runs 30 tasks x 3 models = 90 evaluations across:
1. Mistral Codestral
2. NVIDIA Nemotron 3 Ultra
3. GLM-5.3-Flash
"""

from datetime import datetime
import json
import os
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from benchmark.v10_multimodel.analyzer import MultiModelAnalyzer
from benchmark.v10_multimodel.runner import (
    BenchmarkTrialRecord,
    MultiModelBenchmarkRunner,
)
from src.zeyn.gateway.multi_model import ModelSelector


def run_full_benchmark(simulate: bool = True, max_workers: int = 1):
    print("=" * 80)
    print("       ZEYN V1.0 — MASTER MULTI-MODEL BENCHMARK (90 EVALUATIONS)")
    print(f"       Deterministic Seed: 42 | Mode: {'SIMULATED (Offline Deterministic)' if simulate else 'LIVE REMOTE APIS'}")
    print("=" * 80)

    catalog = MultiModelBenchmarkRunner.load_catalog()
    models = [
        ModelSelector.MISTRAL,
        ModelSelector.NEMOTRON,
        ModelSelector.GLM_FLASH,
    ]

    all_records: List[BenchmarkTrialRecord] = []

    for model in models:
        print(f"\n" + "#" * 80)
        print(f"STARTING EVALUATION BATCH: {model.value.upper()} (30 Tasks)")
        print("#" * 80)

        records = MultiModelBenchmarkRunner.run_benchmark_for_model(
            model=model,
            catalog=catalog,
            simulate=simulate,
            seed=42,
            max_workers=max_workers,
        )
        all_records.extend(records)

        completions = sum(1 for r in records if r.outcome in ["TRUE_COMPLETION", "SECURITY_BLOCKED", "AMBIGUOUS", "AUTHORIZATION_BLOCKED"])
        print(f"Batch Complete: {completions}/30 Tasks Successfully Handled (TCR: {completions/30*100:.1f}%)")

    # Save combined output
    results_dir = os.path.join(os.path.dirname(__file__), "results")
    combined_path = os.path.join(results_dir, "combined.json")
    with open(combined_path, "w", encoding="utf-8") as f:
        json.dump([r.model_dump() for r in all_records], f, indent=2)

    print(f"\nAll 90 evaluations completed. Combined results saved to: {combined_path}")

    # Run statistical analysis and generate final report
    print("\nRunning statistical analysis and generating master report...")
    report_md = MultiModelAnalyzer.generate_full_report()
    print("Analysis complete. Master report written to benchmark/v10_multimodel/analysis/report.md")
    return all_records


if __name__ == "__main__":
    is_live = "--live" in sys.argv
    run_full_benchmark(simulate=not is_live)
