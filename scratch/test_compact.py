import os
import httpx
import time
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GROQ_API_KEY").strip("'\"")
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
payload = {
    "model": "openai/gpt-oss-120b",
    "messages": [
        {"role": "system", "content": 'You are TaskPilot. Output JSON only: {"tool_name": "TYPE", "parameters": {"selector": "#employee_id", "text": "1001"}, "reasoning": "enter id", "is_done": false, "completion_status": null}'},
        {"role": "user", "content": "Goal: Update employee 1001. Form opened."}
    ],
    "max_completion_tokens": 250,
    "reasoning_effort": "low",
    "temperature": 0.1
}
t0 = time.time()
resp = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=15)
print("Status:", resp.status_code, "Time:", time.time() - t0)
if resp.status_code == 200:
    data = resp.json()
    usage = data.get("usage", {})
    print("Tokens:", usage)
else:
    print("Error:", resp.text)
