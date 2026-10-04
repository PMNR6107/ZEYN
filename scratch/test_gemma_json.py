import os
import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("OPENROUTER_API_KEY", "").strip()
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
payload = {
    "model": "google/gemma-4-26b-a4b-it:free",
    "messages": [
        {"role": "system", "content": "You must return ONLY a JSON object with keys: 'tool_name' (str), 'parameters' (dict), 'reasoning' (str), 'is_done' (bool), and 'completion_status' (str or null)."},
        {"role": "user", "content": "Goal: Fill employee profile update form. Propose the next action as JSON."}
    ],
    "response_format": {"type": "json_object"},
    "temperature": 0.2,
    "max_tokens": 300
}

with httpx.Client(timeout=25.0) as client:
    resp = client.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload)

print("Status:", resp.status_code)
if resp.status_code == 200:
    data = resp.json()
    print("Content:", data["choices"][0]["message"]["content"])
    print("Usage:", data.get("usage"))
else:
    print("Error:", resp.text)
