import os
import httpx
import time
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("MISTRAL_API_KEY", "").strip("'\"")
print(f"Testing Mistral API Key: {key[:8]}...{key[-6:] if key else ''}")

headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}

# 1. Test listing models
print("\n--- Listing Models ---")
try:
    resp = httpx.get("https://api.mistral.ai/v1/models", headers=headers, timeout=10)
    print("Status:", resp.status_code)
    if resp.status_code == 200:
        models = resp.json().get("data", [])
        print(f"Found {len(models)} models:")
        for m in sorted([m["id"] for m in models]):
            print("  -", m)
    else:
        print("Error:", resp.text)
except Exception as e:
    print("Error:", e)

# 2. Test chat completion
print("\n--- Testing Chat Completion ---")
payload = {
    "model": "mistral-small-latest",
    "messages": [
        {"role": "user", "content": "Respond with 'MISTRAL_READY'"}
    ],
    "max_tokens": 20
}
t0 = time.time()
try:
    resp = httpx.post("https://api.mistral.ai/v1/chat/completions", headers=headers, json=payload, timeout=10)
    print(f"Status: {resp.status_code} in {time.time() - t0:.2f}s")
    if resp.status_code == 200:
        data = resp.json()
        print("Response:", data["choices"][0]["message"]["content"])
        print("Usage:", data.get("usage"))
    else:
        print("Error:", resp.text)
except Exception as e:
    print("Error:", e)
