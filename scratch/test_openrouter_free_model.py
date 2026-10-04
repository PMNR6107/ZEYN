import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip()
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
payload = {
    "model": "google/gemma-4-26b-a4b-it:free",
    "messages": [{"role": "user", "content": "Return exactly: GEMINI_OK"}],
    "temperature": 0.0
}
with httpx.Client(timeout=25.0) as client:
    r = client.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload)
print("Status:", r.status_code)
if r.status_code == 200:
    print("Content:", r.json()["choices"][0]["message"]["content"].strip())
else:
    print("Error:", r.text[:200])
