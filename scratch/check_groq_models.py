import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GROQ_API_KEY", "").strip("'\"")
resp = httpx.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {key}"})
data = resp.json()
print("Available Groq Models:")
for m in sorted(m["id"] for m in data.get("data", [])):
    print(" -", m)
