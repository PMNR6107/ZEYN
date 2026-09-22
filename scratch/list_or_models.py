import os
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip("'\"")

r = httpx.get("https://openrouter.ai/api/v1/models")
data = r.json().get("data", [])
free_models = [m["id"] for m in data if ":free" in m["id"] or "free" in m.get("pricing", {}).get("prompt", "")]
print("Free models found:", len(free_models))
print("Sample free models:", free_models[:15])

gemini_models = [m["id"] for m in data if "gemini" in m["id"].lower()]
print("\nAll Gemini models on OpenRouter:", gemini_models)
