import os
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
    "messages": [{"role": "user", "content": "hi"}],
    "max_tokens": 10
}

try:
    with httpx.Client(timeout=10.0) as client:
        r = client.post("https://integrate.api.nvidia.com/v1/chat/completions", headers=headers, json=payload)
        print("Status:", r.status_code)
        print("Response:", r.text[:300])
except httpx.TimeoutException:
    print("HTTPX TIMEOUT: Endpoint took longer than 10.0s")
except Exception as e:
    print("Error:", type(e), e)
