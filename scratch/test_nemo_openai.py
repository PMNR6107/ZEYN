import os
import time
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
key = os.getenv("NVIDIA_API_KEY", "")

import sys
sys.path.insert(0, ".")
from src.zeyn.gateway.multi_model import MultiModelGateway

client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=key)

print("Testing OpenAI client with NVIDIA Nemotron 3 Ultra and full system prompt...", flush=True)
t0 = time.perf_counter()
try:
    resp = client.chat.completions.create(
        model="nvidia/nemotron-3-ultra-550b-a55b",
        messages=[
            {"role": "system", "content": MultiModelGateway.SYSTEM_PROMPT},
            {"role": "user", "content": "Schedule a meeting with Rahul tomorrow at 10 AM for 30 minutes."}
        ],
        temperature=0.1,
        max_tokens=1000
    )
    dt = (time.perf_counter() - t0) * 1000.0
    print(f"Nemotron OpenAI client SUCCESS in {dt:.2f} ms!")
    print("Content:", resp.choices[0].message.content[:200])
    print("Usage:", resp.usage)
except Exception as e:
    dt = (time.perf_counter() - t0) * 1000.0
    print(f"Nemotron OpenAI client FAILED in {dt:.2f} ms: {e}")
