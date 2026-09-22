import requests
import json
import time

api_key = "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"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

url = "https://integrate.api.nvidia.com/v1/chat/completions"

models = ["z-ai/glm-5.3-flash", "z-ai/glm-5.3"]

for m in models:
    payload = {
        "model": m,
        "messages": [
            {"role": "user", "content": "What is 2+2? Answer in 1 word."}
        ],
        "temperature": 0.2,
        "max_tokens": 50
    }
    print(f"\n[Testing {m}]...")
    t0 = time.time()
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=60.0)
        print(f"Status: {r.status_code} in {time.time()-t0:.2f}s")
        if r.status_code == 200:
            data = r.json()
            print("Choice:", data["choices"][0]["message"])
            print("Usage:", data.get("usage"))
            break
        else:
            print("Error:", r.text[:300])
    except Exception as e:
        print(f"Exception in {time.time()-t0:.2f}s: {e}")
