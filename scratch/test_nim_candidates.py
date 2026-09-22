from openai import OpenAI
import httpx
import time

api_key = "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"
headers = {"Authorization": f"Bearer {api_key}"}

r = httpx.get("https://integrate.api.nvidia.com/v1/models", headers=headers, timeout=15.0)
models = [m["id"] for m in r.json().get("data", [])]
print(f"Total models available: {len(models)}")

# Filter some active popular models
candidates = [m for m in models if any(k in m.lower() for k in ["glm", "mistral", "llama", "deepseek", "qwen"])]
print("Sample candidate models:", candidates[:20])

client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=api_key, timeout=10.0)

for m in candidates[:8]:
    t0 = time.time()
    try:
        c = client.chat.completions.create(
            model=m,
            messages=[{"role": "user", "content": "Hi"}],
            max_tokens=5
        )
        print(f"[SUCCESS] {m} in {time.time()-t0:.2f}s: {c.choices[0].message.content}")
        break
    except Exception as e:
        print(f"[FAIL] {m} in {time.time()-t0:.2f}s: {str(e)[:100]}")
