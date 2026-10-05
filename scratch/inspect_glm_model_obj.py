import os
import httpx
from dotenv import load_dotenv

load_dotenv()

nv_key = os.getenv("NVIDIA_API_KEY", "")
headers = {"Authorization": f"Bearer {nv_key}"}

r = httpx.get("https://integrate.api.nvidia.com/v1/models", headers=headers, timeout=10.0)
if r.status_code == 200:
    for m in r.json().get("data", []):
        if "glm" in m["id"].lower():
            print(m)
