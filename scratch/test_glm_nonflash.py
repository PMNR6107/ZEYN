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
    "model": "z-ai/glm-5.3",
    "messages": [{"role": "user", "content": "hi"}],
    "max_tokens": 10,
}

print("Testing z-ai/glm-5.3 (non-flash)...", flush=True)
t0 = time.time()
try:
    with httpx.Client(timeout=15.0) as client:
        resp = client.post("https://integrate.api.nvidia.com/v1/chat/completions", headers=headers, json=payload)
        print("Status:", resp.status_code, f"after {time.time()-t0:.2f}s", flush=True)
        if resp.status_code == 200:
            print(resp.json())
        else:
            print(resp.text[:200])
except Exception as e:
    print(f"Error after {time.time()-t0:.2f}s: {e}")
