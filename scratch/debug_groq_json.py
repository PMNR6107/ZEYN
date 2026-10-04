import sys
sys.path.insert(0, ".")
import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GROQ_API_KEY", "").strip()
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

# Test with and without response_format
from src.zeyn.gateway.groq import GroqGateway
from src.zeyn.contracts.compiler import GoalContractCompiler
from src.zeyn.tools.base import ToolDefinition
from src.zeyn.contracts.schema import RiskTier
from pydantic import BaseModel

class Dummy(BaseModel): pass

contract = GoalContractCompiler.compile_employee_profile_update(
    employee_id=1001, department="Engineering", effective_date="2027-01-01",
    manager_email="manager@enterprise.corp", notes="Test", allowed_domain="127.0.0.1",
    target_url="http://127.0.0.1:8000/portal/employee-update"
)
tools = [
    ToolDefinition(name="OPEN_PAGE", description="Open page", input_schema=Dummy, output_schema=Dummy, risk_level=RiskTier.LOW, required_permissions=[]),
]

gw = GroqGateway(model_name="openai/gpt-oss-120b", mock_mode=False)
history = [{"step": 0, "tool": "OPEN_PAGE", "status": "SUCCESS", "output": {"url": "http://127.0.0.1:8000/portal/employee-update"}, "dom_observation": "<html><body><form id='form'><input id='employee_id'></form></body></html>"}]
user_content = gw._format_compact_task_state(contract, history, tools)

payload = {
    "model": "openai/gpt-oss-120b",
    "messages": [
        {"role": "system", "content": "You are TaskPilot. Output ONLY a valid JSON object with keys: 'tool_name', 'parameters', 'reasoning', 'is_done', 'completion_status'."},
        {"role": "user", "content": user_content}
    ],
    "response_format": {"type": "json_object"},
    "temperature": 0.1,
    "max_completion_tokens": 400
}

r = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=20.0)
print("Status with json_object:", r.status_code)
print("Body:", r.text)

# Also test without response_format
del payload["response_format"]
r2 = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=20.0)
print("Status without json_object:", r2.status_code)
if r2.status_code == 200:
    msg = r2.json()["choices"][0]["message"]
    print("Content without json_object:", msg.get("content"))
