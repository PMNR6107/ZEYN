import sys
sys.path.insert(0, ".")

import os
from dotenv import load_dotenv
from src.zeyn.contracts.compiler import GoalContractCompiler
from src.zeyn.contracts.schema import RiskTier
from src.zeyn.gateway.gemini import GeminiGateway
from src.zeyn.tools.base import ToolDefinition
from pydantic import BaseModel

load_dotenv()

class DummySchema(BaseModel):
    pass

contract = GoalContractCompiler.compile_employee_profile_update(
    employee_id=1001,
    department="Engineering",
    effective_date="2027-01-01",
    manager_email="manager@enterprise.corp",
    notes="Test update",
    allowed_domain="127.0.0.1",
    target_url="http://127.0.0.1:8000/portal/employee-update"
)

tools = [
    ToolDefinition(name="OPEN_PAGE", description="Open page", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.READ_ONLY, required_permissions=[]),
    ToolDefinition(name="TYPE", description="Type text", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.LOW, required_permissions=[]),
    ToolDefinition(name="CLICK", description="Click element", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.MEDIUM, required_permissions=[]),
    ToolDefinition(name="NONE", description="Conclude task", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.READ_ONLY, required_permissions=[]),
]

gateway = GeminiGateway(
    model_name="openrouter/free",
    mock_mode=False
)

print("Testing GeminiGateway with openrouter/free...")
action = gateway.propose_action(contract, [], tools)
print("Proposed action:", action)
print("Telemetry:", gateway.telemetry)
