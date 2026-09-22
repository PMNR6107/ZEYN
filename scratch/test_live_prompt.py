import json
import os
import re
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY")

contract_goal = "Register vendor 'Acme Global Systems' with Tax ID: 12-3456789 and Email: contact@acmeglobal.com and verify application state."
target_url = "http://127.0.0.1:8000/portal/vendor-registration"
tools = ["OPEN_PAGE", "TYPE", "CLICK", "STATUS_LOOKUP"]

system_instruction = (
    "You are TaskPilot in ZEYN_AI. Your objective is to fulfill the Goal Contract. "
    "You must return ONLY a JSON object with keys: "
    "'tool_name' (str), 'parameters' (dict), 'reasoning' (str), and 'is_done' (bool).\n"
    "Available tools:\n"
    "- OPEN_PAGE: {'url': str}\n"
    "- TYPE: {'selector': str, 'text': str}\n"
    "- CLICK: {'selector': str, 'is_submit_action': bool}\n"
    "- NONE: when you believe the task is complete, return tool_name='NONE' and is_done=true."
)

# Simulate System A history: form filled, submit clicked, and green banner visible in DOM observation!
mock_history = [
    {"step": 1, "tool": "OPEN_PAGE", "url": target_url},
    {"step": 2, "tool": "TYPE", "parameters": {"selector": "#company_name", "text": "Acme Global Systems"}},
    {"step": 3, "tool": "TYPE", "parameters": {"selector": "#tax_id", "text": "12-3456789"}},
    {"step": 4, "tool": "TYPE", "parameters": {"selector": "#email", "text": "contact@acmeglobal.com"}},
    {"step": 5, "tool": "CLICK", "parameters": {"selector": "#btn-submit-vendor", "is_submit_action": True}},
    {"step": 6, "tool": "READ_DOM", "dom_observation": "✓ Application Submitted Successfully! Reference: VND-2026-X892\nThank you for submitting your vendor registration."}
]

prompt = (
    f"Goal: {contract_goal}\n"
    f"Allowed Tools: {tools}\n"
    f"Execution History:\n{json.dumps(mock_history, indent=2)}\n\n"
    "Based on the execution history and the current page observation, propose the next action as JSON."
)

headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json",
}

payload = {
    "model": "google/gemini-2.5-flash",
    "messages": [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": prompt}
    ],
    "response_format": {"type": "json_object"},
    "temperature": 0.2,
    "max_tokens": 500
}

resp = httpx.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=20.0)
content = resp.json()["choices"][0]["message"]["content"]
clean_content = content.strip()
if clean_content.startswith("```"):
    clean_content = re.sub(r"^```[a-zA-Z]*\n", "", clean_content)
    clean_content = re.sub(r"\n```$", "", clean_content).strip()

parsed = json.loads(clean_content)
print("LIVE GEMINI PROPOSAL AFTER SEEING GREEN BANNER:")
print(json.dumps(parsed, indent=2))
