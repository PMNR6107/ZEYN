import os
import httpx
from dotenv import load_dotenv

load_dotenv()

or_key = os.getenv("OPENROUTER_API_KEY", "")

headers = {
    "Authorization": f"Bearer {or_key}",
}

try:
    r = httpx.get("https://openrouter.ai/api/v1/models", headers=headers, timeout=10.0)
    if r.status_code == 200:
        models = [m["id"] for m in r.json().get("data", [])]
        glm_models = [m for m in models if "glm" in m.lower()]
        print("GLM models on OpenRouter:", glm_models)
    else:
        print("OpenRouter error:", r.text[:200])
except Exception as e:
    print("OpenRouter query failed:", e)
