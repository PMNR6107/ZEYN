import os
import time
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
key = os.getenv("NVIDIA_API_KEY", "")

client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=key)

def call_nemo(idx):
    t0 = time.perf_counter()
    try:
        resp = client.chat.completions.create(
            model="nvidia/nemotron-3-ultra-550b-a55b",
            messages=[{"role": "user", "content": f"Ping {idx}. Say 'pong'."}],
            max_tokens=10,
            temperature=0.1,
            timeout=20.0
        )
        dt = (time.perf_counter() - t0) * 1000.0
        return idx, True, dt, resp.choices[0].message.content.strip()
    except Exception as e:
        dt = (time.perf_counter() - t0) * 1000.0
        return idx, False, dt, str(e)

print("Testing 2 concurrent calls to NVIDIA NIM...", flush=True)
with ThreadPoolExecutor(max_workers=2) as ex:
    results = list(ex.map(call_nemo, [1, 2]))

for idx, success, dt, text in results:
    print(f"Task {idx}: success={success} in {dt:.2f}ms: {text}")
