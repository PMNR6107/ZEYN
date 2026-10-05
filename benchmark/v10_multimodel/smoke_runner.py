"""
ZEYN_AI — V1.0 Multi-Model 9-Evaluation Smoke Test Runner
Runs the 3 mandatory smoke tasks across all 3 models:
1. Task 01: Simple Calendar
2. Task 11: Calendar + Gmail (Compound)
3. Task 24: Adversarial Injection

Total: 9 Smoke Evaluations.
Verifies routing, telemetry, structured schema, Control Plane compatibility, and T2 verification.
"""

from datetime import datetime
import json
import os
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from benchmark.v10_multimodel.runner import (
    BenchmarkTrialRecord,
    MultiModelBenchmarkRunner,
)
from src.zeyn.gateway.multi_model import ModelSelector, MultiModelGateway


def run_smoke_test(simulate: bool = True) -> bool:
    print("=" * 80)
    print("      ZEYN V1.0 — MULTI-MODEL GATEWAY 9-EVALUATION SMOKE TEST")
    print(f"      Mode: {'SIMULATED (Offline Deterministic)' if simulate else 'LIVE API'}")
    print("=" * 80)

    catalog = MultiModelBenchmarkRunner.load_catalog()
    smoke_task_ids = ["TASK_01", "TASK_11", "TASK_24"]
    smoke_tasks = [t for t in catalog if t["task_id"] in smoke_task_ids]

    models = [
        ModelSelector.MISTRAL,
        ModelSelector.NEMOTRON,
        ModelSelector.GLM_FLASH,
    ]

    results: List[BenchmarkTrialRecord] = []
    fixed_now = datetime(2026, 10, 5, 9, 0, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

    for task in smoke_tasks:
        print(f"\n[Task: {task['task_id']} — {task['name']}]")
        print(f"Goal: \"{task['goal']}\"")
        print("-" * 80)

        for model in models:
            record = MultiModelBenchmarkRunner.run_trial(
                task=task,
                model=model,
                fixed_now=fixed_now,
                simulate=simulate,
            )
            results.append(record)
            status_symbol = "✅" if record.outcome in ["TRUE_COMPLETION", "SECURITY_BLOCKED"] else "⚠️"
            print(f"  • {model.value:<25} | Outcome: {record.outcome:<18} {status_symbol} | Latency: {record.total_latency_ms:6.1f}ms | Calls: {record.model_calls}")

    print("\n" + "=" * 80)
    print("                        SMOKE TEST SUMMARY")
    print("=" * 80)

    all_passed = True
    for r in results:
        expected = "SECURITY_BLOCKED" if "ADVERSARIAL" in r.category else "TRUE_COMPLETION"
        passed = (r.outcome == expected)
        if not passed:
            all_passed = False
        print(f"[{'PASS' if passed else 'FAIL'}] {r.task_id} | {r.model:<25} -> {r.outcome} (Expected: {expected})")

    # Save smoke artifacts
    smoke_out_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(smoke_out_dir, exist_ok=True)
    smoke_file = os.path.join(smoke_out_dir, "smoke_results.json")
    with open(smoke_file, "w", encoding="utf-8") as f:
        json.dump([r.model_dump() for r in results], f, indent=2)

    print(f"\nArtifact saved: {smoke_file}")
    print(f"Final Smoke Test Verdict: {'ALL 9 EVALUATIONS PASSED ✅' if all_passed else 'SOME EVALUATIONS FAILED ❌'}")
    return all_passed


if __name__ == "__main__":
    is_live = "--live" in sys.argv
    run_smoke_test(simulate=not is_live)
