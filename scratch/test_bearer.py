import os
import httpx
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("GEMINI_API_KEY")
print("Token prefix:", token[:10])

# Test 1: Bearer token against Google Generative Language API
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}
url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
payload = {
    "contents": [{"parts": [{"text": "Hello, respond with {\"ok\": true}"}]}]
}

try:
    resp = httpx.post(url, headers=headers, json=payload, timeout=10.0)
    print("Bearer Test Status:", resp.status_code)
    print("Bearer Test Response:", resp.text[:200])
except Exception as e:
    print("Bearer Test Exception:", e)

# Test 2: Token info
try:
    resp2 = httpx.get(f"https://oauth2.googleapis.com/tokeninfo?access_token={token}", timeout=10.0)
    print("Tokeninfo Status:", resp2.status_code)
    print("Tokeninfo Response:", resp2.text[:200])
except Exception as e:
    print("Tokeninfo Exception:", e)
