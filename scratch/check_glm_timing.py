import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()

nv_key = os.getenv("NVIDIA_API_KEY", "")

headers = {
    "Authorization": f"Bearer {nv_key}",
    "Content-Type": "application/json"
}
payload = {
    "model": "z-ai/glm-5.3-flash",
    "messages": [{"role": "user", "content": "Say 'OK'"}],
    "max_tokens": 10
}

t0 = time.time()
try:
    with httpx.Client(timeout=45.0) as client:
        r = client.post("https://integrate.api.nvidia.com/v1/chat/completions", headers=headers, json=payload)
        dt = time.time() - t0
        print(f"Status: {r.status_code} in {dt:.2f}s")
        if r.status_code == 200:
            print("Response:", r.json()["choices"][0]["message"]["content"])
        else:
            print("Response text:", r.text[:300])
except httpx.TimeoutException:
    print(f"HTTPX TIMEOUT: Endpoint took longer than {time.time()-t0:.2f}s")
except Exception as e:
    print("Error:", type(e), e)
