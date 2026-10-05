import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()

or_key = os.getenv("OPENROUTER_API_KEY", "")

headers = {
    "Authorization": f"Bearer {or_key}",
    "Content-Type": "application/json"
}
payload = {
    "model": "z-ai/glm-5.3-flash",
    "messages": [{"role": "user", "content": "What is 2+2? Answer in 1 word."}],
    "max_tokens": 10
}

t0 = time.time()
try:
    with httpx.Client(timeout=15.0) as client:
        r = client.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload)
        dt = time.time() - t0
        print(f"Status: {r.status_code} in {dt:.2f}s")
        if r.status_code == 200:
            print("Response:", r.json()["choices"][0]["message"]["content"])
            print("Usage:", r.json().get("usage"))
        else:
            print("Error:", r.text[:200])
except Exception as e:
    print(f"Exception: {e}")
