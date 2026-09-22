import urllib.request
import json
import time

api_key = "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"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
    "User-Agent": "ZEYN_AI/1.0"
}

url = "https://integrate.api.nvidia.com/v1/chat/completions"
models = ["z-ai/glm-5.3-flash", "z-ai/glm-5.3"]

for m in models:
    payload = json.dumps({
        "model": m,
        "messages": [
            {"role": "user", "content": "What is 2+2? Answer in 1 word."}
        ],
        "temperature": 0.2,
        "max_tokens": 50
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    print(f"\n[Testing {m} via urllib]...")
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=40.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"Status: {resp.status} in {time.time()-t0:.2f}s")
            print("Message:", data["choices"][0]["message"])
            print("Usage:", data.get("usage"))
            break
    except Exception as e:
        print(f"Failed in {time.time()-t0:.2f}s: {e}")
