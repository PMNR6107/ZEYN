import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip("'\"")

candidates = [
    "google/gemini-2.0-flash-exp:free",
    "google/gemini-flash-1.5-8b:free",
    "google/gemini-2.0-flash-thinking-exp:free",
    "google/gemini-2.5-flash",
]

for model in candidates:
    try:
        r = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role": "user", "content": "Return json: {\"ok\": true}"}], "max_tokens": 50},
            timeout=15.0
        )
        print(f"{model} -> Status: {r.status_code}")
        if r.status_code == 200:
            print("  Response:", r.json()["choices"][0]["message"]["content"][:100])
        else:
            print("  Error:", r.text[:120])
    except Exception as e:
        print(f"{model} -> Exception: {e}")
