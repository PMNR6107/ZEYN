import os
import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("OPENROUTER_API_KEY", "").strip()
headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}
payload = {
    "model": "google/gemini-2.5-flash",
    "messages": [
        {"role": "user", "content": "Return exactly: GEMINI_OK"}
    ],
    "temperature": 0.0
}

try:
    with httpx.Client(timeout=25.0) as client:
        resp = client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload
        )
    if resp.status_code == 200:
        data = resp.json()
        content = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage", {})
        print("RESPONSE_STATUS:", resp.status_code)
        print("RESPONSE_CONTENT:", content)
        print("USAGE_PROMPT_TOKENS:", usage.get("prompt_tokens"))
        print("USAGE_COMPLETION_TOKENS:", usage.get("completion_tokens"))
        print("USAGE_TOTAL_TOKENS:", usage.get("total_tokens"))
    else:
        print("ERROR_HTTP:", resp.status_code)
        print("ERROR_BODY:", resp.text)
except Exception as e:
    print("EXCEPTION:", type(e).__name__, str(e))
