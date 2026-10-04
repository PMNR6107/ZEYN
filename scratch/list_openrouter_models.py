import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip()
r = httpx.get("https://openrouter.ai/api/v1/models", headers={"Authorization": f"Bearer {key}"})
if r.status_code == 200:
    data = r.json().get("data", [])
    free_models = [m["id"] for m in data if m.get("pricing", {}).get("prompt") == "0" and m.get("pricing", {}).get("completion") == "0"]
    print(f"Total models: {len(data)}, Free models: {len(free_models)}")
    gemini_models = [m["id"] for m in data if "gemini" in m["id"].lower()]
    print("Gemini models on OpenRouter:", gemini_models[:15])
    print("Sample free models:", free_models[:15])
