"""
Base Model Gateway Abstraction for ZEYN_AI.
Decouples LLM intelligence from the execution lifecycle.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from src.zeyn.contracts.schema import GoalContract
from src.zeyn.tools.base import ToolDefinition


class ProposedAction(BaseModel):
    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    reasoning: str = ""
    is_done: bool = False
    completion_status: Optional[str] = None  # "SUCCESS" | "FAILED" | None



class BaseModelGateway(ABC):
    """Abstract interface for all model providers (Gemini, Claude, OpenAI)."""

    @abstractmethod
    def propose_action(
        self,
        contract: GoalContract,
        history: List[Dict[str, Any]],
        available_tools: List[ToolDefinition]
    ) -> ProposedAction:
        """Proposes the next action within the bounds of the Goal Contract."""
        pass
