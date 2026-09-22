import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip("'\"")
print(f"Key loaded, length={len(key)}, prefix={key[:12]}")

models = [
    "google/gemini-2.5-flash",
    "google/gemini-2.0-flash-001",
    "google/gemini-flash-1.5",
]

for model in models:
    try:
        r = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role": "user", "content": "Return json: {\"ok\": true}"}], "max_tokens": 50},
            timeout=10.0
        )
        print(f"Model: {model} -> Status: {r.status_code}")
        if r.status_code == 200:
            print("Response:", r.json()["choices"][0]["message"]["content"])
        else:
            print("Error:", r.text[:150])
    except Exception as e:
        print(f"Exception for {model}: {e}")
