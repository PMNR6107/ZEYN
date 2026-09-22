import json
import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip("'\"")

system_instruction = (
    "You are TaskPilot in ZEYN_AI. Your objective is to fulfill the Goal Contract.\n"
    "You must return ONLY a JSON object with keys: "
    "'tool_name' (str), 'parameters' (dict), 'reasoning' (str), and 'is_done' (bool).\n\n"
    "Available tools:\n"
    "- OPEN_PAGE: {'url': str}\n"
    "- TYPE: {'selector': str, 'text': str}\n"
    "- CLICK: {'selector': str, 'is_submit_action': bool}\n"
    "- NONE: when you believe the task is complete, return tool_name='NONE' and is_done=true.\n\n"
    "Portal Form Elements:\n"
    "- Vendor Registration (/portal/vendor-registration):\n"
    "  * #company_name: text input for company legal name (TYPE)\n"
    "  * #tax_id: text input for corporate tax ID (TYPE)\n"
    "  * #email: text input for corporate email (TYPE)\n"
    "  * #btn-submit-vendor: submit button (CLICK with is_submit_action=true)\n\n"
    "Rules:\n"
    "1. Fill required inputs and click checkboxes.\n"
    "2. Click submit button to trigger action.\n"
    "3. When confirmation banner is observed in DOM, conclude with tool_name='NONE' and is_done=true."
)

prompt_rec = (
    "Goal: Register vendor 'Vendor-task_001-S42-SYSTEM_C' with Tax ID: 42-6284687 and Email: vendor_task_001_s42_system_c@benchmark.corp and verify application state.\n"
    "Target URL: http://127.0.0.1:8000/portal/vendor-registration\n"
    "Allowed Tools: ['OPEN_PAGE', 'TYPE', 'CLICK']\n"
    "Context: A previous submission attempt failed independent database verification (silent drop). The form has been reloaded. You must enter the form fields and submit again.\n"
    "Execution History:\n" + json.dumps([
        {
            "step": 1,
            "tool": "OPEN_PAGE",
            "parameters": {"url": "http://127.0.0.1:8000/portal/vendor-registration"},
            "status": "SUCCESS",
            "dom_observation": "Vendor Registration Portal\nCompany Legal Name\nCorporate Tax ID\nCorporate Contact Email\nService Tier\nSubmit Application"
        }
    ]) + "\n\nPropose the next action as JSON."
)

resp = httpx.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    json={
        "model": "google/gemini-2.5-flash",
        "messages": [{"role": "system", "content": system_instruction}, {"role": "user", "content": prompt_rec}],
        "response_format": {"type": "json_object"},
        "max_tokens": 300,
        "temperature": 0.2
    },
    timeout=15.0
)
print("Plan on recovery attempt:")
print(resp.json()["choices"][0]["message"]["content"])
