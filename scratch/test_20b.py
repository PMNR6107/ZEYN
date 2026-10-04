import httpx
import os
import time
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GROQ_API_KEY", "").strip("'\"")
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
payload = {
    "model": "openai/gpt-oss-20b",
    "messages": [
        {"role": "system", "content": 'You are TaskPilot in ZEYN_AI. Propose exactly ONE action matching: {"tool_name": "TYPE", "parameters": {"selector": "#employee_id", "text": "1001"}, "reasoning": "enter id", "is_done": false, "completion_status": null}. Output valid JSON only.'},
        {"role": "user", "content": "Goal: Update employee 1001. Form opened."}
    ],
    "max_completion_tokens": 150,
    "temperature": 0.1
}

t0 = time.time()
resp = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=10)
print(f"Status: {resp.status_code} in {time.time() - t0:.2f}s")
if resp.status_code == 200:
    data = resp.json()
    usage = data.get("usage", {})
    print("Tokens:", usage)
    print("Content:", data["choices"][0]["message"].get("content"))
else:
    print("Error:", resp.text)
