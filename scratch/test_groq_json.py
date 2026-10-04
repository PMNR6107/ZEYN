import os
import json
import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GROQ_API_KEY", "").strip()
headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}

payload = {
    "model": "openai/gpt-oss-120b",
    "messages": [
        {
            "role": "system",
            "content": (
                "You are TaskPilot in ZEYN_AI. Propose the next browser action as a JSON object with keys: "
                "'tool_name', 'parameters', 'reasoning', 'is_done', 'completion_status'. "
                "Output ONLY valid raw JSON."
            )
        },
        {
            "role": "user",
            "content": "Goal: Fill employee profile update form with first_name='Alice'. Propose the next action as JSON."
        }
    ],
    "response_format": {"type": "json_object"},
    "max_completion_tokens": 400
}

r = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=20.0)
print("Status:", r.status_code)
if r.status_code == 200:
    msg = r.json()["choices"][0]["message"]
    content = msg.get("content")
    print("Content:", content)
    parsed = json.loads(content)
    print("Successfully parsed JSON:", parsed)
    print("Usage:", r.json().get("usage"))
else:
    print("Error:", r.text)
