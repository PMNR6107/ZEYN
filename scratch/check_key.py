import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip("'\"")
headers = {"Authorization": f"Bearer {key}"}

for attempt in range(3):
    try:
        resp = httpx.get("https://openrouter.ai/api/v1/auth/key", headers=headers, timeout=25.0)
        print("Key status:", resp.status_code)
        data = resp.json()
        print("Usage:", data.get("data", {}).get("usage"))
        print("Limit remaining:", data.get("data", {}).get("limit_remaining"))
        print("Is free tier:", data.get("data", {}).get("is_free_tier"))
        break
    except Exception as e:
        print(f"Attempt {attempt+1} failed: {e}")
