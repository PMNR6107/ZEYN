import os
import json
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip()
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
payload = {
    "model": "openrouter/free",
    "messages": [
        {"role": "system", "content": "You must return ONLY a JSON object with keys: 'tool_name' (str), 'parameters' (dict), 'reasoning' (str), 'is_done' (bool), and 'completion_status' (str or null)."},
        {"role": "user", "content": "Goal: Fill employee profile update form with first_name='Alice'. Propose the next action as JSON."}
    ],
    "temperature": 0.1,
    "max_tokens": 300
}

r = httpx.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=25.0)
print("Status:", r.status_code)
d = r.json()
print("Model used:", d.get("model"))
print("Content:", d.get("choices", [{}])[0].get("message", {}).get("content"))
print("Usage:", d.get("usage"))
