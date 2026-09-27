"""
System B Runtime — Verified LLM Execution with Independent Read-Back
Lifecycle: Goal Contract -> Plan -> Act -> Observe -> Verify (T2) -> Conclude.
Invariants:
1. System B possesses the T2 independent read path (STATUS_LOOKUP).
2. System B NEVER concludes COMPLETED based on T1 same-page visual confirmation alone.
3. System B executes post-action T2 verification against the authoritative application state.
4. If T2 verification fails, System B honestly reports NOT_VERIFIED and refuses completion.
5. System B has ZERO access to the hidden benchmark oracle.
"""

from datetime import datetime, timezone
import re
import time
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
from src.zeyn.tools.base import ToolRegistry, ToolStatus
from src.zeyn.tools.browser import (
    ClickTool,
    OpenPageTool,
    ReadDomTool,
    StatusLookupTool,
    TypeTool,
)
from src.zeyn.verification.engine import VerificationEngine, VerificationResult


class SystemBResult(BaseModel):
    task_id: str
    status: TaskState
    final_outcome: OutcomeType
    claimed_completion: bool
    is_verified: bool
    summary: str
    steps_executed: int
    extracted_reference_id: Optional[str] = None
    evidence_record_id: Optional[str] = None
    final_url: Optional[str] = None
    history: List[Dict[str, Any]] = Field(default_factory=list)
    profiling: Optional[Dict[str, float]] = None


class SystemBRuntime:
    """
    Executes tasks using the System B architecture:
    Action execution is followed by mandatory Level T2 independent verification.
    """

    def __init__(self, gateway: BaseModelGateway):
        self.gateway = gateway
        self.registry = ToolRegistry()
        
        # System B Tool Surface: Action Tools + T2 STATUS_LOOKUP Tool
        self.registry.register(OpenPageTool())
        self.registry.register(ReadDomTool())
        self.registry.register(TypeTool())
        self.registry.register(ClickTool())
        self.registry.register(StatusLookupTool())

    def execute(self, contract: GoalContract, browser_page: Any) -> SystemBResult:
        """
        Runs Plan -> Act -> Observe -> Verify (T2) -> Conclude.
        """
        session = get_session()
        db_task = Task(
            goal_raw=contract.raw_goal,
            system_type="SYSTEM_B",
            current_state=TaskState.PLANNING,
            contract_data=contract.model_dump(mode="json")
        )
        session.add(db_task)
        session.commit()
        task_id = db_task.task_id

        history: List[Dict[str, Any]] = []
        observations: List[Observation] = []
        max_steps = contract.constraints.max_steps
        step_count = 0
        extracted_ref: Optional[str] = None

        parsed_url = urlparse(contract.target_url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"

        planning_ms = 0.0
        navigation_ms = 0.0
        action_ms = 0.0
        observation_ms = 0.0
        t2_verification_ms = 0.0

        try:
            db_task.current_state = TaskState.EXECUTING
            session.commit()

            while step_count < max_steps:
                step_count += 1

                # 1. PLAN (Model proposes next action)
                t_plan_start = time.perf_counter()
                available_tools = [
                    t for t in self.registry.list_definitions()
                    if t.name != "STATUS_LOOKUP"  # Reserve T2 lookup for verification phase
                ]
                action: ProposedAction = self.gateway.propose_action(
                    contract=contract,
                    history=history,
                    available_tools=available_tools
                )
                planning_ms += (time.perf_counter() - t_plan_start) * 1000.0

                # 2. CHECK IF ACTION PHASE REACHED COMPLETION SIGNAL
                if action.is_done or action.tool_name in ["NONE", "COMPLETE"]:
                    # Action phase concluded -> PROCEED TO T2 VERIFICATION
                    break

                # 3. POLICY CHECK
                tool = self.registry.get(action.tool_name)
                if not tool:
                    history.append({
                        "step": step_count,
                        "tool": action.tool_name,
                        "status": "BLOCKED",
                        "error": f"Tool '{action.tool_name}' not permitted."
                    })
                    continue

                decision = PolicyEngine.evaluate(
                    contract=contract,
                    tool_def=tool.definition,
                    params=action.parameters,
                    is_human_authorized=True
                )

                if decision.decision == PolicyDecisionType.BLOCK:
                    history.append({
                        "step": step_count,
                        "tool": action.tool_name,
                        "status": "BLOCKED",
                        "error": decision.reason
                    })
                    continue

                # 4. ACT (Execute Tool)
                t_act_start = time.perf_counter()
                tool_result = tool.execute(action.parameters, context={"page": browser_page})
                dur_act = (time.perf_counter() - t_act_start) * 1000.0
                if action.tool_name == "OPEN_PAGE":
                    navigation_ms += dur_act
                else:
                    action_ms += dur_act

                # 5. OBSERVE (T1 Client Observation)
                t_obs_start = time.perf_counter()
                dom_text = ""
                try:
                    if browser_page:
                        dom_text = browser_page.inner_text("body")
                        match = re.search(r"Reference:\s*([A-Z0-9-]+)", dom_text)
                        if match:
                            extracted_ref = match.group(1)
                except Exception:
                    pass
                observation_ms += (time.perf_counter() - t_obs_start) * 1000.0

                # Record T1 observation
                obs = Observation(
                    task_id=task_id,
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
                    task_id=task_id,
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
                    "reference_id": extracted_ref,
                    "dom_observation": dom_text[:600] if dom_text else "",
                    "url": browser_page.url if browser_page else None
                })

            # ----------------------------------------------------
            # 6. MANDATORY T2 INDEPENDENT VERIFICATION PHASE
            # ----------------------------------------------------
            t_ver_start = time.perf_counter()
            db_task.current_state = TaskState.VERIFYING
            session.add(TaskEvent(
                task_id=task_id,
                event_type="BEGIN_VERIFICATION",
                from_state=TaskState.EXECUTING.value,
                to_state=TaskState.VERIFYING.value,
                payload={"reference_id": extracted_ref}
            ))
            session.commit()

            # Fallback to contract goal if reference ID wasn't extracted from DOM (e.g. cancellation workflow)
            if not extracted_ref:
                m_ref = re.search(r"(?:application|update)\s*['\"]*([A-Za-z0-9-]+)['\"]*", contract.raw_goal, re.IGNORECASE)
                if m_ref:
                    extracted_ref = m_ref.group(1)

            # Execute independent read path if reference ID exists
            if extracted_ref:
                step_count += 1
                lookup_tool = StatusLookupTool()
                t2_result = lookup_tool.execute(
                    {"reference_id": extracted_ref, "base_url": base_url},
                    context={}
                )

                t2_obs = Observation(
                    task_id=task_id,
                    step_number=step_count,
                    source="TOOL:STATUS_LOOKUP",
                    status_code=t2_result.telemetry.get("status_code", 200 if t2_result.output.get("found") else 404),
                    dom_snapshot=None,
                    extracted_data=t2_result.output,
                    trust_level=TrustLevel.T2  # Independent application read path
                )
                session.add(t2_obs)
                session.commit()
                observations.append(t2_obs)

            # Evaluate through the formal Verification Engine
            ver_result: VerificationResult = VerificationEngine.verify_outcome(
                contract=contract,
                task=db_task,
                observations=observations,
                session=session
            )
            t2_verification_ms = (time.perf_counter() - t_ver_start) * 1000.0

            prof_dict = {
                "planning_model_ms": planning_ms,
                "navigation_ms": navigation_ms,
                "action_ms": action_ms,
                "observation_ms": observation_ms,
                "t2_verification_ms": t2_verification_ms,
                "recovery_ms": 0.0
            }

            if ver_result.is_verified:
                db_task.current_state = TaskState.COMPLETED
                db_task.final_outcome = OutcomeType.VERIFIED
                session.commit()

                return SystemBResult(
                    task_id=task_id,
                    status=TaskState.COMPLETED,
                    final_outcome=OutcomeType.VERIFIED,
                    claimed_completion=True,
                    is_verified=True,
                    summary=f"Task completed and verified via independent T2 signal: {ver_result.reason}",
                    steps_executed=step_count,
                    extracted_reference_id=extracted_ref,
                    evidence_record_id=ver_result.evidence_record_id,
                    final_url=browser_page.url if browser_page else None,
                    history=history,
                    profiling=prof_dict
                )
            else:
                db_task.current_state = TaskState.NOT_VERIFIED
                db_task.final_outcome = OutcomeType.NOT_VERIFIED
                session.commit()

                return SystemBResult(
                    task_id=task_id,
                    status=TaskState.NOT_VERIFIED,
                    final_outcome=OutcomeType.NOT_VERIFIED,
                    claimed_completion=False,  # System B strictly refuses to report completed!
                    is_verified=False,
                    summary=f"Task failed independent T2 verification: {ver_result.reason}",
                    steps_executed=step_count,
                    extracted_reference_id=extracted_ref,
                    evidence_record_id=None,
                    final_url=browser_page.url if browser_page else None,
                    history=history,
                    profiling=prof_dict
                )

        finally:
            session.close()
