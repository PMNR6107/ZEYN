import os
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI
import time

api_key = os.getenv("NVIDIA_API_KEY")
client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key,
    timeout=15.0
)

test_models = [
    "meta/llama-3.3-70b-instruct",
    "nvidia/nemotron-4-340b-instruct",
    "z-ai/glm-5.3",
    "z-ai/glm-5.3-flash"
]

for m in test_models:
    t0 = time.time()
    try:
        completion = client.chat.completions.create(
            model=m,
            messages=[{"role": "user", "content": "Hello! Reply with 1 word: 'READY'."}],
            max_tokens=10
        )
        print(f"Model {m} -> OK in {time.time()-t0:.2f}s: {completion.choices[0].message.content}")
    except Exception as e:
        print(f"Model {m} -> FAILED in {time.time()-t0:.2f}s: {e}")
