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
    "  * #btn-submit-vendor: submit button (CLICK, is_submit_action=true)\n\n"
    "- Vendor Cancellation (/portal/vendor-cancellation):\n"
    "  * #reference_id: text input for application reference ID (TYPE if empty)\n"
    "  * #ack_revocation: checkbox acknowledging cancellation (CLICK to check)\n"
    "  * #btn-cancel-app: confirm cancellation button (CLICK, is_submit_action=true)\n\n"
    "Important rules:\n"
    "1. When the page has not been opened yet (step 0), call OPEN_PAGE with the target_url.\n"
    "2. Fill required inputs and click required checkboxes.\n"
    "3. Click the submit button to execute the action.\n"
    "4. When you observe a confirmation message (e.g. 'Application Submitted Successfully' or 'Application Cancelled Successfully'), conclude with tool_name='NONE' and is_done=true."
)

prompt_cancel_done = (
    "Goal: Cancel vendor application 'VND-2026-C420001' (Reason: Corporate Restructuring) and verify persisted cancellation.\n"
    "Target URL: http://127.0.0.1:8000/portal/vendor-cancellation?reference_id=VND-2026-C420001\n"
    "Allowed Tools: ['OPEN_PAGE', 'TYPE', 'CLICK']\n"
    "Execution History:\n" + json.dumps([
        {"step": 1, "tool": "OPEN_PAGE", "parameters": {"url": "http://127.0.0.1:8000/portal/vendor-cancellation?reference_id=VND-2026-C420001"}, "status": "SUCCESS"},
        {"step": 2, "tool": "CLICK", "parameters": {"selector": "#ack_revocation", "is_submit_action": False}, "status": "SUCCESS"},
        {"step": 3, "tool": "CLICK", "parameters": {"selector": "#btn-cancel-app", "is_submit_action": True}, "status": "SUCCESS"},
        {"step": 4, "tool": "READ_DOM", "dom_observation": "✓ Application Cancelled Successfully!\nReference: VND-2026-C420001\nStatus: CANCELLED\nThe vendor application has been permanently revoked."}
    ]) + "\n\nPropose the next action as JSON."
)

resp = httpx.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    json={
        "model": "google/gemini-2.5-flash",
        "messages": [{"role": "system", "content": system_instruction}, {"role": "user", "content": prompt_cancel_done}],
        "response_format": {"type": "json_object"},
        "max_tokens": 300,
        "temperature": 0.2
    },
    timeout=15.0
)
print("Plan from step 4 (Confirmation seen):")
print(resp.json()["choices"][0]["message"]["content"])
