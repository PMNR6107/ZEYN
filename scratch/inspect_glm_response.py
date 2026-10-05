import os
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
    "messages": [
        {"role": "user", "content": "Hello! Give a one sentence greeting."}
    ],
    "max_tokens": 100,
}

with httpx.Client(timeout=45.0) as client:
    resp = client.post("https://integrate.api.nvidia.com/v1/chat/completions", headers=headers, json=payload)
    print("Full response JSON:")
    print(resp.json())
