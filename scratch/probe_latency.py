import os
import time
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

nvidia_key = os.getenv("NVIDIA_API_KEY", "")
mistral_key = os.getenv("MISTRAL_API_KEY", "")

# 1. Mistral
print("\n--- PROBING MISTRAL CODESTRAL ---")
try:
    c = OpenAI(base_url="https://api.mistral.ai/v1", api_key=mistral_key, timeout=15.0)
    t0 = time.perf_counter()
    resp = c.chat.completions.create(
        model="codestral-latest",
        messages=[{"role": "user", "content": "Respond only with: OK"}],
        max_tokens=10
    )
    t1 = time.perf_counter()
    latency_ms = (t1 - t0) * 1000.0
    print(f"MISTRAL SUCCESS! Latency: {latency_ms:.2f} ms | Output: {resp.choices[0].message.content.strip()} | Tokens: {resp.usage.total_tokens}")
except Exception as e:
    print(f"MISTRAL FAILED: {e}")

# 2. Nemotron
print("\n--- PROBING NVIDIA NEMOTRON ---")
try:
    c = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=nvidia_key, timeout=15.0)
    t0 = time.perf_counter()
    resp = c.chat.completions.create(
        model="nvidia/nemotron-3-ultra-550b-a55b",
        messages=[{"role": "user", "content": "Respond only with: OK"}],
        max_tokens=10
    )
    t1 = time.perf_counter()
    latency_ms = (t1 - t0) * 1000.0
    print(f"NEMOTRON SUCCESS! Latency: {latency_ms:.2f} ms | Output: {resp.choices[0].message.content.strip()} | Tokens: {resp.usage.total_tokens}")
except Exception as e:
    print(f"NEMOTRON FAILED: {e}")

# 3. GLM-5.3-Flash
print("\n--- PROBING GLM-5.3-FLASH ---")
try:
    c = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=nvidia_key, timeout=15.0)
    t0 = time.perf_counter()
    resp = c.chat.completions.create(
        model="z-ai/glm-5.3-flash",
        messages=[{"role": "user", "content": "Respond only with: OK"}],
        max_tokens=10
    )
    t1 = time.perf_counter()
    latency_ms = (t1 - t0) * 1000.0
    print(f"GLM-5.3-FLASH SUCCESS! Latency: {latency_ms:.2f} ms | Output: {resp.choices[0].message.content.strip()} | Tokens: {resp.usage.total_tokens}")
except Exception as e:
    print(f"GLM-5.3-FLASH FAILED: {e}")
