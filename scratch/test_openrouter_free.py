import os
import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("OPENROUTER_API_KEY", "").strip()
headers = {"Authorization": f"Bearer {key}"}

# Test free model on openrouter
models = ["google/gemini-2.5-flash:free", "google/gemini-2.0-flash-exp:free", "google/gemini-flash-1.5:free"]
for m in models:
    payload = {
        "model": m,
        "messages": [{"role": "user", "content": "Return exactly: GEMINI_OK"}]
    }
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload)
        print(f"Model: {m} -> Status: {resp.status_code}")
        if resp.status_code == 200:
            print("  Content:", resp.json()["choices"][0]["message"]["content"].strip())
            break
        else:
            print("  Error:", resp.text[:150])
    except Exception as e:
        print("  Exception:", e)
