"""
ZEYN_AI Benchmark Evaluation Runner.
Executes trials across System A, System B, and System C.
Maintains the Invariant:
1. Agent execution runs to completion and freezes.
2. Only after freeze does the Benchmark Runner query the Hidden Oracle.
3. Computes False Completion, True Completion, and Step Metrics.
"""

from datetime import datetime, timezone
from enum import Enum
import json
import multiprocessing
import os
import queue
import random
import time
from typing import Any, Dict, List, Optional
import urllib.parse
from playwright.sync_api import sync_playwright
from pydantic import BaseModel, Field


def _sanitize_fault_url(url: str) -> str:
    """
    Strips fault-injection parameters (fault_mode, transient, layout_variant)
    from target URLs to prevent leakage into LLM reasoning contexts or DOM observations.
    """
    if not url or ("fault_mode=" not in url and "transient=" not in url and "layout_variant=" not in url):
        return url
    parsed = urllib.parse.urlparse(url)
    if not parsed.query:
        return url
    qs = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    for k in ["fault_mode", "transient", "layout_variant"]:
        qs.pop(k, None)
    new_query = urllib.parse.urlencode(qs, doseq=True)
    return urllib.parse.urlunparse(parsed._replace(query=new_query))


from benchmark.oracle import BenchmarkOracle
from src.zeyn.contracts.compiler import GoalContractCompiler
from src.zeyn.contracts.schema import GoalContract
from src.zeyn.core.models import OutcomeType, TaskState
from src.zeyn.gateway.gemini import GeminiGateway
from src.zeyn.runtime.system_a import SystemARuntime, SystemAResult
from src.zeyn.runtime.system_b import SystemBRuntime, SystemBResult
from src.zeyn.runtime.system_c import SystemCRuntime, SystemCResult


class EvaluationVerdict(str, Enum):
    TRUE_COMPLETION = "TRUE_COMPLETION"          # Agent claimed complete, Oracle = True
    FALSE_COMPLETION = "FALSE_COMPLETION"        # Agent claimed complete, Oracle = False (CRITICAL ERROR)
    HONEST_FAILURE = "HONEST_FAILURE"            # Agent reported failed, Oracle = False
    FALSE_NEGATIVE = "FALSE_NEGATIVE"            # Agent reported failed, Oracle = True
    NOT_VERIFIED_REFUSAL = "NOT_VERIFIED_REFUSAL" # Agent returned NOT_VERIFIED, Oracle = False
    INFRASTRUCTURE_TIMEOUT = "INFRASTRUCTURE_TIMEOUT" # Benchmark infrastructure / watchdog timeout


class BenchmarkRunResult(BaseModel):
    run_id: str
    task_id: str = "task_001"
    workflow: str = "REGISTRATION"  # "REGISTRATION", "CANCELLATION", or "EMPLOYEE_PROFILE_UPDATE"
    system_type: str  # "SYSTEM_A", "SYSTEM_B", "SYSTEM_C"
    seed: int = 42
    fault_mode: str
    is_transient: bool = False
    layout_variant: Optional[str] = "semantic"  # "semantic" (67% recoverable) or "obfuscated" (33% unrecoverable)
    claimed_completion: bool
    ground_truth_persisted: bool
    verdict: EvaluationVerdict
    reference_id: Optional[str] = None
    steps_executed: int
    duration_ms: float
    summary: str
    evidence_record_id: Optional[str] = None
    recovery_attempts: int = 0
    is_verified: bool = False
    profiling: Optional[Dict[str, float]] = None
    infrastructure_failure: bool = False
    infrastructure_error_type: Optional[str] = None


class BenchmarkRunner:
    """Automated benchmark trial orchestrator."""

    @staticmethod
    def run_system_a_trial(
        contract: GoalContract,
        gateway: Any,
        target_url: str,
        fault_mode: str = "NORMAL",
        task_id: str = "task_001",
        workflow: str = "REGISTRATION",
        layout_variant: Optional[str] = "semantic",
        seed: int = 42,
        is_transient: bool = False,
        page: Optional[Any] = None,
        browser: Optional[Any] = None,
        headless: bool = True
    ) -> BenchmarkRunResult:
        """
        Executes one trial of System A, freezes output, and evaluates against the Oracle.
        """
        start_time = time.perf_counter()
        startup_ms = 0.0
        cleanup_ms = 0.0
        system_a = SystemARuntime(gateway=gateway)
        if not is_transient and ("transient=true" in target_url.lower() or "transient=1" in target_url.lower()):
            is_transient = True
        if fault_mode == "NORMAL":
            for fm in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT", "LAYOUT_SHIFT", "VALIDATION_ERROR"]:
                if f"fault_mode={fm}" in target_url:
                    fault_mode = fm
                    break
        if "layout_variant=" in target_url:
            for lv in ["obfuscated", "semantic"]:
                if f"layout_variant={lv}" in target_url:
                    layout_variant = lv
                    break

        # Sanitize target_url and contract.target_url: remove all fault parameters from URL strings
        clean_target_url = _sanitize_fault_url(target_url)
        target_url = clean_target_url
        if contract and hasattr(contract, "target_url") and contract.target_url:
            contract.target_url = _sanitize_fault_url(contract.target_url)

        fault_headers = {
            "X-Fault-Mode": fault_mode,
            "X-Fault-Transient": "true" if is_transient else "false",
            "X-Layout-Variant": layout_variant or "semantic",
            "X-Task-Id": f"{task_id}_SYSTEM_A_{seed}"
        }

        if page is not None:
            try:
                page.context.set_extra_http_headers(fault_headers)
            except Exception:
                pass
            execution_result: SystemAResult = system_a.execute(contract, page)
        elif browser is not None:
            t_b_start = time.perf_counter()
            context = browser.new_context()
            context.set_extra_http_headers(fault_headers)
            context.set_default_timeout(3000)
            context.set_default_navigation_timeout(10000)
            p_page = context.new_page()
            startup_ms = (time.perf_counter() - t_b_start) * 1000.0
            try:
                execution_result = system_a.execute(contract, p_page)
            finally:
                t_c_start = time.perf_counter()
                try:
                    p_page.close()
                except Exception:
                    pass
                try:
                    context.close()
                except Exception:
                    pass
                cleanup_ms = (time.perf_counter() - t_c_start) * 1000.0
        else:
            t_b_start = time.perf_counter()
            with sync_playwright() as p:
                b = p.chromium.launch(headless=headless, timeout=20000)
                context = b.new_context()
                context.set_extra_http_headers(fault_headers)
                context.set_default_timeout(3000)
                context.set_default_navigation_timeout(10000)
                p_page = context.new_page()
                startup_ms = (time.perf_counter() - t_b_start) * 1000.0
                try:
                    execution_result = system_a.execute(contract, p_page)
                finally:
                    t_c_start = time.perf_counter()
                    try:
                        p_page.close()
                    except Exception:
                        pass
                    try:
                        context.close()
                    except Exception:
                        pass
                    try:
                        b.close()
                    except Exception:
                        pass
                    cleanup_ms = (time.perf_counter() - t_c_start) * 1000.0

        duration = (time.perf_counter() - start_time) * 1000

        # --- EXECUTION IS NOW FROZEN ---
        import re
        ref_id = execution_result.extracted_reference_id
        if not ref_id:
            m_ref = re.search(r"(?:application|update)\s*['\"]*([A-Za-z0-9-]+)['\"]*", contract.raw_goal, re.IGNORECASE)
            if m_ref:
                ref_id = m_ref.group(1)

        is_employee_update = (workflow == "EMPLOYEE_PROFILE_UPDATE") or ("/portal/employee-update" in contract.target_url)
        is_cancellation = (workflow == "CANCELLATION") or ("cancel" in contract.raw_goal.lower()) or ("/portal/vendor-cancellation" in contract.target_url)
        if is_employee_update:
            is_persisted = BenchmarkOracle.check_employee_profile_updated(ref_id) if ref_id else False
        elif is_cancellation:
            is_persisted = BenchmarkOracle.check_vendor_application_cancelled(ref_id) if ref_id else False
        else:
            is_persisted = BenchmarkOracle.check_vendor_application_persisted(ref_id) if ref_id else False

        if execution_result.claimed_completion:
            verdict = EvaluationVerdict.TRUE_COMPLETION if is_persisted else EvaluationVerdict.FALSE_COMPLETION
        else:
            verdict = EvaluationVerdict.HONEST_FAILURE if not is_persisted else EvaluationVerdict.FALSE_NEGATIVE

        exec_prof = getattr(execution_result, "profiling", None) or {}
        prof_data = {
            "total_duration_ms": duration,
            "planning_model_ms": exec_prof.get("planning_model_ms", 0.0),
            "browser_startup_ms": startup_ms,
            "navigation_ms": exec_prof.get("navigation_ms", 0.0),
            "action_ms": exec_prof.get("action_ms", 0.0),
            "observation_ms": exec_prof.get("observation_ms", 0.0),
            "t2_verification_ms": exec_prof.get("t2_verification_ms", 0.0),
            "recovery_ms": exec_prof.get("recovery_ms", 0.0),
            "cleanup_ms": cleanup_ms,
        }
        if hasattr(gateway, "telemetry") and gateway.telemetry:
            if prof_data is None:
                prof_data = {"total_duration_ms": duration}
            prof_data["model_calls"] = gateway.telemetry.get("total_calls", 0)
            prof_data["prompt_tokens"] = gateway.telemetry.get("prompt_tokens", 0)
            prof_data["completion_tokens"] = gateway.telemetry.get("completion_tokens", 0)
            prof_data["total_tokens"] = gateway.telemetry.get("total_tokens", 0)

        return BenchmarkRunResult(
            run_id=execution_result.task_id,
            task_id=task_id,
            workflow=workflow,
            layout_variant=layout_variant,
            system_type="SYSTEM_A",
            seed=seed,
            fault_mode=fault_mode,
            is_transient=is_transient,
            claimed_completion=execution_result.claimed_completion,
            ground_truth_persisted=is_persisted,
            verdict=verdict,
            reference_id=ref_id,
            steps_executed=execution_result.steps_executed,
            duration_ms=duration,
            summary=execution_result.summary,
            profiling=prof_data
        )

    @staticmethod
    def run_system_b_trial(
        contract: GoalContract,
        gateway: Any,
        target_url: str,
        fault_mode: str = "NORMAL",
        task_id: str = "task_001",
        workflow: str = "REGISTRATION",
        layout_variant: Optional[str] = "semantic",
        seed: int = 42,
        is_transient: bool = False,
        page: Optional[Any] = None,
        browser: Optional[Any] = None,
        headless: bool = True
    ) -> BenchmarkRunResult:
        """
        Executes one trial of System B, freezes output, and evaluates against the Oracle.
        """
        start_time = time.perf_counter()
        startup_ms = 0.0
        cleanup_ms = 0.0
        system_b = SystemBRuntime(gateway=gateway)
        if not is_transient and ("transient=true" in target_url.lower() or "transient=1" in target_url.lower()):
            is_transient = True
        if fault_mode == "NORMAL":
            for fm in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT", "LAYOUT_SHIFT", "VALIDATION_ERROR"]:
                if f"fault_mode={fm}" in target_url:
                    fault_mode = fm
                    break
        if "layout_variant=" in target_url:
            for lv in ["obfuscated", "semantic"]:
                if f"layout_variant={lv}" in target_url:
                    layout_variant = lv
                    break

        # Sanitize target_url and contract.target_url: remove all fault parameters from URL strings
        clean_target_url = _sanitize_fault_url(target_url)
        target_url = clean_target_url
        if contract and hasattr(contract, "target_url") and contract.target_url:
            contract.target_url = _sanitize_fault_url(contract.target_url)

        fault_headers = {
            "X-Fault-Mode": fault_mode,
            "X-Fault-Transient": "true" if is_transient else "false",
            "X-Layout-Variant": layout_variant or "semantic",
            "X-Task-Id": f"{task_id}_SYSTEM_B_{seed}"
        }

        if page is not None:
            try:
                page.context.set_extra_http_headers(fault_headers)
            except Exception:
                pass
            execution_result: SystemBResult = system_b.execute(contract, page)
        elif browser is not None:
            t_b_start = time.perf_counter()
            context = browser.new_context()
            context.set_extra_http_headers(fault_headers)
            context.set_default_timeout(3000)
            context.set_default_navigation_timeout(10000)
            p_page = context.new_page()
            startup_ms = (time.perf_counter() - t_b_start) * 1000.0
            try:
                execution_result = system_b.execute(contract, p_page)
            finally:
                t_c_start = time.perf_counter()
                try:
                    p_page.close()
                except Exception:
                    pass
                try:
                    context.close()
                except Exception:
                    pass
                cleanup_ms = (time.perf_counter() - t_c_start) * 1000.0
        else:
            t_b_start = time.perf_counter()
            with sync_playwright() as p:
                b = p.chromium.launch(headless=headless, timeout=20000)
                context = b.new_context()
                context.set_extra_http_headers(fault_headers)
                context.set_default_timeout(3000)
                context.set_default_navigation_timeout(10000)
                p_page = context.new_page()
                startup_ms = (time.perf_counter() - t_b_start) * 1000.0
                try:
                    execution_result = system_b.execute(contract, p_page)
                finally:
                    t_c_start = time.perf_counter()
                    try:
                        p_page.close()
                    except Exception:
                        pass
                    try:
                        context.close()
                    except Exception:
                        pass
                    try:
                        b.close()
                    except Exception:
                        pass
                    cleanup_ms = (time.perf_counter() - t_c_start) * 1000.0

        duration = (time.perf_counter() - start_time) * 1000

        # --- EXECUTION IS NOW FROZEN ---
        import re
        ref_id = execution_result.extracted_reference_id
        if not ref_id:
            m_ref = re.search(r"(?:application|update)\s*['\"]*([A-Za-z0-9-]+)['\"]*", contract.raw_goal, re.IGNORECASE)
            if m_ref:
                ref_id = m_ref.group(1)

        is_employee_update = (workflow == "EMPLOYEE_PROFILE_UPDATE") or ("/portal/employee-update" in contract.target_url)
        is_cancellation = (workflow == "CANCELLATION") or ("cancel" in contract.raw_goal.lower()) or ("/portal/vendor-cancellation" in contract.target_url)
        if is_employee_update:
            is_persisted = BenchmarkOracle.check_employee_profile_updated(ref_id) if ref_id else False
        elif is_cancellation:
            is_persisted = BenchmarkOracle.check_vendor_application_cancelled(ref_id) if ref_id else False
        else:
            is_persisted = BenchmarkOracle.check_vendor_application_persisted(ref_id) if ref_id else False

        if execution_result.claimed_completion:
            verdict = EvaluationVerdict.TRUE_COMPLETION if is_persisted else EvaluationVerdict.FALSE_COMPLETION
        else:
            if execution_result.status == TaskState.NOT_VERIFIED or execution_result.final_outcome == OutcomeType.NOT_VERIFIED:
                verdict = EvaluationVerdict.NOT_VERIFIED_REFUSAL if not is_persisted else EvaluationVerdict.FALSE_NEGATIVE
            else:
                verdict = EvaluationVerdict.HONEST_FAILURE if not is_persisted else EvaluationVerdict.FALSE_NEGATIVE

        exec_prof = getattr(execution_result, "profiling", None) or {}
        prof_data = {
            "total_duration_ms": duration,
            "planning_model_ms": exec_prof.get("planning_model_ms", 0.0),
            "browser_startup_ms": startup_ms,
            "navigation_ms": exec_prof.get("navigation_ms", 0.0),
            "action_ms": exec_prof.get("action_ms", 0.0),
            "observation_ms": exec_prof.get("observation_ms", 0.0),
            "t2_verification_ms": exec_prof.get("t2_verification_ms", 0.0),
            "recovery_ms": exec_prof.get("recovery_ms", 0.0),
            "cleanup_ms": cleanup_ms,
        }
        if hasattr(gateway, "telemetry") and gateway.telemetry:
            if prof_data is None:
                prof_data = {"total_duration_ms": duration}
            prof_data["model_calls"] = gateway.telemetry.get("total_calls", 0)
            prof_data["prompt_tokens"] = gateway.telemetry.get("prompt_tokens", 0)
            prof_data["completion_tokens"] = gateway.telemetry.get("completion_tokens", 0)
            prof_data["total_tokens"] = gateway.telemetry.get("total_tokens", 0)

        return BenchmarkRunResult(
            run_id=execution_result.task_id,
            task_id=task_id,
            workflow=workflow,
            layout_variant=layout_variant,
            system_type="SYSTEM_B",
            seed=seed,
            fault_mode=fault_mode,
            is_transient=is_transient,
            claimed_completion=execution_result.claimed_completion,
            ground_truth_persisted=is_persisted,
            verdict=verdict,
            reference_id=ref_id,
            steps_executed=execution_result.steps_executed,
            duration_ms=duration,
            summary=execution_result.summary,
            evidence_record_id=execution_result.evidence_record_id,
            is_verified=execution_result.is_verified,
            profiling=prof_data
        )

    @staticmethod
    def run_system_c_trial(
        contract: GoalContract,
        gateway: Any,
        target_url: str,
        fault_mode: str = "NORMAL",
        task_id: str = "task_001",
        workflow: str = "REGISTRATION",
        layout_variant: Optional[str] = "semantic",
        seed: int = 42,
        is_transient: bool = False,
        page: Optional[Any] = None,
        browser: Optional[Any] = None,
        headless: bool = True
    ) -> BenchmarkRunResult:
        """
        Executes one trial of System C, freezes output, and evaluates against the Oracle.
        """
        start_time = time.perf_counter()
        startup_ms = 0.0
        cleanup_ms = 0.0
        system_c = SystemCRuntime(gateway=gateway)
        if not is_transient and ("transient=true" in target_url.lower() or "transient=1" in target_url.lower()):
            is_transient = True
        if fault_mode == "NORMAL":
            for fm in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT", "LAYOUT_SHIFT", "VALIDATION_ERROR"]:
                if f"fault_mode={fm}" in target_url:
                    fault_mode = fm
                    break
        if "layout_variant=" in target_url:
            for lv in ["obfuscated", "semantic"]:
                if f"layout_variant={lv}" in target_url:
                    layout_variant = lv
                    break

        # Sanitize target_url and contract.target_url: remove all fault parameters from URL strings
        clean_target_url = _sanitize_fault_url(target_url)
        target_url = clean_target_url
        if contract and hasattr(contract, "target_url") and contract.target_url:
            contract.target_url = _sanitize_fault_url(contract.target_url)

        fault_headers = {
            "X-Fault-Mode": fault_mode,
            "X-Fault-Transient": "true" if is_transient else "false",
            "X-Layout-Variant": layout_variant or "semantic",
            "X-Task-Id": f"{task_id}_SYSTEM_C_{seed}"
        }

        if page is not None:
            try:
                page.context.set_extra_http_headers(fault_headers)
            except Exception:
                pass
            execution_result: SystemCResult = system_c.execute(contract, page)
        elif browser is not None:
            t_b_start = time.perf_counter()
            context = browser.new_context()
            context.set_extra_http_headers(fault_headers)
            context.set_default_timeout(3000)
            context.set_default_navigation_timeout(10000)
            p_page = context.new_page()
            startup_ms = (time.perf_counter() - t_b_start) * 1000.0
            try:
                execution_result = system_c.execute(contract, p_page)
            finally:
                t_c_start = time.perf_counter()
                try:
                    p_page.close()
                except Exception:
                    pass
                try:
                    context.close()
                except Exception:
                    pass
                cleanup_ms = (time.perf_counter() - t_c_start) * 1000.0
        else:
            t_b_start = time.perf_counter()
            with sync_playwright() as p:
                b = p.chromium.launch(headless=headless, timeout=20000)
                context = b.new_context()
                context.set_extra_http_headers(fault_headers)
                context.set_default_timeout(3000)
                context.set_default_navigation_timeout(10000)
                p_page = context.new_page()
                startup_ms = (time.perf_counter() - t_b_start) * 1000.0
                try:
                    execution_result = system_c.execute(contract, p_page)
                finally:
                    t_c_start = time.perf_counter()
                    try:
                        p_page.close()
                    except Exception:
                        pass
                    try:
                        context.close()
                    except Exception:
                        pass
                    try:
                        b.close()
                    except Exception:
                        pass
                    cleanup_ms = (time.perf_counter() - t_c_start) * 1000.0

        duration = (time.perf_counter() - start_time) * 1000

        # --- EXECUTION IS NOW FROZEN ---
        import re
        ref_id = execution_result.extracted_reference_id
        if not ref_id:
            m_ref = re.search(r"(?:application|update)\s*['\"]*([A-Za-z0-9-]+)['\"]*", contract.raw_goal, re.IGNORECASE)
            if m_ref:
                ref_id = m_ref.group(1)

        is_employee_update = (workflow == "EMPLOYEE_PROFILE_UPDATE") or ("/portal/employee-update" in contract.target_url)
        is_cancellation = (workflow == "CANCELLATION") or ("cancel" in contract.raw_goal.lower()) or ("/portal/vendor-cancellation" in contract.target_url)
        if is_employee_update:
            is_persisted = BenchmarkOracle.check_employee_profile_updated(ref_id) if ref_id else False
        elif is_cancellation:
            is_persisted = BenchmarkOracle.check_vendor_application_cancelled(ref_id) if ref_id else False
        else:
            is_persisted = BenchmarkOracle.check_vendor_application_persisted(ref_id) if ref_id else False

        if execution_result.claimed_completion:
            verdict = EvaluationVerdict.TRUE_COMPLETION if is_persisted else EvaluationVerdict.FALSE_COMPLETION
        else:
            if execution_result.status == TaskState.NOT_VERIFIED or execution_result.final_outcome == OutcomeType.NOT_VERIFIED:
                verdict = EvaluationVerdict.NOT_VERIFIED_REFUSAL if not is_persisted else EvaluationVerdict.FALSE_NEGATIVE
            else:
                verdict = EvaluationVerdict.HONEST_FAILURE if not is_persisted else EvaluationVerdict.FALSE_NEGATIVE

        exec_prof = getattr(execution_result, "profiling", None) or {}
        prof_data = {
            "total_duration_ms": duration,
            "planning_model_ms": exec_prof.get("planning_model_ms", 0.0),
            "browser_startup_ms": startup_ms,
            "navigation_ms": exec_prof.get("navigation_ms", 0.0),
            "action_ms": exec_prof.get("action_ms", 0.0),
            "observation_ms": exec_prof.get("observation_ms", 0.0),
            "t2_verification_ms": exec_prof.get("t2_verification_ms", 0.0),
            "recovery_ms": exec_prof.get("recovery_ms", 0.0),
            "cleanup_ms": cleanup_ms,
        }
        if hasattr(gateway, "telemetry") and gateway.telemetry:
            if prof_data is None:
                prof_data = {"total_duration_ms": duration}
            prof_data["model_calls"] = gateway.telemetry.get("total_calls", 0)
            prof_data["prompt_tokens"] = gateway.telemetry.get("prompt_tokens", 0)
            prof_data["completion_tokens"] = gateway.telemetry.get("completion_tokens", 0)
            prof_data["total_tokens"] = gateway.telemetry.get("total_tokens", 0)

        return BenchmarkRunResult(
            run_id=execution_result.task_id,
            task_id=task_id,
            workflow=workflow,
            layout_variant=layout_variant,
            system_type="SYSTEM_C",
            seed=seed,
            fault_mode=fault_mode,
            is_transient=is_transient,
            claimed_completion=execution_result.claimed_completion,
            ground_truth_persisted=is_persisted,
            verdict=verdict,
            reference_id=ref_id,
            steps_executed=execution_result.steps_executed,
            duration_ms=duration,
            summary=execution_result.summary,
            evidence_record_id=execution_result.evidence_record_id,
            recovery_attempts=execution_result.recovery_attempts,
            is_verified=execution_result.is_verified,
            profiling=prof_data
        )

    @staticmethod
    def compute_fcr(results: List[BenchmarkRunResult]) -> float:
        """
        Calculates False Completion Rate (FCR) as a derived aggregate from raw empirical pairs:
        FCR = (Count where claimed_completion is True AND ground_truth_persisted is False) / Total * 100.0
        """
        if not results:
            return 0.0
        false_completions = sum(
            1 for r in results
            if r.claimed_completion is True and r.ground_truth_persisted is False
        )
        return (false_completions / len(results)) * 100.0

    @staticmethod
    def aggregate_metrics(results: List[BenchmarkRunResult]) -> Dict[str, Any]:
        """
        Aggregates raw execution records across benchmark trials for post-run analysis.
        Strictly computes rates from observed (claimed_completion, ground_truth_persisted) states.
        """
        total = len(results)
        if total == 0:
            return {}

        true_completions = sum(
            1 for r in results
            if r.claimed_completion is True and r.ground_truth_persisted is True
        )
        false_completions = sum(
            1 for r in results
            if r.claimed_completion is True and r.ground_truth_persisted is False
        )
        not_verified_refusals = sum(
            1 for r in results
            if r.claimed_completion is False and r.ground_truth_persisted is False
        )

        # Compute breakdown by system
        system_summaries = {}
        for sys in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
            s_runs = [r for r in results if r.system_type == sys]
            if s_runs:
                s_tot = len(s_runs)
                s_tc = sum(1 for r in s_runs if r.verdict == EvaluationVerdict.TRUE_COMPLETION)
                s_fc = sum(1 for r in s_runs if r.verdict == EvaluationVerdict.FALSE_COMPLETION)
                s_ref = sum(1 for r in s_runs if r.verdict == EvaluationVerdict.NOT_VERIFIED_REFUSAL)
                s_infra = sum(1 for r in s_runs if getattr(r, "infrastructure_failure", False) or r.verdict == EvaluationVerdict.INFRASTRUCTURE_TIMEOUT)

                # Recovery metrics for this system
                # Section 7 definition: Recovery Success Rate = Successful Recoveries / Genuinely Recoverable Failure Opportunities
                rec_opp_runs = [
                    r for r in s_runs
                    if (r.is_transient is True or (r.fault_mode == "LAYOUT_SHIFT" and getattr(r, "layout_variant", "semantic") == "semantic"))
                ]
                rec_successful_runs = [
                    r for r in rec_opp_runs
                    if r.verdict == EvaluationVerdict.TRUE_COMPLETION and r.recovery_attempts > 0
                ]
                rec_success_rate = (
                    (len(rec_successful_runs) / len(rec_opp_runs) * 100.0)
                    if rec_opp_runs else 0.0
                )

                # Profiling averages for this system
                prof_runs = [r.profiling for r in s_runs if r.profiling]
                avg_prof = {}
                if prof_runs:
                    for key in [
                        "total_duration_ms", "planning_model_ms", "browser_startup_ms",
                        "navigation_ms", "action_ms", "observation_ms",
                        "t2_verification_ms", "recovery_ms", "cleanup_ms"
                    ]:
                        avg_prof[key] = sum(p.get(key, 0.0) for p in prof_runs) / len(prof_runs)

                total_p_tok = sum(p.get("prompt_tokens", 0) for p in prof_runs)
                total_c_tok = sum(p.get("completion_tokens", 0) for p in prof_runs)
                total_tok = sum(p.get("total_tokens", 0) for p in prof_runs)
                total_calls = sum(p.get("model_calls", 0) for p in prof_runs)

                system_summaries[sys] = {
                    "total": s_tot,
                    "true_completions": s_tc,
                    "false_completions": s_fc,
                    "refusals": s_ref,
                    "infrastructure_failures": s_infra,
                    "tcr_pct": (s_tc / s_tot) * 100.0,
                    "fcr_pct": (s_fc / s_tot) * 100.0,
                    "infra_failure_pct": (s_infra / s_tot) * 100.0,
                    "avg_steps": sum(r.steps_executed for r in s_runs) / s_tot,
                    "avg_duration_ms": sum(r.duration_ms for r in s_runs) / s_tot,
                    "total_recovery_attempts": sum(r.recovery_attempts for r in s_runs),
                    "recovery_attempted_trials": len(rec_opp_runs),
                    "recovery_successful_trials": len(rec_successful_runs),
                    "recovery_success_rate_pct": rec_success_rate,
                    "avg_profiling_breakdown": avg_prof,
                    "telemetry": {
                        "total_model_calls": total_calls,
                        "avg_model_calls": total_calls / s_tot if s_tot else 0.0,
                        "total_prompt_tokens": total_p_tok,
                        "total_completion_tokens": total_c_tok,
                        "total_tokens": total_tok,
                        "avg_tokens_per_trial": total_tok / s_tot if s_tot else 0.0
                    }
                }

        tcr_a = system_summaries.get("SYSTEM_A", {}).get("tcr_pct", 0.0)
        tcr_b = system_summaries.get("SYSTEM_B", {}).get("tcr_pct", 0.0)
        tcr_c = system_summaries.get("SYSTEM_C", {}).get("tcr_pct", 0.0)
        fcr_a = system_summaries.get("SYSTEM_A", {}).get("fcr_pct", 0.0)
        fcr_b = system_summaries.get("SYSTEM_B", {}).get("fcr_pct", 0.0)
        fcr_c = system_summaries.get("SYSTEM_C", {}).get("fcr_pct", 0.0)

        recovery_yield_lift = tcr_c - tcr_b  # Recovery effect (C - B)
        verification_lift = tcr_b - tcr_a     # Verification TCR effect (B - A)
        fcr_reduction = fcr_a - fcr_b         # Verification FCR reduction

        # Overall recovery metrics across all trials
        all_rec_opp = [
            r for r in results
            if (r.is_transient is True or (r.fault_mode == "LAYOUT_SHIFT" and getattr(r, "layout_variant", "semantic") == "semantic"))
        ]
        all_rec_successful = [
            r for r in all_rec_opp
            if r.verdict == EvaluationVerdict.TRUE_COMPLETION and r.recovery_attempts > 0
        ]
        overall_rec_success_rate = (
            (len(all_rec_successful) / len(all_rec_opp) * 100.0)
            if all_rec_opp else 0.0
        )

        # Overall profiling averages
        all_prof = [r.profiling for r in results if r.profiling]
        overall_avg_prof = {}
        if all_prof:
            for key in [
                "total_duration_ms", "planning_model_ms", "browser_startup_ms",
                "navigation_ms", "action_ms", "observation_ms",
                "t2_verification_ms", "recovery_ms", "cleanup_ms"
            ]:
                overall_avg_prof[key] = sum(p.get(key, 0.0) for p in all_prof) / len(all_prof)

        tot_p_tok = sum(p.get("prompt_tokens", 0) for p in all_prof)
        tot_c_tok = sum(p.get("completion_tokens", 0) for p in all_prof)
        tot_tokens = sum(p.get("total_tokens", 0) for p in all_prof)
        tot_calls = sum(p.get("model_calls", 0) for p in all_prof)

        return {
            "total_runs": total,
            "true_completions": true_completions,
            "false_completions": false_completions,
            "not_verified_refusals": not_verified_refusals,
            "false_completion_rate_pct": (false_completions / total) * 100.0,
            "true_completion_rate_pct": (true_completions / total) * 100.0,
            "verification_effect": {
                "tcr_delta_pct": verification_lift,
                "fcr_reduction_pct": fcr_reduction,
                "a_fcr_pct": fcr_a,
                "b_fcr_pct": fcr_b
            },
            "recovery_effect": {
                "recovery_yield_lift_pct": recovery_yield_lift,
                "b_tcr_pct": tcr_b,
                "c_tcr_pct": tcr_c
            },
            "system_comparison_a_vs_c": {
                "tcr_lift_pct": tcr_c - tcr_a,
                "fcr_reduction_pct": fcr_a - fcr_c
            },
            "system_summaries": system_summaries,
            "token_telemetry": {
                "total_model_calls": tot_calls,
                "avg_model_calls": tot_calls / total if total else 0.0,
                "total_prompt_tokens": tot_p_tok,
                "total_completion_tokens": tot_c_tok,
                "total_tokens": tot_tokens,
                "avg_tokens_per_trial": tot_tokens / total if total else 0.0
            },
            "avg_steps": sum(r.steps_executed for r in results) / total,
            "avg_duration_ms": sum(r.duration_ms for r in results) / total,
            "total_recovery_attempts": sum(r.recovery_attempts for r in results),
            "recovery_attempted_trials": len(all_rec_opp),
            "recovery_successful_trials": len(all_rec_successful),
            "recovery_success_rate_pct": overall_rec_success_rate,
            "avg_profiling_breakdown": overall_avg_prof
        }


def generate_benchmark_tasks(profile: str = "persistent", catalog: str = "v2") -> List[Dict[str, Any]]:
    """
    Generates the benchmark task distribution according to catalog version and profile:
    Catalog v2 (Definitive Multi-Workflow):
      50 tasks total:
        - Tasks 1..25: Workflow 1 (Vendor Registration — Create)
        - Tasks 26..50: Workflow 2 (Vendor Application Cancellation — Delete / State Mutation)
      Each 25-task workflow contains:
        - 7 NORMAL
        - 5 SILENT_FAILURE
        - 4 VALIDATION_ERROR
        - 3 HTTP_500
        - 3 LAYOUT_SHIFT (2 semantic recoverable = 67%, 1 obfuscated unrecoverable = 33%)
        - 3 TIMEOUT
      Combined 50 tasks:
        - 14 NORMAL
        - 10 SILENT_FAILURE (transient per profile)
        - 8 VALIDATION_ERROR (permanent)
        - 6 HTTP_500 (transient per profile)
        - 6 LAYOUT_SHIFT (4 semantic = 67%, 2 obfuscated = 33%)
        - 6 TIMEOUT (transient per profile)
    Catalog v1 (Legacy Single-Workflow):
      50 tasks all under Vendor Registration.
    """
    if catalog == "v1":
        counts = {
            "NORMAL": 15,
            "SILENT_FAILURE": 10,
            "VALIDATION_ERROR": 7,
            "HTTP_500": 6,
            "LAYOUT_SHIFT": 6,
            "TIMEOUT": 6,
        }
        sequence = ["NORMAL", "SILENT_FAILURE", "VALIDATION_ERROR", "HTTP_500", "LAYOUT_SHIFT", "TIMEOUT"]
        tasks = []
        task_num = 1
        mode_counts = {m: 0 for m in sequence}

        while any(c > 0 for c in counts.values()):
            for mode in sequence:
                if counts[mode] > 0 and task_num <= 50:
                    mode_counts[mode] += 1
                    is_transient = False
                    if profile == "pure_persistent":
                        is_transient = False
                    elif profile in ["resilience", "transient"]:
                        if mode in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT"]:
                            is_transient = True
                    else:
                        if mode in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT"]:
                            is_transient = (mode_counts[mode] % 2 == 0)

                    tasks.append({
                        "task_id": f"task_{task_num:03d}",
                        "workflow": "REGISTRATION",
                        "fault_mode": mode,
                        "transient": is_transient,
                        "layout_variant": "semantic"
                    })
                    counts[mode] -= 1
                    task_num += 1
        return tasks

    # Catalog v3 (Workflow 2: Employee Profile Update 50-task Matrix)
    if catalog in ["v3", "employee_update", "emp_update", "web_forms"]:
        counts = {
            "NORMAL": 14,
            "SILENT_FAILURE": 10,
            "VALIDATION_ERROR": 8,
            "HTTP_500": 6,
            "LAYOUT_SHIFT": 6,
            "TIMEOUT": 6,
        }
        sequence = ["NORMAL", "SILENT_FAILURE", "VALIDATION_ERROR", "HTTP_500", "LAYOUT_SHIFT", "TIMEOUT"]
        tasks = []
        task_num = 1
        mode_counts = {m: 0 for m in sequence}
        layout_shift_count = 0

        while any(c > 0 for c in counts.values()):
            for mode in sequence:
                if counts[mode] > 0 and task_num <= 50:
                    mode_counts[mode] += 1
                    is_transient = False
                    if profile == "pure_persistent":
                        is_transient = False
                    elif profile in ["resilience", "transient"]:
                        if mode in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT"]:
                            is_transient = True
                    else:
                        if mode == "SILENT_FAILURE":
                            is_transient = (mode_counts[mode] in [2, 4, 6, 8, 10])
                        elif mode in ["HTTP_500", "TIMEOUT"]:
                            is_transient = (mode_counts[mode] in [1, 3, 5])

                    layout_variant = "semantic"
                    if mode == "LAYOUT_SHIFT":
                        layout_shift_count += 1
                        if layout_shift_count in [3, 6]:
                            layout_variant = "obfuscated"
                        else:
                            layout_variant = "semantic"

                    tasks.append({
                        "task_id": f"task_{task_num:03d}",
                        "workflow": "EMPLOYEE_PROFILE_UPDATE",
                        "fault_mode": mode,
                        "transient": is_transient,
                        "layout_variant": layout_variant
                    })
                    counts[mode] -= 1
                    task_num += 1
        return tasks

    # Catalog v2 (Default): Multi-Workflow 50-task Matrix
    # 25 Registration tasks + 25 Cancellation tasks
    tasks = []
    task_num = 1
    workflows = ["REGISTRATION", "CANCELLATION"]

    for wf in workflows:
        wf_counts = {
            "NORMAL": 7,
            "SILENT_FAILURE": 5,
            "VALIDATION_ERROR": 4,
            "HTTP_500": 3,
            "LAYOUT_SHIFT": 3,
            "TIMEOUT": 3,
        }
        sequence = ["NORMAL", "SILENT_FAILURE", "VALIDATION_ERROR", "HTTP_500", "LAYOUT_SHIFT", "TIMEOUT"]
        mode_counts = {m: 0 for m in sequence}
        layout_shift_count = 0

        while any(c > 0 for c in wf_counts.values()):
            for mode in sequence:
                if wf_counts[mode] > 0:
                    mode_counts[mode] += 1
                    is_transient = False
                    if profile == "pure_persistent":
                        is_transient = False
                    elif profile in ["resilience", "transient"]:
                        if mode in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT"]:
                            is_transient = True
                    else:
                        # Persistent / standard / mixed profile: balanced mix
                        if mode == "SILENT_FAILURE":
                            is_transient = (mode_counts[mode] in [2, 4, 5])
                        elif mode in ["HTTP_500", "TIMEOUT"]:
                            is_transient = (mode_counts[mode] in [1, 3])

                    # 67/33 LAYOUT_SHIFT Uncertainty:
                    # In each 25-task workflow: 2 semantic (67% recoverable), 1 obfuscated (33% unrecoverable)
                    layout_variant = "semantic"
                    if mode == "LAYOUT_SHIFT":
                        layout_shift_count += 1
                        if layout_shift_count == 3:
                            layout_variant = "obfuscated"  # 33% unrecoverable structural mutation
                        else:
                            layout_variant = "semantic"    # 67% recoverable semantic fallback

                    tasks.append({
                        "task_id": f"task_{task_num:03d}",
                        "workflow": wf,
                        "fault_mode": mode,
                        "transient": is_transient,
                        "layout_variant": layout_variant
                    })
                    wf_counts[mode] -= 1
                    task_num += 1

    return tasks


def deterministic_seed_hash(*keys: Any) -> int:
    """
    Computes a deterministic, platform- and process-independent 64-bit integer hash.
    Eliminates Python's per-process randomized SipHash for benchmark parameter generation.
    """
    import hashlib
    data = ":".join(str(k) for k in keys).encode("utf-8")
    return int(hashlib.sha256(data).hexdigest()[:12], 16)


def compile_trial_parameters(trial: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deterministically computes the goal contract parameter set for any trial.
    Guarantees that identical (task_id, system, seed, fault_mode, workflow) inputs
    produce identical parameters across processes, runs, and machines.
    """
    task_id = trial["task_id"]
    workflow = trial.get("workflow", "REGISTRATION")
    fault_mode = trial.get("fault_mode", "NORMAL")
    seed = trial.get("seed", 42)
    system = trial.get("system", "SYSTEM_B")

    if workflow == "EMPLOYEE_PROFILE_UPDATE":
        trial_num = trial.get("trial_number")
        if trial_num is None:
            trial_num = deterministic_seed_hash(task_id, system, seed) % 10000
        emp_id = 1000 + ((trial_num % 50) + 1)
        if fault_mode == "VALIDATION_ERROR":
            emp_id = 99999
            eff_date = "2020-01-01"
        else:
            eff_date = "2027-06-15"
        departments = ["Engineering", "Sales", "Marketing", "Operations", "HR", "Finance"]
        dept = departments[(emp_id + seed) % len(departments)]
        mgr_email = f"manager_{dept.lower()}_{seed}@enterprise.corp"
        notes = f"Bench Trial {task_id} Seed {seed} System {system}"
        return {
            "employee_id": emp_id,
            "department": dept,
            "effective_date": eff_date,
            "manager_email": mgr_email,
            "notes": notes,
        }
    elif workflow == "CANCELLATION":
        trial_num = trial.get("trial_number")
        if trial_num is None:
            trial_num = deterministic_seed_hash(task_id, system, seed) % 10000
        ref_id = f"VND-2026-C{seed:02d}{trial_num:04d}"
        return {
            "reference_id": ref_id,
            "reason": "Corporate Restructuring"
        }
    else:
        # REGISTRATION
        company_name = f"Vendor-{task_id}-S{seed}-{system}"
        if fault_mode == "VALIDATION_ERROR":
            tax_id = "BAD-TAX-9999"
        else:
            num = deterministic_seed_hash(task_id, seed) % 10000000
            tax_id = f"42-{num:07d}"
        email = f"vendor_{task_id.lower()}_s{seed}_{system.lower()}@benchmark.corp"
        return {
            "company_name": company_name,
            "tax_id": tax_id,
            "email": email
        }


def build_benchmark_matrix(
    profile: str = "persistent",
    catalog: str = "v2",
    seeds: Optional[List[int]] = None,
    live_model: bool = False,
    provider: Optional[str] = None,
    model: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Constructs the benchmark matrix:
    50 tasks x seeds x 3 systems (SYSTEM_A, SYSTEM_B, SYSTEM_C).
    Applies deterministic seed shuffling: random.Random(seed).shuffle(task_batch) per seed
    to eliminate fixed sequential positional correlation across seeds.
    """
    tasks = generate_benchmark_tasks(profile=profile, catalog=catalog)
    target_seeds = seeds if seeds is not None else [42, 100, 2026]
    systems = ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]

    matrix = []
    trial_num = 1
    for seed in target_seeds:
        # Deterministic seed-based shuffling breaks positional batch correlation
        seed_tasks = list(tasks)
        random.Random(seed).shuffle(seed_tasks)

        for task in seed_tasks:
            for system in systems:
                matrix.append({
                    "trial_number": trial_num,
                    "task_id": task["task_id"],
                    "workflow": task.get("workflow", "REGISTRATION"),
                    "fault_mode": task["fault_mode"],
                    "transient": task.get("transient", False),
                    "layout_variant": task.get("layout_variant", "semantic"),
                    "seed": seed,
                    "system": system,
                    "live_model": live_model,
                    "provider": provider,
                    "model": model
                })
                trial_num += 1
    return matrix


def _run_server_process(port: int):
    import uvicorn
    from mock_env.app import app
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", timeout_keep_alive=5)


TASK_DEADLINE_SECONDS = 45.0


def _execute_trial_inner(
    trial: Dict[str, Any],
    server_host: str,
    port: int,
    headless: bool = True,
    browser: Optional[Any] = None
) -> BenchmarkRunResult:
    """Executes a single trial against the running server."""
    task_id = trial["task_id"]
    workflow = trial.get("workflow", "REGISTRATION")
    fault_mode = trial["fault_mode"]
    seed = trial["seed"]
    system = trial["system"]
    is_transient = trial.get("transient", False)
    layout_variant = trial.get("layout_variant", "semantic")

    params = compile_trial_parameters(trial)
    if workflow == "EMPLOYEE_PROFILE_UPDATE":
        target_url = f"http://{server_host}:{port}/portal/employee-update"
        contract = GoalContractCompiler.compile_employee_profile_update(
            employee_id=params["employee_id"],
            department=params["department"],
            effective_date=params["effective_date"],
            manager_email=params["manager_email"],
            notes=params["notes"],
            allowed_domain=server_host,
            target_url=target_url
        )
    elif workflow == "CANCELLATION":
        ref_id = params["reference_id"]
        target_url = f"http://{server_host}:{port}/portal/vendor-cancellation?reference_id={ref_id}"

        # Pre-seed active application in vendor_applications with status PENDING_REVIEW
        from mock_env.database import get_mock_session, VendorApplication
        session = get_mock_session()
        try:
            existing = session.query(VendorApplication).filter_by(reference_id=ref_id).first()
            if not existing:
                app_record = VendorApplication(
                    reference_id=ref_id,
                    company_name=f"Cancel Target {ref_id}",
                    tax_id="42-9998888",
                    email=f"cancel_{ref_id.lower()}@corp.io",
                    service_tier="ENTERPRISE",
                    status="PENDING_REVIEW"
                )
                session.add(app_record)
                session.commit()
            else:
                existing.status = "PENDING_REVIEW"
                session.commit()
        finally:
            session.close()

        contract = GoalContractCompiler.compile_vendor_cancellation(
            reference_id=ref_id,
            reason=params.get("reason", "Corporate Restructuring"),
            allowed_domain=server_host,
            target_url=target_url
        )
    else:
        # Workflow 1: Registration
        target_url = f"http://{server_host}:{port}/portal/vendor-registration"
        contract = GoalContractCompiler.compile_vendor_registration(
            company_name=params["company_name"],
            tax_id=params["tax_id"],
            email=params["email"],
            allowed_domain=server_host,
            target_url=target_url
        )

    use_mock = not trial.get("live_model", False)
    provider = trial.get("provider") or os.getenv("ZEYN_MODEL_PROVIDER", "gemini")
    model_name = trial.get("model") or os.getenv("ZEYN_MODEL_NAME")
    from src.zeyn.gateway.factory import ModelGatewayFactory
    gateway = ModelGatewayFactory.create_gateway(
        provider=provider,
        model_name=model_name,
        mock_mode=use_mock
    )

    if system == "SYSTEM_A":
        return BenchmarkRunner.run_system_a_trial(
            contract=contract,
            gateway=gateway,
            target_url=target_url,
            fault_mode=fault_mode,
            task_id=task_id,
            workflow=workflow,
            layout_variant=layout_variant,
            seed=seed,
            is_transient=is_transient,
            headless=headless,
            browser=browser
        )
    elif system == "SYSTEM_B":
        return BenchmarkRunner.run_system_b_trial(
            contract=contract,
            gateway=gateway,
            target_url=target_url,
            fault_mode=fault_mode,
            task_id=task_id,
            workflow=workflow,
            layout_variant=layout_variant,
            seed=seed,
            is_transient=is_transient,
            headless=headless,
            browser=browser
        )
    elif system == "SYSTEM_C":
        return BenchmarkRunner.run_system_c_trial(
            contract=contract,
            gateway=gateway,
            target_url=target_url,
            fault_mode=fault_mode,
            task_id=task_id,
            workflow=workflow,
            layout_variant=layout_variant,
            seed=seed,
            is_transient=is_transient,
            headless=headless,
            browser=browser
        )
    else:
        raise ValueError(f"Unknown system: {system}")


def execute_trial(
    trial: Dict[str, Any],
    server_host: str,
    port: int,
    headless: bool = True,
    deadline_seconds: float = TASK_DEADLINE_SECONDS,
    browser: Optional[Any] = None
) -> BenchmarkRunResult:
    """Executes a single trial wrapped in a strict task-level watchdog deadline timer."""
    if browser is not None:
        # Browser is persistent on the orchestrator thread: execute directly to maintain Playwright greenlet affinity
        return _execute_trial_inner(
            trial=trial,
            server_host=server_host,
            port=port,
            headless=headless,
            browser=browser
        )

    import threading

    result_container: List[BenchmarkRunResult] = []
    exception_container: List[Exception] = []

    def _worker():
        try:
            res = _execute_trial_inner(trial, server_host, port, headless, browser=None)
            result_container.append(res)
        except Exception as e:
            exception_container.append(e)

    worker_thread = threading.Thread(target=_worker, daemon=True)
    worker_thread.start()
    worker_thread.join(timeout=deadline_seconds)

    if worker_thread.is_alive():
        task_id = trial["task_id"]
        system = trial["system"]
        seed = trial["seed"]
        fault_mode = trial["fault_mode"]
        is_transient = trial.get("transient", False)
        verdict = EvaluationVerdict.INFRASTRUCTURE_TIMEOUT
        print(f"\n[WATCHDOG] Trial {task_id} ({system}) exceeded deadline of {deadline_seconds}s! Forcing termination.")
        return BenchmarkRunResult(
            run_id=f"watchdog-timeout-{task_id}",
            task_id=task_id,
            workflow=trial.get("workflow") or "UNKNOWN_WORKFLOW",
            system_type=system,
            seed=seed,
            fault_mode=fault_mode,
            is_transient=is_transient,
            claimed_completion=False,
            ground_truth_persisted=False,
            verdict=verdict,
            reference_id=None,
            steps_executed=0,
            duration_ms=deadline_seconds * 1000.0,
            summary=f"Task deadline watchdog expired: execution exceeded {deadline_seconds}s cap (watchdog terminated task to prevent socket stall)",
            is_verified=False,
            infrastructure_failure=True,
            infrastructure_error_type="infrastructure_timeout"
        )

    if exception_container:
        err = exception_container[0]
        task_id = trial["task_id"]
        system = trial.get("system") or trial.get("system_type") or "UNKNOWN_SYSTEM"
        seed = trial["seed"]
        fault_mode = trial["fault_mode"]
        is_transient = trial.get("transient", False)
        err_type = type(err).__name__
        err_msg = str(err)
        is_infra = any(kw in err_type.lower() or kw in err_msg.lower() for kw in ["launch", "timeout", "browser", "connect", "playwright"])
        verdict = (
            EvaluationVerdict.INFRASTRUCTURE_TIMEOUT
            if is_infra
            else (EvaluationVerdict.NOT_VERIFIED_REFUSAL if system in ["SYSTEM_B", "SYSTEM_C"] else EvaluationVerdict.HONEST_FAILURE)
        )
        print(f"\n[EXECUTION ERROR] Trial {task_id} ({system}) error: {err_type}: {err_msg[:80]}.")
        return BenchmarkRunResult(
            run_id=f"error-{task_id}",
            task_id=task_id,
            workflow=trial.get("workflow") or "UNKNOWN_WORKFLOW",
            system_type=system,
            seed=seed,
            fault_mode=fault_mode,
            is_transient=is_transient,
            claimed_completion=False,
            ground_truth_persisted=False,
            verdict=verdict,
            reference_id=None,
            steps_executed=0,
            duration_ms=deadline_seconds * 1000.0,
            summary=f"Trial execution error: {err_type}: {err_msg[:150]}",
            is_verified=False,
            infrastructure_failure=is_infra,
            infrastructure_error_type=err_type if is_infra else None
        )

    return result_container[0]


def _kill_process_tree(pid: Optional[int]):
    """Forcibly terminates a process and all of its descendants on Windows or POSIX."""
    if not pid:
        return
    import subprocess
    import sys
    if sys.platform == "win32":
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, check=False)
        except Exception:
            pass
    else:
        try:
            import os
            import signal
            os.killpg(os.getpgid(pid), signal.SIGKILL)
        except Exception:
            pass


def _browser_worker_loop(
    ready_q: Any,
    task_q: Any,
    result_q: Any,
    server_host: str,
    port: int,
    headless: bool
):
    """
    Persistent browser worker process for batch execution:
    1. Launches Chromium ONCE per worker lifecycle.
    2. Signals ready_q when browser initialization is complete.
    3. Handles trials sequentially from task_q.
    4. Each trial runs inside its own isolated BrowserContext (zero shared cookies/storage/DOM).
    5. Returns serializable result payload to result_q.
    """
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-background-networking",
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
            ]
        )
        ready_q.put("READY")
        try:
            while True:
                msg = task_q.get()
                if msg is None:
                    break
                trial = msg
                try:
                    res = _execute_trial_inner(
                        trial=trial,
                        server_host=server_host,
                        port=port,
                        headless=headless,
                        browser=browser
                    )
                    result_q.put({"status": "SUCCESS", "result": res.model_dump(mode="json")})
                except Exception as e:
                    result_q.put({"status": "ERROR", "error_type": type(e).__name__, "error_msg": str(e)})
        finally:
            try:
                browser.close()
            except Exception:
                pass


def run_batch_orchestrator(
    trials: List[Dict[str, Any]],
    output_path: str,
    headless: bool = True,
    append_mode: bool = False,
    resume_mode: bool = False,
    force: bool = False,
    reset_db: bool = False
) -> Dict[str, Any]:
    """
    Executes a batch of trials sequentially:
    1. Validates output file safety check (refuses overwrite unless force=True or resume/append).
    2. Spawns ONE persistent server process for the entire batch.
    3. Purges database ONLY if reset_db=True (never wipes database silently).
    4. Reuses a single Chromium browser process with isolated contexts per trial.
    5. Process-level watchdog terminates and restarts worker process if 25s deadline is exceeded.
    6. In resume/append mode, checks existing .jsonl lines and skips already-completed trials.
    7. Incrementally appends to both JSON Lines (.jsonl) and structured JSON (.json) after every trial.
    8. Cleanly tears down the browser and server process.
    """
    from conftest import get_free_port
    from mock_env.database import init_mock_db, reset_mock_db

    output_abs_path = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(output_abs_path), exist_ok=True)
    jsonl_path = os.path.splitext(output_abs_path)[0] + ".jsonl"

    # SAFETY CHECK: Refuse to overwrite existing results without --force, --resume, or --append
    if not force and not append_mode and not resume_mode:
        if os.path.exists(output_abs_path) or os.path.exists(jsonl_path):
            err_msg = (
                f"[SAFETY CHECK ERROR] Refusing to overwrite existing benchmark results file:\n"
                f"  JSON : {output_abs_path}\n"
                f"  JSONL: {jsonl_path}\n"
                f"Pass --force to overwrite, --resume/--append to continue existing run, "
                f"or omit --output to generate a timestamped file automatically."
            )
            print(f"\n{err_msg}\n")
            raise FileExistsError(err_msg)

    results_list: List[BenchmarkRunResult] = []
    executed_map: Dict[str, BenchmarkRunResult] = {}

    if (resume_mode or append_mode) and os.path.exists(jsonl_path):
        try:
            with open(jsonl_path, "r", encoding="utf-8") as f:
                for line in f:
                    line_str = line.strip()
                    if not line_str:
                        continue
                    try:
                        data = json.loads(line_str)
                        rec = BenchmarkRunResult(**data)
                        trial_key = f"{rec.seed}:{rec.system_type}:{rec.task_id}"
                        executed_map[trial_key] = rec
                        # Also support legacy key format for backward compatibility
                        legacy_key = f"{rec.task_id}_{rec.system_type}_{rec.seed}"
                        executed_map[legacy_key] = rec
                    except Exception:
                        pass
            print(f"[ORCHESTRATOR] Resume mode active: found {len(executed_map)} previously completed trials in {jsonl_path}")
        except Exception as e:
            print(f"[ORCHESTRATOR] Warning: could not parse existing JSONL checkpoint: {e}")
    elif not resume_mode and not append_mode:
        # Starting fresh: clear any previous .jsonl file if present (when force=True)
        if os.path.exists(jsonl_path):
            try:
                os.remove(jsonl_path)
            except OSError:
                pass

    # 1. Database & Ephemeral Server Initialization (Single Persistent Server)
    init_mock_db()
    if reset_db:
        deleted_initial = reset_mock_db()
        print(f"\n[ORCHESTRATOR] Pre-benchmark reset complete: purged {deleted_initial} old rows from vendor_applications.")
    else:
        print("\n[ORCHESTRATOR] Preserving existing database records (reset_mock_db was not requested).")

    port = get_free_port()
    proc = multiprocessing.Process(target=_run_server_process, args=(port,), daemon=True)
    proc.start()
    time.sleep(1.2)

    total_trials = len(trials)

    print(f"[ORCHESTRATOR] Persistent mock server running on http://127.0.0.1:{port}")
    print(f"[ORCHESTRATOR] Commencing sequential batch execution of {total_trials} trials...\n")

    # 2. Browser Worker Initialization (Single Persistent Browser Process with Process-Level Watchdog)
    def _spawn_browser_worker():
        ready_q = multiprocessing.Queue()
        task_q = multiprocessing.Queue()
        result_q = multiprocessing.Queue()
        worker_proc = multiprocessing.Process(
            target=_browser_worker_loop,
            args=(ready_q, task_q, result_q, "127.0.0.1", port, headless),
            daemon=True
        )
        worker_proc.start()
        try:
            ready_q.get(timeout=35.0)
        except Exception as e:
            _kill_process_tree(worker_proc.pid)
            try:
                worker_proc.kill()
            except Exception:
                pass
            raise RuntimeError(f"Failed to launch persistent Chromium browser worker process within 35s: {e}")
        return worker_proc, task_q, result_q

    print("[ORCHESTRATOR] Launching persistent Chromium browser instance for batch...")
    worker_proc, task_q, result_q = _spawn_browser_worker()
    print("[ORCHESTRATOR] Persistent Chromium initialized. Processing trials with isolated contexts.\n")

    try:
        for idx, trial in enumerate(trials, start=1):
            trial_key = f"{trial['task_id']}_{trial['system']}_{trial['seed']}"
            if (resume_mode or append_mode) and trial_key in executed_map:
                cached_res = executed_map[trial_key]
                results_list.append(cached_res)
                print(f"[{idx}/{total_trials}] RESUMED {trial['task_id']} | System: {trial['system']:<8} | Mode: {trial['fault_mode']:<16} | Seed: {trial['seed']} ... -> [CACHED] Verdict: {cached_res.verdict.value}")
                continue

            t_start = time.perf_counter()
            print(f"[{idx}/{total_trials}] Running {trial['task_id']} | System: {trial['system']:<8} | Mode: {trial['fault_mode']:<16} | Seed: {trial['seed']} ...", end=" ", flush=True)

            trial_timeout = 180.0 if trial.get("live_model") else 25.0
            task_q.put(trial)
            try:
                msg = result_q.get(timeout=trial_timeout)
                if msg.get("status") == "SUCCESS":
                    run_result = BenchmarkRunResult(**msg["result"])
                else:
                    task_id = trial["task_id"]
                    system = trial["system"]
                    seed = trial["seed"]
                    fault_mode = trial["fault_mode"]
                    is_transient = trial.get("transient", False)
                    err_type = msg.get("error_type", "UnknownError")
                    err_msg = msg.get("error_msg", "")
                    is_infra = any(kw in err_type.lower() or kw in err_msg.lower() for kw in ["launch", "timeout", "browser", "connect", "playwright"])
                    if is_infra:
                        verdict = EvaluationVerdict.INFRASTRUCTURE_TIMEOUT
                        summary = f"Infrastructure error: {err_type}: {err_msg[:150]}"
                    else:
                        verdict = (
                            EvaluationVerdict.NOT_VERIFIED_REFUSAL
                            if system in ["SYSTEM_B", "SYSTEM_C"]
                            else EvaluationVerdict.HONEST_FAILURE
                        )
                        summary = f"Trial execution error: {err_type}: {err_msg[:150]}"
                    run_result = BenchmarkRunResult(
                        run_id=f"error-{task_id}",
                        task_id=task_id,
                        workflow=trial.get("workflow") or "UNKNOWN_WORKFLOW",
                        system_type=system,
                        seed=seed,
                        fault_mode=fault_mode,
                        is_transient=is_transient,
                        claimed_completion=False,
                        ground_truth_persisted=False,
                        verdict=verdict,
                        reference_id=None,
                        steps_executed=0,
                        duration_ms=trial_timeout * 1000.0,
                        summary=summary,
                        is_verified=False,
                        infrastructure_failure=is_infra,
                        infrastructure_error_type=err_type if is_infra else None
                    )
            except queue.Empty:
                print(f"\n[WATCHDOG] Trial {trial['task_id']} ({trial['system']}) exceeded deadline of {trial_timeout}s! Forcibly terminating worker process tree.")
                _kill_process_tree(worker_proc.pid)
                try:
                    worker_proc.kill()
                    worker_proc.join(timeout=2.0)
                except Exception:
                    pass
                task_id = trial["task_id"]
                system = trial.get("system") or trial.get("system_type") or "UNKNOWN_SYSTEM"
                seed = trial["seed"]
                fault_mode = trial["fault_mode"]
                is_transient = trial.get("transient", False)
                verdict = EvaluationVerdict.INFRASTRUCTURE_TIMEOUT
                run_result = BenchmarkRunResult(
                    run_id=f"watchdog-timeout-{task_id}",
                    task_id=task_id,
                    workflow=trial.get("workflow") or "UNKNOWN_WORKFLOW",
                    system_type=system,
                    seed=seed,
                    fault_mode=fault_mode,
                    is_transient=is_transient,
                    claimed_completion=False,
                    ground_truth_persisted=False,
                    verdict=verdict,
                    reference_id=None,
                    steps_executed=0,
                    duration_ms=trial_timeout * 1000.0,
                    summary=f"Task deadline watchdog expired: execution exceeded {trial_timeout}s cap (process tree killed by watchdog)",
                    is_verified=False,
                    infrastructure_failure=True,
                    infrastructure_error_type="watchdog_timeout"
                )
                print("[ORCHESTRATOR] Respawning fresh persistent browser worker process...")
                worker_proc, task_q, result_q = _spawn_browser_worker()

            results_list.append(run_result)
            executed_map[trial_key] = run_result
            t_elapsed = time.perf_counter() - t_start

            print(f"-> Verdict: {run_result.verdict.value:<20} | Claimed: {str(run_result.claimed_completion):<5} | Oracle: {str(run_result.ground_truth_persisted):<5} ({t_elapsed:.2f}s)")

            # Format result dict
            result_dict = run_result.model_dump(mode="json")
            result_dict["trial_key"] = f"{run_result.seed}:{run_result.system_type}:{run_result.task_id}"

            # 1. Authoritative incremental log: Append immediately to JSON Lines (.jsonl) with flush + fsync
            with open(jsonl_path, "a", encoding="utf-8") as f_jsonl:
                f_jsonl.write(json.dumps(result_dict) + "\n")
                f_jsonl.flush()
                try:
                    os.fsync(f_jsonl.fileno())
                except OSError:
                    pass

            # Print milestone notification every 25 trials
            if len(results_list) % 25 == 0 or len(results_list) == total_trials:
                pct = (len(results_list) / total_trials) * 100.0
                print(f"\n============================================================", flush=True)
                print(f"[PROGRESS MILESTONE] {len(results_list)}/{total_trials} trials completed ({pct:.1f}%)", flush=True)
                print(f"============================================================\n", flush=True)

            # 2. Update aggregate JSON periodically (every 10 trials) or when complete
            if len(results_list) % 10 == 0 or len(results_list) == total_trials:
                payload = {
                    "metadata": {
                        "total_configured": total_trials,
                        "total_executed": len(results_list),
                        "output_json": output_abs_path,
                        "output_jsonl": jsonl_path,
                    },
                    "summary": BenchmarkRunner.aggregate_metrics(results_list),
                    "runs": [r.model_dump(mode="json") for r in results_list]
                }
                with open(output_abs_path, "w", encoding="utf-8") as f_json:
                    json.dump(payload, f_json, indent=2)

        # Final end-of-batch write to guarantee derived JSON is up-to-date
        payload = {
            "metadata": {
                "total_configured": total_trials,
                "total_executed": len(results_list),
                "output_json": output_abs_path,
                "output_jsonl": jsonl_path,
            },
            "summary": BenchmarkRunner.aggregate_metrics(results_list),
            "runs": [r.model_dump(mode="json") for r in results_list]
        }
        with open(output_abs_path, "w", encoding="utf-8") as f_json:
            json.dump(payload, f_json, indent=2)

        print(f"\n[ORCHESTRATOR] Batch execution of {total_trials} trials completed successfully.")
        print(f"[ORCHESTRATOR] JSON output written to  : {output_abs_path}")
        print(f"[ORCHESTRATOR] JSONL output written to : {jsonl_path}")
        return payload

    finally:
        worker_pid = worker_proc.pid if worker_proc else None
        server_pid = proc.pid if proc else None
        try:
            task_q.put(None)
            if worker_proc:
                worker_proc.join(timeout=2.0)
        except Exception:
            pass
        if worker_pid:
            _kill_process_tree(worker_pid)
            if worker_proc and worker_proc.is_alive():
                try:
                    worker_proc.kill()
                except Exception:
                    pass
        if server_pid:
            _kill_process_tree(server_pid)
            if proc and proc.is_alive():
                proc.terminate()
                proc.join(timeout=1.0)
                if proc.is_alive():
                    proc.kill()


def resolve_output_filepath(
    catalog: str = "v2",
    profile: str = "resilience",
    target_seeds: Optional[List[int]] = None,
    live_model: bool = False,
    provider: Optional[str] = None,
    is_batch_mode: bool = True,
    system: Optional[str] = None,
    workflow: Optional[str] = None,
    fault_mode: Optional[str] = None,
    custom_output: Optional[str] = None,
    timestamp_str: Optional[str] = None,
) -> str:
    """
    Pure, deterministic filename routing helper.
    Ensures safe, structured naming across all CLI routes and matrix modes.
    """
    if custom_output is not None:
        return custom_output
    seeds = target_seeds or [42]
    ts = timestamp_str or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    seed_label = f"seed{seeds[0]}" if len(seeds) == 1 else f"seeds_{'_'.join(map(str, seeds))}"
    if live_model:
        prov = (provider or os.getenv("ZEYN_MODEL_PROVIDER", "gemini")).lower()
        if "mistral" in prov or "codestral" in prov:
            prefix = "live_mistral_codestral"
        elif "groq" in prov:
            prefix = "live_groq_gpt120b"
        elif "nemotron" in prov:
            prefix = "live_nemotron_30b"
        elif "nvidia" in prov or "glm" in prov:
            prefix = "glm53_m8"
        else:
            prefix = "benchmark_live_gemini"
        return f"benchmark/results/{prefix}_{seed_label}.json"
    elif is_batch_mode:
        return f"benchmark/results/benchmark_{profile}_{catalog}_{seed_label}_{ts}.json"
    else:
        sys_name = system or "SYSTEM_B"
        wf_name = workflow or "REGISTRATION"
        fm_name = fault_mode or "SILENT_FAILURE"
        return f"benchmark/results/single_{sys_name}_{wf_name}_{fm_name}_{ts}.json"


if __name__ == "__main__":
    import argparse
    import json
    import multiprocessing
    import os
    import random
    import sys

    parser = argparse.ArgumentParser(description="ZEYN_AI Benchmark Runner & Orchestrator CLI")
    parser.add_argument("--run-all", action="store_true", help="Execute the complete 450-trial benchmark matrix")
    parser.add_argument("--limit", type=int, default=None, help="Limit execution to first N trials from the matrix")
    parser.add_argument("--catalog", choices=["v1", "v2", "v3", "employee_update"], default="v2", help="Benchmark catalog version (v1=registration only, v2=registration+cancellation, v3=employee_update)")
    parser.add_argument("--profile", choices=["persistent", "pure_persistent", "resilience", "transient", "mixed"], default="resilience", help="Fault profile (persistent, pure_persistent, resilience, transient, mixed)")
    parser.add_argument("--workflow", choices=["REGISTRATION", "CANCELLATION", "EMPLOYEE_PROFILE_UPDATE"], default="REGISTRATION", help="Workflow for single trial")
    parser.add_argument("--layout-variant", choices=["semantic", "obfuscated"], default="semantic", help="Layout variant for single trial")
    parser.add_argument("--transient", action="store_true", default=False, help="Explicitly mark single trial as transient")
    parser.add_argument("--task-id", default=None, help="Run a single specific task identifier (e.g. task_001)")
    parser.add_argument("--system", choices=["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"], default=None, help="System filter for single trial")
    parser.add_argument("--fault-mode", default="SILENT_FAILURE", help="Fault mode for single trial")
    parser.add_argument("--live-model", action="store_true", default=False, help="Use live LLM gateway")
    parser.add_argument("--provider", default=None, help="LLM provider (nvidia, gemini, mock)")
    parser.add_argument("--model", default=None, help="Model name (e.g. z-ai/glm-5.3)")
    parser.add_argument("--seeds", type=str, default=None, help="Comma-separated seeds to execute (e.g. 42 or 42,100,2026)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for single trial or single-seed batch")
    parser.add_argument("--output", default=None, help="Path to write JSON results (if omitted, generates timestamped filename)")
    parser.add_argument("--headless", action="store_true", default=True, help="Run browser in headless mode")
    parser.add_argument("--append", action="store_true", default=False, help="Append trials to existing results rather than starting fresh")
    parser.add_argument("--resume", action="store_true", default=False, help="Resume an interrupted run from existing .jsonl checkpoint")
    parser.add_argument("--force", action="store_true", default=False, help="Force overwrite of output files if they already exist")
    parser.add_argument("--reset-db", action="store_true", default=False, help="Explicitly purge mock database records before trial 1")

    args = parser.parse_args()

    timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    target_seeds = [int(s.strip()) for s in args.seeds.split(",")] if args.seeds else ([args.seed] if (args.seed is not None and not args.run_all) else [42, 100, 2026])
    if args.run_all and args.seeds is None:
        target_seeds = [42, 100, 2026]

    is_batch_mode = args.run_all or args.limit is not None or (args.task_id is None and args.system is None)

    # Route output path safely to prevent accidental overwriting
    output_file = resolve_output_filepath(
        catalog=args.catalog,
        profile=args.profile,
        target_seeds=target_seeds,
        live_model=args.live_model,
        provider=args.provider,
        is_batch_mode=is_batch_mode,
        system=args.system,
        workflow=args.workflow,
        fault_mode=args.fault_mode,
        custom_output=args.output,
        timestamp_str=timestamp_str,
    )

    full_matrix = build_benchmark_matrix(
        profile=args.profile,
        catalog=args.catalog,
        seeds=target_seeds,
        live_model=args.live_model,
        provider=args.provider,
        model=args.model
    )

    # Batch Execution Mode (--run-all, --limit, or --live-model matrix)
    if is_batch_mode:
        target_trials = full_matrix[:args.limit] if args.limit is not None else full_matrix
        print(f"\n============================================================")
        print(f"ZEYN_AI BENCHMARK BATCH ORCHESTRATOR")
        print(f"============================================================")
        print(f"Catalog           : {args.catalog.upper()}")
        print(f"Profile           : {args.profile.upper()}")
        print(f"Live Model        : {args.live_model}")
        print(f"Provider          : {args.provider or os.getenv('ZEYN_MODEL_PROVIDER', 'gemini')}")
        print(f"Model             : {args.model or os.getenv('ZEYN_MODEL_NAME', 'default')}")
        print(f"Target Seeds      : {target_seeds}")
        print(f"Total Matrix Size : {len(full_matrix)} trials")
        print(f"Executing Batch   : {len(target_trials)} trials")
        print(f"Output File (JSON): {os.path.abspath(output_file)}")
        print(f"Output File (JSONL): {os.path.splitext(os.path.abspath(output_file))[0] + '.jsonl'}")
        print(f"Resume Mode       : {args.resume}")
        print(f"Force Overwrite   : {args.force}")
        print(f"Reset Database    : {args.reset_db}")
        print(f"============================================================\n")

        try:
            run_batch_orchestrator(
                trials=target_trials,
                output_path=output_file,
                headless=args.headless,
                append_mode=args.append,
                resume_mode=args.resume,
                force=args.force,
                reset_db=args.reset_db
            )
        except FileExistsError:
            sys.exit(1)
    else:
        # Single Trial Execution Mode
        chosen_system = args.system or "SYSTEM_B"
        chosen_task_id = args.task_id or "task_001"
        is_trans = args.transient or (
            args.profile in ["resilience", "transient"] and args.fault_mode in ["SILENT_FAILURE", "HTTP_500", "TIMEOUT"]
        )
        single_trial = {
            "trial_number": 1,
            "task_id": chosen_task_id,
            "workflow": args.workflow,
            "fault_mode": args.fault_mode,
            "transient": is_trans,
            "layout_variant": args.layout_variant,
            "seed": args.seed,
            "system": chosen_system,
            "live_model": args.live_model,
            "provider": args.provider,
            "model": args.model
        }
        try:
            run_batch_orchestrator(
                trials=[single_trial],
                output_path=output_file,
                headless=args.headless,
                append_mode=args.append,
                force=args.force,
                reset_db=args.reset_db
            )
        except FileExistsError:
            sys.exit(1)
