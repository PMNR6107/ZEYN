import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()

nv_key = os.getenv("NVIDIA_API_KEY", "")

print("Testing z-ai/glm-5.3-flash with 60s timeout and stream=False...", flush=True)

headers = {
    "Authorization": f"Bearer {nv_key}",
    "Content-Type": "application/json"
}
payload = {
    "model": "z-ai/glm-5.3-flash",
    "messages": [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Which number is larger, 9.11 or 9.8?"}
    ],
    "temperature": 0.5,
    "top_p": 1,
    "max_tokens": 1024,
    "stream": False
}

t0 = time.time()
try:
    r = httpx.post("https://integrate.api.nvidia.com/v1/chat/completions", headers=headers, json=payload, timeout=60.0)
    print(f"Status: {r.status_code} in {time.time()-t0:.2f}s", flush=True)
    if r.status_code == 200:
        data = r.json()
        print("Reply:", data["choices"][0]["message"]["content"])
        print("Usage:", data.get("usage"))
    else:
        print("Error:", r.text[:300])
except Exception as e:
    print(f"Exception after {time.time()-t0:.2f}s: {e}", flush=True)
