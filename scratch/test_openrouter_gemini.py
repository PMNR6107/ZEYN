import urllib.request
import json
import os
import time
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip("'\"")

url = "https://openrouter.ai/api/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}

# 1. Test google/gemini-2.5-flash
for model in ["google/gemini-2.5-flash", "google/gemini-3.6-flash"]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Respond with 1 word: READY"}]
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    print(f"Testing OpenRouter model: {model}...", flush=True)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            elapsed = time.time() - t0
            print(f"SUCCESS: HTTP {resp.status} in {elapsed:.2f}s!", flush=True)
            data = json.loads(resp.read().decode("utf-8"))
            print("Content:", data["choices"][0]["message"]["content"])
            print("Usage:", data.get("usage"))
            break
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.read().decode('utf-8')[:250]}", flush=True)
    except Exception as e:
        print(f"Error: {e}", flush=True)
