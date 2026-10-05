import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()

nv_key = os.getenv("NVIDIA_API_KEY", "")
mistral_key = os.getenv("MISTRAL_API_KEY", "")

models_to_test = [
    {
        "name": "GLM-5.3-Flash",
        "url": "https://integrate.api.nvidia.com/v1/chat/completions",
        "key": nv_key,
        "model": "z-ai/glm-5.3-flash"
    },
    {
        "name": "NVIDIA Nemotron 3 Ultra",
        "url": "https://integrate.api.nvidia.com/v1/chat/completions",
        "key": nv_key,
        "model": "nvidia/nemotron-3-ultra-550b-a55b"
    },
    {
        "name": "Mistral Codestral",
        "url": "https://api.mistral.ai/v1/chat/completions",
        "key": mistral_key,
        "model": "codestral-latest"
    }
]

for cfg in models_to_test:
    print(f"\nTesting {cfg['name']} ({cfg['model']})...")
    headers = {
        "Authorization": f"Bearer {cfg['key']}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": cfg["model"],
        "messages": [
            {"role": "user", "content": "Respond with 1 word: READY"}
        ],
        "temperature": 0.1,
        "max_tokens": 20
    }
    t0 = time.time()
    try:
        r = httpx.post(cfg["url"], headers=headers, json=payload, timeout=20.0)
        dt = time.time() - t0
        print(f"Status: {r.status_code} in {dt:.2f}s")
        if r.status_code == 200:
            data = r.json()
            reply = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            print(f"Reply: {reply.strip()} | Usage: {usage}")
        else:
            print("Error text:", r.text[:300])
    except Exception as e:
        print(f"Exception after {time.time()-t0:.2f}s: {e}")
