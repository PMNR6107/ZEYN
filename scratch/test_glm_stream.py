import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("NVIDIA_API_KEY", "")

headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json",
    "Accept": "text/event-stream"
}

payload = {
    "model": "z-ai/glm-5.3-flash",
    "messages": [{"role": "user", "content": "hi"}],
    "max_tokens": 10,
    "stream": True
}

print("Testing z-ai/glm-5.3-flash with streaming...", flush=True)
t0 = time.time()
try:
    with httpx.Client(timeout=20.0) as client:
        with client.stream("POST", "https://integrate.api.nvidia.com/v1/chat/completions", headers=headers, json=payload) as resp:
            print("Status:", resp.status_code, f"after {time.time()-t0:.2f}s", flush=True)
            for line in resp.iter_lines():
                if line:
                    print("Line:", line[:100], flush=True)
                    break
except Exception as e:
    print(f"Error after {time.time()-t0:.2f}s: {e}")
