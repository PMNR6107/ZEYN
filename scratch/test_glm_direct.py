import os
import sys
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI

key = os.getenv("NVIDIA_API_KEY", "")
print(f"Testing GLM-5.3-Flash with key length {len(key)}...", flush=True)

try:
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=key,
        timeout=15.0
    )
    res = client.chat.completions.create(
        model="z-ai/glm-5.3-flash",
        messages=[{"role": "user", "content": "Say hello"}],
        max_tokens=20
    )
    print("Result:", res.choices[0].message.content, flush=True)
except Exception as e:
    print("Error:", type(e), e, flush=True)
