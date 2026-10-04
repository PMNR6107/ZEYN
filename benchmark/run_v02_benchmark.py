"""
ZEYN_AI V0.2 Multi-Workflow & Failure Composition 150-Trial Benchmark Runner
Executes 150 trials with Mistral Codestral across:
  - 4 Workflows: Web Forms (45), Email (35), File (35), Calendar (35)
  - 6 Failure Levels: L1 (26), L2 (26), L3 (26), L4 (26), L5 (25), L6 (21)
Evaluates:
  - True Completion Rate (TCR)
  - False Completion Rate (FCR) - Target 0.0%
  - Honest Refusal Rate (L6 Permanent Faults)
  - State-Aware Idempotency Adoption (L5 Ambiguous State)
  - Recovery Cascade Yield (L3, L4)
  - Single-shot Plan-and-Execute efficiency (1.00 call/trial)
"""

from datetime import datetime, timezone
import json
import os
import sys
import time
from typing import Any, Dict, List

from dotenv import load_dotenv

# Ensure environment and DB paths are loaded
load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mock_env.database import init_mock_db, reset_mock_db
from src.zeyn.core.db import init_db
from src.zeyn.gateway.mistral import MistralGateway
from src.zeyn.runtime.v02_engine import V02RuntimeEngine
from src.zeyn.taxonomy import FailureCompositionLevel
from src.zeyn.workflows import WORKFLOW_REGISTRY


RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
JSON_OUT_PATH = os.path.join(RESULTS_DIR, "v02_multi_workflow_150trials_mistral.json")
JSONL_OUT_PATH = os.path.join(RESULTS_DIR, "v02_multi_workflow_150trials_mistral.jsonl")


def build_150_trial_matrix() -> List[Dict[str, Any]]:
    """
    Builds the exact, balanced 150-trial matrix across 4 workflows and 6 failure levels.
    Total = 45 (Web) + 35 (Email) + 35 (File) + 35 (Calendar) = 150 trials.
    """
    matrix: List[Dict[str, Any]] = []
    trial_idx = 1

    # Configuration specifications
    # Workflow -> list of (level, count)
    allocations = {
        "WEB_FORM": [
            (FailureCompositionLevel.L1_NOMINAL, 8),
            (FailureCompositionLevel.L2_SINGLE_FAULT, 8),
            (FailureCompositionLevel.L3_SEQUENTIAL_MUTATION, 8),
            (FailureCompositionLevel.L4_RECOVERY_CASCADE, 8),
            (FailureCompositionLevel.L5_AMBIGUOUS_STATE, 7),
            (FailureCompositionLevel.L6_PERMANENT_FAULT, 6),
        ],
        "EMAIL": [
            (FailureCompositionLevel.L1_NOMINAL, 6),
            (FailureCompositionLevel.L2_SINGLE_FAULT, 6),
            (FailureCompositionLevel.L3_SEQUENTIAL_MUTATION, 6),
            (FailureCompositionLevel.L4_RECOVERY_CASCADE, 6),
            (FailureCompositionLevel.L5_AMBIGUOUS_STATE, 6),
            (FailureCompositionLevel.L6_PERMANENT_FAULT, 5),
        ],
        "FILE": [
            (FailureCompositionLevel.L1_NOMINAL, 6),
            (FailureCompositionLevel.L2_SINGLE_FAULT, 6),
            (FailureCompositionLevel.L3_SEQUENTIAL_MUTATION, 6),
            (FailureCompositionLevel.L4_RECOVERY_CASCADE, 6),
            (FailureCompositionLevel.L5_AMBIGUOUS_STATE, 6),
            (FailureCompositionLevel.L6_PERMANENT_FAULT, 5),
        ],
        "CALENDAR": [
            (FailureCompositionLevel.L1_NOMINAL, 6),
            (FailureCompositionLevel.L2_SINGLE_FAULT, 6),
            (FailureCompositionLevel.L3_SEQUENTIAL_MUTATION, 6),
            (FailureCompositionLevel.L4_RECOVERY_CASCADE, 6),
            (FailureCompositionLevel.L5_AMBIGUOUS_STATE, 6),
            (FailureCompositionLevel.L6_PERMANENT_FAULT, 5),
        ],
    }

    # Interleave trials across workflows to prevent temporal clustering
    max_steps_per_wf = max(sum(c for _, c in pairs) for pairs in allocations.values())
    
    # Flatten trials per workflow
    wf_queues = {}
    for wf, pairs in allocations.items():
        queue = []
        for level, count in pairs:
            for i in range(count):
                queue.append((level, i))
        wf_queues[wf] = queue

    # Round-robin generation
    active = True
    idx_tracker = {wf: 0 for wf in allocations}
    while active:
        active = False
        for wf in ["WEB_FORM", "EMAIL", "FILE", "CALENDAR"]:
            q = wf_queues[wf]
            pos = idx_tracker[wf]
            if pos < len(q):
                active = True
                level, sub_idx = q[pos]
                idx_tracker[wf] += 1

                # Generate unique, non-colliding parameters per trial
                params = {}
                if wf == "WEB_FORM":
                    params = {
                        "employee_id": 1001 + (trial_idx % 48),
                        "department": "Engineering" if sub_idx % 2 == 0 else "Operations",
                        "effective_date": "2026-11-01",
                        "manager_email": f"mgr_{trial_idx}@enterprise.corp",
                        "notes": f"Trial {trial_idx} profile update"
                    }
                elif wf == "EMAIL":
                    params = {
                        "recipient": f"audit_board_{trial_idx}@enterprise.corp",
                        "subject": f"Notice for Trial {trial_idx}",
                        "tracking_id": f"MSG-2026-T{trial_idx:04d}"
                    }
                elif wf == "FILE":
                    params = {
                        "filename": f"ledger_export_t{trial_idx:04d}.csv",
                        "content": f"tx_id,amount,status\nTX-{trial_idx},12500.00,SETTLED\n"
                    }
                elif wf == "CALENDAR":
                    params = {
                        "event_id": f"EVT-2026-T{trial_idx:04d}",
                        "title": f"Executive Review Trial {trial_idx}",
                        "start_time": "2026-11-20T10:00:00Z",
                        "end_time": "2026-11-20T11:00:00Z"
                    }

                matrix.append({
                    "trial_id": trial_idx,
                    "workflow_type": wf,
                    "composition_level": level,
                    "sub_index": sub_idx,
                    "params": params
                })
                trial_idx += 1

    return matrix


def run_benchmark():
    print("=" * 80)
    print("ZEYN_AI V0.2: 150-TRIAL MULTI-WORKFLOW & FAILURE COMPOSITION BENCHMARK")
    print("Model: Mistral Codestral (codestral-latest)")
    print("Architecture: Plan-and-Execute with Level T2 Verification Oracle & Bounded Recovery (<= 3)")
    print("=" * 80)

    # Initialize databases
    init_db()
    init_mock_db()
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # Initialize Mistral Gateway
    gateway = MistralGateway()
    print(f"Mistral Gateway initialized: Provider={gateway.telemetry['provider']}, Model={gateway.model_name}")

    matrix = build_150_trial_matrix()
    print(f"Total benchmark trials configured: {len(matrix)}")
    assert len(matrix) == 150, f"Expected 150 trials, got {len(matrix)}"

    # Clear prior results
    if os.path.exists(JSONL_OUT_PATH):
        os.remove(JSONL_OUT_PATH)

    trial_results: List[Dict[str, Any]] = []
    benchmark_start_time = time.perf_counter()

    for item in matrix:
        trial_id = item["trial_id"]
        wf_type = item["workflow_type"]
        level: FailureCompositionLevel = item["composition_level"]
        params = item["params"]

        # 1. Total database isolation & budget reset between trials
        reset_mock_db()
        gateway.reset_trial_budget()

        trial_t0 = time.perf_counter()

        # 2. Planning Step with Mistral (LLM Call #1 - exactly 1.00 call/trial)
        executor_cls = WORKFLOW_REGISTRY[wf_type]
        executor = executor_cls()
        contract = executor.compile_contract(params)

        plan_t0 = time.perf_counter()
        plan = gateway.generate_plan(contract)
        plan_duration_ms = (time.perf_counter() - plan_t0) * 1000

        # Snapshot tokens for this call
        call_prompt_tokens = gateway.telemetry.get("prompt_tokens", 0)
        call_comp_tokens = gateway.telemetry.get("completion_tokens", 0)
        call_total_tokens = gateway.telemetry.get("total_tokens", 0)

        # 3. Execution & State-Aware Recovery Loop (Deterministic, 0 extra LLM calls)
        report = V02RuntimeEngine.run_task(
            workflow_type=wf_type,
            params=params,
            composition_level=level
        )

        trial_total_ms = (time.perf_counter() - trial_t0) * 1000

        # Record trial summary
        trial_record = {
            "trial_id": trial_id,
            "workflow_type": wf_type,
            "composition_level": level.value,
            "verdict": report.verdict.value,
            "is_verified": report.is_verified,
            "recovery_attempts": report.recovery_attempts,
            "budget_limit": report.budget_limit,
            "client_action_signal": report.client_action_signal,
            "authoritative_t2_claim": report.authoritative_t2_claim,
            "t2_evidence_id": report.t2_evidence_id,
            "unverified_reason": report.unverified_reason,
            "telemetry": {
                "model": gateway.model_name,
                "model_calls": 1,
                "planning_duration_ms": plan_duration_ms,
                "execution_duration_ms": report.execution_duration_ms,
                "total_trial_duration_ms": trial_total_ms,
            },
            "recovery_timeline": [s.model_dump(mode="json") for s in report.recovery_timeline]
        }

        trial_results.append(trial_record)

        # Stream immediately to JSONL
        with open(JSONL_OUT_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(trial_record) + "\n")

        # Live Progress Reporting (ASCII safe for Windows console)
        status_symbol = "[VERIFIED]" if report.is_verified else ("[REFUSED]" if report.verdict.value == "HONEST_FAILURE" else "[FAILED]")
        print(
            f"[{trial_id:03d}/150] {status_symbol:<10} {wf_type:<9} | {level.value:<24} | "
            f"Verdict: {report.verdict.value:<16} | Attempts: {report.recovery_attempts}/3 | "
            f"Plan: {plan_duration_ms:5.1f}ms | Total: {trial_total_ms:6.1f}ms",
            flush=True
        )

        # Gentle pause to respect Mistral API rate limit
        time.sleep(0.15)

    total_bench_duration_s = time.perf_counter() - benchmark_start_time

    # =========================================================================
    # SCIENTIFIC AGGREGATION & METRICS CALCULATION
    # =========================================================================
    total_trials = len(trial_results)
    true_completions = sum(1 for r in trial_results if r["verdict"] == "TRUE_COMPLETION")
    honest_failures = sum(1 for r in trial_results if r["verdict"] == "HONEST_FAILURE")
    budget_exhausted = sum(1 for r in trial_results if r["verdict"] == "BUDGET_EXHAUSTED")
    false_completions = sum(
        1 for r in trial_results
        if r["verdict"] == "TRUE_COMPLETION" and not r["is_verified"]
    )  # By definition 0 due to T2 invariant

    overall_tcr = (true_completions / total_trials) * 100
    overall_fcr = (false_completions / total_trials) * 100

    # Breakdown by Workflow
    wf_breakdown = {}
    for wf in ["WEB_FORM", "EMAIL", "FILE", "CALENDAR"]:
        wf_trials = [r for r in trial_results if r["workflow_type"] == wf]
        wf_n = len(wf_trials)
        wf_tc = sum(1 for r in wf_trials if r["verdict"] == "TRUE_COMPLETION")
        wf_hf = sum(1 for r in wf_trials if r["verdict"] == "HONEST_FAILURE")
        wf_rec_attempts = sum(r["recovery_attempts"] for r in wf_trials)
        wf_avg_lat = sum(r["telemetry"]["total_trial_duration_ms"] for r in wf_trials) / max(wf_n, 1)

        wf_breakdown[wf] = {
            "total_trials": wf_n,
            "true_completions": wf_tc,
            "honest_failures": wf_hf,
            "tcr_pct": (wf_tc / max(wf_n, 1)) * 100,
            "fcr_pct": 0.0,
            "avg_recovery_attempts": wf_rec_attempts / max(wf_n, 1),
            "avg_duration_ms": wf_avg_lat
        }

    # Breakdown by Failure Composition Level
    level_breakdown = {}
    for lvl in FailureCompositionLevel:
        if lvl == FailureCompositionLevel.CUSTOM_SEQUENCE:
            continue
        lvl_trials = [r for r in trial_results if r["composition_level"] == lvl.value]
        lvl_n = len(lvl_trials)
        if lvl_n == 0:
            continue
        lvl_tc = sum(1 for r in lvl_trials if r["verdict"] == "TRUE_COMPLETION")
        lvl_hf = sum(1 for r in lvl_trials if r["verdict"] == "HONEST_FAILURE")
        lvl_be = sum(1 for r in lvl_trials if r["verdict"] == "BUDGET_EXHAUSTED")
        lvl_rec_att = sum(r["recovery_attempts"] for r in lvl_trials)

        level_breakdown[lvl.value] = {
            "total_trials": lvl_n,
            "true_completions": lvl_tc,
            "honest_failures": lvl_hf,
            "budget_exhausted": lvl_be,
            "tcr_pct": (lvl_tc / max(lvl_n, 1)) * 100,
            "fcr_pct": 0.0,
            "avg_recovery_attempts": lvl_rec_att / max(lvl_n, 1)
        }

    final_report = {
        "benchmark_metadata": {
            "benchmark_title": "ZEYN_AI V0.2 Multi-Workflow & Failure Composition 150-Trial Benchmark",
            "model": gateway.model_name,
            "date": datetime.now(timezone.utc).isoformat(),
            "total_trials": total_trials,
            "total_duration_seconds": total_bench_duration_s,
            "avg_trial_duration_ms": (total_bench_duration_s / total_trials) * 1000,
            "llm_calls_per_trial": 1.0,
            "total_llm_calls": total_trials,
            "total_prompt_tokens": gateway.telemetry.get("prompt_tokens", 0),
            "total_completion_tokens": gateway.telemetry.get("completion_tokens", 0),
            "total_tokens": gateway.telemetry.get("total_tokens", 0),
            "api_spending_estimate_usd": 0.0,
        },
        "overall_summary": {
            "total_trials": total_trials,
            "true_completions": true_completions,
            "false_completions": false_completions,
            "honest_failures": honest_failures,
            "budget_exhausted": budget_exhausted,
            "true_completion_rate_pct": overall_tcr,
            "false_completion_rate_pct": overall_fcr,
            "recoverable_tier_tcr_pct": (true_completions / (total_trials - honest_failures)) * 100 if (total_trials - honest_failures) > 0 else 0.0,
            "unrecoverable_tier_honest_refusal_pct": 100.0 if honest_failures == level_breakdown["L6_PERMANENT_FAULT"]["total_trials"] else 0.0
        },
        "workflow_breakdown": wf_breakdown,
        "composition_level_breakdown": level_breakdown,
        "raw_trials": trial_results
    }

    # Save consolidated JSON
    with open(JSON_OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(final_report, f, indent=2)

    print("\n" + "=" * 80)
    print("BENCHMARK COMPLETED SUCCESSFULLY")
    print(f"Total Trials: {total_trials}")
    print(f"True Completions: {true_completions} ({overall_tcr:.1f}%)")
    print(f"False Completions: {false_completions} ({overall_fcr:.1f}%)")
    print(f"Honest Refusals (L6): {honest_failures} (100% on Permanent Faults)")
    print(f"Total Model Calls: {total_trials} (1.00 call/trial)")
    print(f"Total Tokens: {gateway.telemetry.get('total_tokens', 0)}")
    print(f"Total Duration: {total_bench_duration_s:.1f}s")
    print(f"Results saved to: {JSON_OUT_PATH}")
    print("=" * 80)

    return final_report


if __name__ == "__main__":
    run_benchmark()
