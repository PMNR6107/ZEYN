import os
import httpx
import time
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("MISTRAL_API_KEY", "").strip("'\"")
headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}

test_models = [
    "ministral-3b-latest",
    "ministral-8b-latest",
    "codestral-latest",
    "mistral-small-latest",
    "mistral-medium-latest"
]

print("Testing Mistral models for chat completion:")
for m in test_models:
    payload = {
        "model": m,
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 5
    }
    try:
        resp = httpx.post("https://api.mistral.ai/v1/chat/completions", headers=headers, json=payload, timeout=10)
        print(f"Model: {m:<25} | Status: {resp.status_code}")
        if resp.status_code == 200:
            print("  Success! Response:", resp.json()["choices"][0]["message"]["content"])
        else:
            print("  Error:", resp.text[:120])
    except Exception as e:
        print("  Exception:", e)
    time.sleep(1.0)
