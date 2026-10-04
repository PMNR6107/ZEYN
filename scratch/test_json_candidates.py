import os
import json
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY", "").strip()
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

system_prompt = (
    "You are TaskPilot in ZEYN_AI. Propose the next browser action as a JSON object with keys: "
    "'tool_name', 'parameters', 'reasoning', 'is_done', 'completion_status'. "
    "Output ONLY valid raw JSON. No explanation, no markdown backticks."
)
user_prompt = "Goal: Update employee 1001 to department Engineering. Step 0 (starting). Allowed tools: ['OPEN_PAGE', 'TYPE', 'CLICK', 'NONE']."

free_models = [
    "openrouter/free",
    "liquid/lfm-2.5-2.6b:free",
    "cohere/north-mini-code:free",
    "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
]

for model in free_models:
    print(f"\n--- Testing {model} ---")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.1,
        "max_tokens": 150
    }
    try:
        r = httpx.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=20.0)
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            resp_json = r.json()
            content = resp_json.get("choices", [{}])[0].get("message", {}).get("content", "")
            usage = resp_json.get("usage", {})
            print(f"Content: {repr(content[:200])}")
            print(f"Usage: {usage.get('total_tokens')} tokens")
        else:
            print(f"Error: {r.json().get('error', {}).get('message', r.text[:100])}")
    except Exception as e:
        print(f"Exception: {e}")
