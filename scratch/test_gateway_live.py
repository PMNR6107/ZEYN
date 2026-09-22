import os
from dotenv import load_dotenv
from src.zeyn.contracts.compiler import GoalContractCompiler
from src.zeyn.gateway.gemini import GeminiGateway
from src.zeyn.tools.base import ToolRegistry
from src.zeyn.tools.browser import OpenPageTool, TypeTool, ClickTool, StatusLookupTool

load_dotenv()

# Initialize tools
reg = ToolRegistry()
reg.register(OpenPageTool())
reg.register(TypeTool())
reg.register(ClickTool())
reg.register(StatusLookupTool())

contract = GoalContractCompiler.compile_vendor_registration(
    company_name="LiveTest Corp",
    tax_id="42-1234567",
    email="contact@livetest.corp",
    allowed_domain="127.0.0.1",
    target_url="http://127.0.0.1:8000/portal/vendor-registration"
)

# Test live gateway with mock_mode=False
gateway = GeminiGateway(mock_mode=False)
print("Testing GeminiGateway(mock_mode=False)...")
action = gateway.propose_action(
    contract=contract,
    history=[],
    available_tools=reg.list_definitions()
)

print("\nLIVE ACTION PROPOSED:")
print("Tool Name :", action.tool_name)
print("Parameters:", action.parameters)
print("Reasoning :", action.reasoning)
print("Is Done   :", action.is_done)
