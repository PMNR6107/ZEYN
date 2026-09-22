import os
import httpx
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

for m in ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-flash-latest"]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": "Reply with JSON: {\"status\": \"ok\"}"}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    resp = httpx.post(url, json=payload, timeout=15.0)
    print(m, resp.status_code, resp.text[:120])
