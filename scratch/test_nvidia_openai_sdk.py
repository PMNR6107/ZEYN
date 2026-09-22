from openai import OpenAI
import time

client = OpenAI(
  base_url = "https://integrate.api.nvidia.com/v1",
  api_key = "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"
)

print("Sending completion request with OpenAI client...")
t0 = time.time()
try:
    completion = client.chat.completions.create(
      model="z-ai/glm-5.3",
      messages=[
          {"role":"system","content":"You are a helpful assistant."},
          {"role":"user","content":"Which number is larger, 9.11 or 9.8?"}
      ],
      temperature=0.5,
      top_p=1,
      max_tokens=1024,
      stream=False
    )
    print(f"Success in {time.time()-t0:.2f}s!")
    print("Message:", completion.choices[0].message)
except Exception as e:
    print(f"Failed in {time.time()-t0:.2f}s: {e}")
