import sys
sys.path.insert(0, ".")

import os
from dotenv import load_dotenv
from src.zeyn.contracts.compiler import GoalContractCompiler
from src.zeyn.contracts.schema import RiskTier
from src.zeyn.gateway.factory import ModelGatewayFactory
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
    ToolDefinition(name="OPEN_PAGE", description="Open page", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.LOW, required_permissions=[]),
    ToolDefinition(name="TYPE", description="Type text", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.LOW, required_permissions=[]),
    ToolDefinition(name="CLICK", description="Click element", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.MEDIUM, required_permissions=[]),
    ToolDefinition(name="NONE", description="Conclude task", input_schema=DummySchema, output_schema=DummySchema, risk_level=RiskTier.LOW, required_permissions=[]),
]

gateway = ModelGatewayFactory.create_gateway(
    provider="groq",
    model_name="openai/gpt-oss-120b",
    mock_mode=False
)

history = [
    {"step": 0, "tool": "OPEN_PAGE", "status": "SUCCESS", "output": {"url": "http://127.0.0.1:8000/portal/employee-update"}, "dom_observation": "Employee Profile Update form loaded"}
]

print("Testing Step 1...")
action = gateway.propose_action(contract, history, tools)
print("Proposed action Step 1:", action)
print("Telemetry:", gateway.telemetry)
