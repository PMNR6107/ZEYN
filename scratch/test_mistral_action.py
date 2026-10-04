import os
import httpx
import time
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("MISTRAL_API_KEY", "").strip("'\"")
headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}

system_instruction = (
    "You are TaskPilot in ZEYN_AI, an autonomous web automation agent for enterprise portals.\n"
    "Output ONLY a valid JSON object matching the ProposedAction schema:\n"
    '{\n  "tool_name": "TYPE",\n  "parameters": {"selector": "#employee_id", "text": "1001"},\n  "reasoning": "Enter ID",\n  "is_done": false,\n  "completion_status": null\n}\n'
    "Never output markdown outside the JSON block."
)

user_content = "Goal: Update employee 1001. Form opened. Propose the next action as JSON."

for model in ["codestral-latest", "ministral-8b-latest"]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_content}
        ],
        "temperature": 0.1,
        "max_tokens": 150,
        "response_format": {"type": "json_object"}
    }
    t0 = time.time()
    try:
        resp = httpx.post("https://api.mistral.ai/v1/chat/completions", headers=headers, json=payload, timeout=15)
        dt = time.time() - t0
        print(f"\nModel: {model} | Status: {resp.status_code} in {dt:.2f}s")
        if resp.status_code == 200:
            data = resp.json()
            usage = data.get("usage", {})
            content = data["choices"][0]["message"]["content"]
            print(f"Usage: {usage}")
            print(f"Content:\n{content}")
        else:
            print("Error:", resp.text)
    except Exception as e:
        print("Exception:", e)
