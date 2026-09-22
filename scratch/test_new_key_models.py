import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip("'\"")

models = [
    "google/gemini-2.5-flash",
    "google/gemini-2.0-flash-001",
    "google/gemini-flash-1.5",
    "google/gemini-2.5-pro",
]

for m in models:
    try:
        r = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": m, "messages": [{"role": "user", "content": "Respond with JSON: {\"ok\": true}"}], "max_tokens": 50},
            timeout=15.0
        )
        print(f"Model: {m} -> HTTP {r.status_code}")
        if r.status_code == 200:
            print("  Output:", r.json()["choices"][0]["message"]["content"][:100])
        else:
            print("  Error:", r.text[:120])
    except Exception as e:
        print(f"{m} -> {e}")
