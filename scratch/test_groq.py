import os
import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GROQ_API_KEY", "").strip()
headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}

# 1. Check available models
try:
    r = httpx.get("https://api.groq.com/openai/v1/models", headers=headers, timeout=10.0)
    print("Models status:", r.status_code)
    if r.status_code == 200:
        models = [m["id"] for m in r.json().get("data", [])]
        print("Available Groq models:", models[:15])
    else:
        print("Models error:", r.text[:200])
except Exception as e:
    print("Models exception:", e)

# 2. Test chat completion
try:
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "user", "content": "Return exactly: GROQ_OK"}
        ],
        "temperature": 0.0,
        "max_tokens": 10
    }
    r = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=15.0)
    print("Chat status:", r.status_code)
    if r.status_code == 200:
        data = r.json()
        print("Response:", data["choices"][0]["message"]["content"])
        print("Usage:", data.get("usage"))
    else:
        print("Chat error:", r.text[:200])
except Exception as e:
    print("Chat exception:", e)
