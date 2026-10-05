import os
import time
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

nv_key = os.getenv("NVIDIA_API_KEY", "")
client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=nv_key,
    timeout=60.0
)

print("Connecting to z-ai/glm-5.3-flash with stream=True...", flush=True)
t0 = time.time()
try:
    stream = client.chat.completions.create(
        model="z-ai/glm-5.3-flash",
        messages=[{"role": "user", "content": "What is 2+2? Answer in 1 word."}],
        max_tokens=50,
        stream=True
    )
    print(f"Stream object obtained in {time.time()-t0:.2f}s! Reading chunks...", flush=True)
    full_reasoning = ""
    full_content = ""
    for chunk in stream:
        if not chunk.choices:
            continue
        d = chunk.choices[0].delta
        if hasattr(d, "reasoning_content") and d.reasoning_content:
            full_reasoning += d.reasoning_content
        if d.content:
            full_content += d.content
            print(d.content, end="", flush=True)
    print(f"\nCompleted in {time.time()-t0:.2f}s! Reasoning length: {len(full_reasoning)}, Content: {full_content}", flush=True)
except Exception as e:
    print(f"Stream error after {time.time()-t0:.2f}s: {e}", flush=True)
