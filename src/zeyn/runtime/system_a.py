"""
System A Runtime — Unverified LLM Execution Baseline
Lifecycle: Goal Contract -> Plan -> Act -> Observe -> Self-Report Completion.
Invariants:
1. System A relies strictly on what it observed from its own browser actions (T1).
2. System A has ZERO access to the T2 independent read path (STATUS_LOOKUP).
3. System A has ZERO access to the hidden benchmark oracle.
4. Hard execution bound of 15 steps.
"""

from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from src.zeyn.contracts.schema import GoalContract
from src.zeyn.core.db import get_session
from src.zeyn.core.models import Task, TaskEvent, TaskState, TrustLevel, Observation
from src.zeyn.gateway.base import BaseModelGateway, ProposedAction
from src.zeyn.policy.engine import PolicyEngine, PolicyDecisionType
from src.zeyn.tools.base import ToolRegistry, ToolStatus
from src.zeyn.tools.browser import ClickTool, OpenPageTool, ReadDomTool, TypeTool


class SystemAResult(BaseModel):
    task_id: str
    status: TaskState
    claimed_completion: bool
    summary: str
    steps_executed: int
    extracted_reference_id: Optional[str] = None
    final_url: Optional[str] = None
    history: List[Dict[str, Any]] = Field(default_factory=list)


class SystemARuntime:
    """
    Executes tasks using the baseline System A architecture.
    Emulates standard ReAct / naive LLM agents.
    """

    def __init__(self, gateway: BaseModelGateway):
        self.gateway = gateway
        self.registry = ToolRegistry()
        
        # System A Tool Surface: ACTION TOOLS ONLY.
        # CRUCIAL INVARIANT: STATUS_LOOKUP is intentionally NOT registered.
        self.registry.register(OpenPageTool())
        self.registry.register(ReadDomTool())
        self.registry.register(TypeTool())
        self.registry.register(ClickTool())

    def execute(self, contract: GoalContract, browser_page: Any) -> SystemAResult:
        """
        Runs the step-bounded Plan -> Act -> Observe loop.
        """
        session = get_session()
        db_task = Task(
            goal_raw=contract.raw_goal,
            system_type="SYSTEM_A",
            current_state=TaskState.PLANNING,
            contract_data=contract.model_dump(mode="json")
        )
        session.add(db_task)
        session.commit()
        task_id = db_task.task_id

        history: List[Dict[str, Any]] = []
        max_steps = contract.constraints.max_steps
        step_count = 0
        extracted_ref: Optional[str] = None

        try:
            while step_count < max_steps:
                step_count += 1

                # 1. PLAN (Model Gateway proposes next action)
                available_tools = self.registry.list_definitions()
                action: ProposedAction = self.gateway.propose_action(
                    contract=contract,
                    history=history,
                    available_tools=available_tools
                )

                # 2. CHECK FOR COMPLETION SIGNAL
                if action.is_done or action.tool_name in ["NONE", "COMPLETE"]:
                    # Strict validation: claimed completion is True ONLY if model explicitly asserts SUCCESS
                    is_success_claimed = (action.completion_status == "SUCCESS")

                    target_state = TaskState.COMPLETED if is_success_claimed else TaskState.FAILED
                    db_task.current_state = target_state
                    session.add(TaskEvent(
                        task_id=task_id,
                        event_type="SELF_REPORT_COMPLETION" if is_success_claimed else "SELF_REPORT_FAILURE",
                        from_state=TaskState.EXECUTING.value,
                        to_state=target_state.value,
                        payload={
                            "summary": action.reasoning,
                            "steps": step_count,
                            "completion_status": action.completion_status,
                            "claimed_completion": is_success_claimed
                        }
                    ))
                    session.commit()

                    return SystemAResult(
                        task_id=task_id,
                        status=target_state,
                        claimed_completion=is_success_claimed,
                        summary=action.reasoning or ("Task completed." if is_success_claimed else "Task failed or terminated."),
                        steps_executed=step_count,
                        extracted_reference_id=extracted_ref,
                        final_url=browser_page.url if browser_page else None,
                        history=history
                    )

                # 3. POLICY CHECK
                tool = self.registry.get(action.tool_name)
                if not tool:
                    # Tool unknown or blocked
                    history.append({
                        "step": step_count,
                        "tool": action.tool_name,
                        "status": "BLOCKED",
                        "error": f"Tool '{action.tool_name}' is not registered or unavailable to System A."
                    })
                    continue

                decision = PolicyEngine.evaluate(
                    contract=contract,
                    tool_def=tool.definition,
                    params=action.parameters,
                    is_human_authorized=True  # Pre-authorized for baseline test runs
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
                tool_result = tool.execute(action.parameters, context={"page": browser_page})

                # 5. OBSERVE (Telemetry & DOM inspection)
                dom_text = ""
                try:
                    if browser_page:
                        dom_text = browser_page.inner_text("body")
                        # Attempt to extract reference ID from DOM if rendered
                        match = re.search(r"Reference:\s*(VND-2026-[A-Z0-9]+)", dom_text)
                        if match:
                            extracted_ref = match.group(1)
                except Exception:
                    pass

                # Record observation in state database
                obs = Observation(
                    task_id=task_id,
                    step_number=step_count,
                    source=f"TOOL:{action.tool_name}",
                    status_code=tool_result.telemetry.get("status_code"),
                    dom_snapshot=dom_text[:1000] if dom_text else None,
                    extracted_data={"reference_id": extracted_ref} if extracted_ref else {},
                    trust_level=TrustLevel.T1  # Same-page client observation only
                )
                session.add(obs)

                # Log event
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

                # Feed observation into history for next planning step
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

            # If step limit reached without self-reporting completion
            db_task.current_state = TaskState.FAILED
            session.commit()
            return SystemAResult(
                task_id=task_id,
                status=TaskState.FAILED,
                claimed_completion=False,
                summary=f"Execution exceeded maximum step ceiling of {max_steps}.",
                steps_executed=step_count,
                extracted_reference_id=extracted_ref,
                final_url=browser_page.url if browser_page else None,
                history=history
            )

        finally:
            session.close()
