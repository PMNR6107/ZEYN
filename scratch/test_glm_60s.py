import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("NVIDIA_API_KEY", "")

headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json",
}

payload = {
    "model": "z-ai/glm-5.3-flash",
    "messages": [{"role": "user", "content": "Say hello"}],
    "max_tokens": 10,
}

print("Testing z-ai/glm-5.3-flash with 60s timeout...", flush=True)
t0 = time.perf_counter()
try:
    with httpx.Client(timeout=60.0) as client:
        resp = client.post("https://integrate.api.nvidia.com/v1/chat/completions", headers=headers, json=payload)
        dt = (time.perf_counter() - t0) * 1000.0
        print(f"Status: {resp.status_code} in {dt:.2f} ms", flush=True)
        if resp.status_code == 200:
            print("Content:", resp.json()["choices"][0]["message"]["content"])
        else:
            print("Resp:", resp.text[:200])
except Exception as e:
    dt = (time.perf_counter() - t0) * 1000.0
    print(f"Failed in {dt:.2f} ms: {e}")
