import os
import httpx
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
resp = httpx.get(url)
models = resp.json().get("models", [])

for m in models:
    name = m["name"].replace("models/", "")
    if "generateContent" in m.get("supportedGenerationMethods", []):
        gen_url = f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent?key={api_key}"
        payload = {"contents": [{"parts": [{"text": "Hi"}]}]}
        try:
            r = httpx.post(gen_url, json=payload, timeout=5.0)
            if r.status_code == 200:
                print(f"SUCCESS with model: {name}")
                break
            else:
                err = r.json().get("error", {}).get("message", "")[:80]
                print(f"{name}: {r.status_code} - {err}")
        except Exception as e:
            print(f"{name}: error {e}")
