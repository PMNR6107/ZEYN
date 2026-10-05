import os
import time
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("NVIDIA_API_KEY", "")

client = OpenAI(
  base_url = "https://integrate.api.nvidia.com/v1",
  api_key = key,
  timeout = 120.0
)

print("Starting user snippet with z-ai/glm-5.3-flash...", flush=True)
t0 = time.time()
try:
    completion = client.chat.completions.create(
      model="z-ai/glm-5.3-flash",
      messages=[{"role":"system","content":"You are a helpful assistant."},{"role":"user","content":"Which number is larger, 9.11 or 9.8?"}],
      temperature=0.5,
      top_p=1,
      max_tokens=1024,
      stream=False
    )
    print(f"Completed in {time.time()-t0:.2f}s!")
    print(completion.choices[0].message.content)
except Exception as e:
    print(f"Failed after {time.time()-t0:.2f}s: {e}")
