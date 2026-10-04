import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip()
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

models = [
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "openrouter/free",
    "qwen/qwen3.8-27b:free",
    "nvidia/nemotron-3.5-lightning:free",
    "liquid/lfm-2.5-2.6b:free",
]

for m in models:
    try:
        r = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json={
                "model": m,
                "messages": [{"role": "user", "content": "Return exactly: OK"}],
                "temperature": 0
            },
            timeout=15.0
        )
        if r.status_code == 200:
            content = r.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
            print(f"[SUCCESS] {m}: {content}")
        else:
            err = r.json().get("error", {}).get("message", "")
            print(f"[{r.status_code}] {m}: {err}")
    except Exception as e:
        print(f"[EXC] {m}: {e}")
