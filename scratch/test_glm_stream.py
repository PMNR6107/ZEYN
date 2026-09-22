import httpx
import json
import time

api_key = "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"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}
url = "https://integrate.api.nvidia.com/v1/chat/completions"

# Test 1: z-ai/glm-5.3-flash non-streaming
print("--- Testing z-ai/glm-5.3-flash ---")
t0 = time.time()
try:
    payload = {
        "model": "z-ai/glm-5.3-flash",
        "messages": [{"role": "user", "content": "Say hello in JSON: {\"reply\": \"hello\"}"}],
        "max_tokens": 100
    }
    r = httpx.post(url, headers=headers, json=payload, timeout=30.0)
    print(f"Status: {r.status_code} in {time.time()-t0:.2f}s")
    if r.status_code == 200:
        print("Response:", r.json()["choices"][0]["message"])
    else:
        print("Error:", r.text[:200])
except Exception as e:
    print("Exception:", e)

# Test 2: z-ai/glm-5.3 with stream=True
print("\n--- Testing z-ai/glm-5.3 with stream=True ---")
t0 = time.time()
try:
    payload = {
        "model": "z-ai/glm-5.3",
        "messages": [{"role": "user", "content": "Reply with JSON: {\"ok\": true}"}],
        "max_tokens": 100,
        "stream": True
    }
    with httpx.stream("POST", url, headers=headers, json=payload, timeout=60.0) as resp:
        print(f"Initial stream response: {resp.status_code} in {time.time()-t0:.2f}s")
        chunks = []
        for line in resp.iter_lines():
            if line:
                chunks.append(line)
                if len(chunks) <= 5:
                    print("Chunk:", line[:80])
        print(f"Total chunks: {len(chunks)} in {time.time()-t0:.2f}s")
except Exception as e:
    print("Stream Exception:", e)
