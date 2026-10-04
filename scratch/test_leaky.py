import time
import httpx
import os
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GROQ_API_KEY", "").strip("'\"")
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
payload = {"model": "openai/gpt-oss-120b", "messages": [{"role": "user", "content": "hi"}]}

print("Waiting 35s...")
time.sleep(35)
resp = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=15)
print("Status:", resp.status_code)
print("Response:", resp.text[:400])
