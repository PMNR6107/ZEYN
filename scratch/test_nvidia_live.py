import httpx
import json

api_key = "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"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

# 1. Query NVIDIA models endpoint to verify exact model ID
try:
    r = httpx.get("https://integrate.api.nvidia.com/v1/models", headers=headers, timeout=20.0)
    print("Models endpoint HTTP:", r.status_code)
    if r.status_code == 200:
        models = [m["id"] for m in r.json().get("data", [])]
        glm_models = [m for m in models if "glm" in m.lower()]
        print("GLM models on NVIDIA:", glm_models)
        if not glm_models:
            print("Sample models:", models[:10])
except Exception as e:
    print("Models query failed:", e)

# 2. Test z-ai/glm-5.3 with 60s timeout
url = "https://integrate.api.nvidia.com/v1/chat/completions"
payload = {
    "model": "z-ai/glm-5.3",
    "messages": [
        {"role": "user", "content": "Return a raw JSON object: {\"status\": \"SUCCESS\", \"reasoning\": \"NVIDIA GLM-5.3 verified\"}"}
    ],
    "temperature": 0.2,
    "max_tokens": 200
}

try:
    print("\nSending completion request to z-ai/glm-5.3 (timeout=60s)...")
    r = httpx.post(url, headers=headers, json=payload, timeout=60.0)
    print("Status:", r.status_code)
    if r.status_code == 200:
        msg = r.json()["choices"][0]["message"]
        print("Response content:", msg.get("content"))
        if "reasoning_content" in msg or "reasoning" in msg:
            print("Reasoning content present:", bool(msg.get("reasoning_content") or msg.get("reasoning")))
        print("Usage:", r.json().get("usage"))
    else:
        print("Error:", r.text[:300])
except Exception as e:
    print("Completion request failed:", e)
