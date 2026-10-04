import os
import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GEMINI_API_KEY", "").strip()
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
payload = {"contents": [{"parts": [{"text": "Return exactly: GEMINI_OK"}]}]}

try:
    with httpx.Client(timeout=20.0) as client:
        r = client.post(url, json=payload)
    print("STATUS:", r.status_code)
    if r.status_code == 200:
        print("CONTENT:", r.json()["candidates"][0]["content"]["parts"][0]["text"])
    else:
        print("ERROR:", r.text[:300])
except Exception as e:
    print("EXCEPTION:", type(e).__name__, str(e))
