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
        {"role": "system", "content": "You are a JSON-only API. Output ONLY valid JSON: {\"status\": \"OK\"}"},
        {"role": "user", "content": "hello"}
    ],
    "max_tokens": 300
}
r = httpx.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=20.0)
msg = r.json()["choices"][0]["message"]
print("content:", repr(msg.get("content")))
print("reasoning:", repr(msg.get("reasoning")))
