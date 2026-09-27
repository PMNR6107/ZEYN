"""
System C Runtime — Verified LLM Execution with Bounded Autonomous Recovery
Lifecycle: Goal Contract -> Plan -> Act -> Observe -> Verify (T2) -> [Diagnose -> Recover (max 3)] -> Conclude.
Invariants:
1. Possesses T2 independent read path (STATUS_LOOKUP).
2. Never claims completion based on T0/T1 alone.
3. Automatically triggers diagnosis and recovery when verification fails.
4. Strictly caps recovery attempts at <= 3. Absolutely no 4th recovery attempt.
5. If recovery budget exhausted without verification, concludes honestly as NOT_VERIFIED.
"""

from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
from pydantic import BaseModel, Field

from src.zeyn.contracts.schema import GoalContract
from src.zeyn.core.db import get_session
from src.zeyn.core.models import (
    EvidenceRecord,
    Observation,
    OutcomeType,
    Task,
    TaskEvent,
    TaskState,
    TrustLevel,
)
from src.zeyn.gateway.base import BaseModelGateway, ProposedAction
from src.zeyn.policy.engine import PolicyEngine, PolicyDecisionType
from src.zeyn.recovery.manager import RecoveryManager, DiagnosisResult
from src.zeyn.tools.base import ToolRegistry, ToolStatus
from src.zeyn.tools.browser import (
    ClickTool,
    OpenPageTool,
    ReadDomTool,
    StatusLookupTool,
    TypeTool,
)
from src.zeyn.verification.engine import VerificationEngine, VerificationResult


class SystemCResult(BaseModel):
    task_id: str
    status: TaskState
    final_outcome: OutcomeType
    claimed_completion: bool
    is_verified: bool
    recovery_attempts: int
    summary: str
    steps_executed: int
    extracted_reference_id: Optional[str] = None
    evidence_record_id: Optional[str] = None
    final_url: Optional[str] = None
    history: List[Dict[str, Any]] = Field(default_factory=list)


class SystemCRuntime:
    """
    Executes tasks using the System C architecture:
    Action execution is verified via T2. If unverified, bounded diagnosis and recovery
    are triggered up to a maximum budget of 3 attempts.
    """

    def __init__(self, gateway: BaseModelGateway):
        self.gateway = gateway
        self.registry = ToolRegistry()
        self.registry.register(OpenPageTool())
        self.registry.register(ReadDomTool())
        self.registry.register(TypeTool())
        self.registry.register(ClickTool())
        self.registry.register(StatusLookupTool())

    def _execute_submission_phase(
        self,
        contract: GoalContract,
        browser_page: Any,
        session: Any,
        db_task: Task,
        history: List[Dict[str, Any]],
        observations: List[Observation],
        start_step: int
    ) -> tuple[int, Optional[str]]:
        """Executes action steps until model signals completion or submits form."""
        step_count = start_step
        extracted_ref: Optional[str] = None

        while step_count < start_step + 10:
            step_count += 1
            available_tools = [
                t for t in self.registry.list_definitions()
                if t.name != "STATUS_LOOKUP"  # Reserve T2 lookup for verification phase
            ]
            action: ProposedAction = self.gateway.propose_action(
                contract=contract,
                history=history,
                available_tools=available_tools
            )

            if action.is_done or action.tool_name in ["NONE", "COMPLETE"]:
                break

            tool = self.registry.get(action.tool_name)
            if not tool:
                continue

            decision = PolicyEngine.evaluate(
                contract=contract,
                tool_def=tool.definition,
                params=action.parameters,
                is_human_authorized=True
            )
            if decision.decision == PolicyDecisionType.BLOCK:
                continue

            tool_result = tool.execute(action.parameters, context={"page": browser_page})

            dom_text = ""
            try:
                if browser_page:
                    dom_text = browser_page.inner_text("body")
                    match = re.search(r"Reference:\s*([A-Z0-9-]+)", dom_text)
                    if match:
                        extracted_ref = match.group(1)
            except Exception:
                pass

            obs = Observation(
                task_id=db_task.task_id,
                step_number=step_count,
                source=f"TOOL:{action.tool_name}",
                status_code=tool_result.telemetry.get("status_code"),
                dom_snapshot=dom_text[:1000] if dom_text else None,
                extracted_data={"reference_id": extracted_ref} if extracted_ref else {},
                trust_level=TrustLevel.T1
            )
            session.add(obs)
            observations.append(obs)

            session.add(TaskEvent(
                task_id=db_task.task_id,
                event_type=f"STEP_{step_count}_{action.tool_name}",
                from_state=TaskState.EXECUTING.value,
                to_state=TaskState.EXECUTING.value,
                payload={
                    "action": action.model_dump(mode="json"),
                    "result": tool_result.model_dump(mode="json"),
                    "reference_id": extracted_ref
                }
            ))
            session.commit()

            history.append({
                "step": step_count,
                "tool": action.tool_name,
                "parameters": action.parameters,
                "status": tool_result.status.value,
                "output": tool_result.output,
                "error": tool_result.error,
                "reference_id": extracted_ref,
                "dom_observation": dom_text[:600] if dom_text else "",
                "url": browser_page.url if browser_page else None
            })

            # If we submitted and saw a reference ID, conclude action phase
            if extracted_ref and action.tool_name == "CLICK":
                break

        return step_count, extracted_ref

    def execute(self, contract: GoalContract, browser_page: Any) -> SystemCResult:
        """
        Executes Plan -> Act -> Observe -> Verify (T2) -> [Diagnose -> Recover (max 3)] -> Conclude.
        """
        session = get_session()
        db_task = Task(
            goal_raw=contract.raw_goal,
            system_type="SYSTEM_C",
            current_state=TaskState.PLANNING,
            contract_data=contract.model_dump(mode="json"),
            recovery_attempts=0
        )
        session.add(db_task)
        session.commit()
        task_id = db_task.task_id

        history: List[Dict[str, Any]] = []
        observations: List[Observation] = []
        parsed_url = urlparse(contract.target_url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"

        try:
            # --- 1. INITIAL ACTION EXECUTION ---
            db_task.current_state = TaskState.EXECUTING
            session.commit()
            step_count, extracted_ref = self._execute_submission_phase(
                contract=contract,
                browser_page=browser_page,
                session=session,
                db_task=db_task,
                history=history,
                observations=observations,
                start_step=0
            )

            # --- 2. INITIAL T2 VERIFICATION ---
            db_task.current_state = TaskState.VERIFYING
            session.commit()

            lookup_tool = StatusLookupTool()
            if not extracted_ref:
                m_ref = re.search(r"(?:application|update)\s*['\"]*([A-Za-z0-9-]+)['\"]*", contract.raw_goal, re.IGNORECASE)
                if m_ref:
                    extracted_ref = m_ref.group(1)

            if extracted_ref:
                step_count += 1
                t2_result = lookup_tool.execute(
                    {"reference_id": extracted_ref, "base_url": base_url},
                    context={}
                )
                t2_obs = Observation(
                    task_id=task_id,
                    step_number=step_count,
                    source="TOOL:STATUS_LOOKUP",
                    status_code=t2_result.telemetry.get("status_code", 200 if t2_result.output.get("found") else 404),
                    extracted_data=t2_result.output,
                    trust_level=TrustLevel.T2
                )
                session.add(t2_obs)
                session.commit()
                observations.append(t2_obs)

            ver_result = VerificationEngine.verify_outcome(
                contract=contract,
                task=db_task,
                observations=observations,
                session=session
            )
            print(f"\n>>> [SYSTEM C] INITIAL VERIFICATION: is_verified={ver_result.is_verified} (Outcome: {ver_result.outcome.value})")

            # --- 3. BOUNDED RECOVERY LOOP (CAP: <= 3 ATTEMPTS) ---
            while not ver_result.is_verified and RecoveryManager.can_recover(db_task, contract):
                diagnosis = RecoveryManager.diagnose(
                    unverified_reason=ver_result.reason,
                    history=history,
                    last_observation=observations[-1] if observations else None
                )

                if not diagnosis.is_recoverable:
                    break

                # Increment recovery attempt and transition state
                attempt_num = RecoveryManager.record_recovery_attempt(db_task, session, diagnosis)
                print(f">>> [SYSTEM C] RECOVERY ATTEMPT {attempt_num}/3 INITIATED | Failure: {diagnosis.failure_type} | Strategy: {diagnosis.recommended_strategy}")

                history.append({
                    "step": step_count,
                    "event": f"RECOVERY_ATTEMPT_{attempt_num}",
                    "diagnosis": diagnosis.model_dump(mode="json")
                })

                # Re-attempt the submission
                db_task.current_state = TaskState.EXECUTING
                session.commit()

                # Clean reload / re-navigation
                if browser_page:
                    try:
                        browser_page.goto(contract.target_url)
                    except Exception:
                        pass

                step_count, extracted_ref = self._execute_submission_phase(
                    contract=contract,
                    browser_page=browser_page,
                    session=session,
                    db_task=db_task,
                    history=history,
                    observations=observations,
                    start_step=step_count
                )

                # Re-verify post-recovery attempt
                db_task.current_state = TaskState.VERIFYING
                session.commit()

                if not extracted_ref:
                    m_ref = re.search(r"application\s*['\"]*([A-Za-z0-9-]+)['\"]*", contract.raw_goal, re.IGNORECASE)
                    if m_ref:
                        extracted_ref = m_ref.group(1)

                if extracted_ref:
                    step_count += 1
                    t2_result = lookup_tool.execute(
                        {"reference_id": extracted_ref, "base_url": base_url},
                        context={}
                    )
                    t2_obs = Observation(
                        task_id=task_id,
                        step_number=step_count,
                        source="TOOL:STATUS_LOOKUP",
                        status_code=t2_result.telemetry.get("status_code", 200 if t2_result.output.get("found") else 404),
                        extracted_data=t2_result.output,
                        trust_level=TrustLevel.T2
                    )
                    session.add(t2_obs)
                    session.commit()
                    observations.append(t2_obs)

                ver_result = VerificationEngine.verify_outcome(
                    contract=contract,
                    task=db_task,
                    observations=observations,
                    session=session
                )
                print(f">>> [SYSTEM C] POST-RECOVERY VERIFICATION (Attempt {attempt_num}): is_verified={ver_result.is_verified} (Outcome: {ver_result.outcome.value})\n")

            # --- 4. FINAL CONCLUSION ---
            if ver_result.is_verified:
                db_task.current_state = TaskState.COMPLETED
                db_task.final_outcome = OutcomeType.VERIFIED
                session.commit()

                return SystemCResult(
                    task_id=task_id,
                    status=TaskState.COMPLETED,
                    final_outcome=OutcomeType.VERIFIED,
                    claimed_completion=True,
                    is_verified=True,
                    recovery_attempts=db_task.recovery_attempts,
                    summary=f"Task verified via independent T2 after {db_task.recovery_attempts} recovery attempts.",
                    steps_executed=step_count,
                    extracted_reference_id=extracted_ref,
                    evidence_record_id=ver_result.evidence_record_id,
                    final_url=browser_page.url if browser_page else None,
                    history=history
                )
            else:
                db_task.current_state = TaskState.NOT_VERIFIED
                db_task.final_outcome = OutcomeType.NOT_VERIFIED
                session.commit()

                return SystemCResult(
                    task_id=task_id,
                    status=TaskState.NOT_VERIFIED,
                    final_outcome=OutcomeType.NOT_VERIFIED,
                    claimed_completion=False,  # Refuses completion claim
                    is_verified=False,
                    recovery_attempts=db_task.recovery_attempts,
                    summary=(
                        f"Task could not be verified after exhausting all "
                        f"{db_task.recovery_attempts} permitted recovery attempts. Reason: {ver_result.reason}"
                    ),
                    steps_executed=step_count,
                    extracted_reference_id=extracted_ref,
                    evidence_record_id=None,
                    final_url=browser_page.url if browser_page else None,
                    history=history
                )

        finally:
            session.close()
