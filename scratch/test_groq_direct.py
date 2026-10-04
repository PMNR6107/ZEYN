import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GROQ_API_KEY", "").strip("'\"")
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
payload = {
    "model": "openai/gpt-oss-120b",
    "messages": [
        {"role": "system", "content": "You are TaskPilot in ZEYN_AI. Keep reasoning brief."},
        {"role": "user", "content": "Goal: Update employee 1001. Current state: opened page."}
    ],
    "max_completion_tokens": 180
}
resp = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=15)
print("Status:", resp.status_code)
print("Headers:")
for k, v in resp.headers.items():
    if "ratelimit" in k or "retry" in k:
        print(f"  {k}: {v}")
print("Body:", resp.text[:400])
