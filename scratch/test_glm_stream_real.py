import time
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("NVIDIA_API_KEY", "")

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key,
    timeout=90.0
)

print(f"Testing OpenAI client with NVIDIA key ({api_key[:12]}...)...", flush=True)
t0 = time.time()
try:
    response = client.chat.completions.create(
        model="z-ai/glm-5.3",
        messages=[{"role": "user", "content": "Respond with single word: READY"}],
        stream=True
    )
    print(f"Connected to stream in {time.time() - t0:.2f}s! Reading stream chunks...", flush=True)
    chunks_read = 0
    full_text = ""
    for chunk in response:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        if hasattr(delta, "reasoning_content") and delta.reasoning_content:
            if chunks_read == 0:
                print(f"First reasoning token in {time.time() - t0:.2f}s", flush=True)
            chunks_read += 1
        elif delta.content:
            if chunks_read == 0:
                print(f"First content token in {time.time() - t0:.2f}s", flush=True)
            full_text += delta.content
            chunks_read += 1
        if chunks_read >= 20:
            break
    print(f"SUCCESS: Read {chunks_read} chunks. Full response snippet: {full_text}", flush=True)
except Exception as e:
    print(f"FAILURE after {time.time() - t0:.2f}s: {type(e)} -> {e}", flush=True)
