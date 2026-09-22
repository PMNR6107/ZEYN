import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY")

url = "https://openrouter.ai/api/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json",
}

# Test with explicit low max_tokens
models = [
    "google/gemini-2.5-flash",
    "google/gemini-2.0-flash-exp:free",
    "google/gemini-flash-1.5",
    "meta-llama/llama-3.3-70b-instruct:free"
]

for m in models:
    payload = {
        "model": m,
        "messages": [
            {"role": "user", "content": "Respond with JSON only: {\"status\": \"verified_live_call\"}"}
        ],
        "max_tokens": 500
    }
    try:
        resp = httpx.post(url, headers=headers, json=payload, timeout=15.0)
        print(f"Model {m}: Status {resp.status_code}")
        if resp.status_code == 200:
            print("SUCCESS! Content:", resp.json()["choices"][0]["message"]["content"])
            break
        else:
            print("Error body:", resp.text[:200])
    except Exception as e:
        print(f"Error for {m}: {e}")
