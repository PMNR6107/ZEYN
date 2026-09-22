from openai import OpenAI
import time

api_key = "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"
client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key,
    timeout=120.0
)

print("Starting streaming request for z-ai/glm-5.3...")
t0 = time.time()
try:
    response = client.chat.completions.create(
        model="z-ai/glm-5.3",
        messages=[
            {"role": "user", "content": "What is 2+2? Answer in 1 word."}
        ],
        stream=True,
        max_tokens=50
    )
    first_chunk = True
    full_text = ""
    for chunk in response:
        if first_chunk:
            print(f"Time to first chunk: {time.time()-t0:.2f}s")
            first_chunk = False
        delta = chunk.choices[0].delta if chunk.choices else None
        if delta:
            content = getattr(delta, "content", "") or ""
            reasoning = getattr(delta, "reasoning_content", "") or getattr(delta, "reasoning", "") or ""
            if reasoning:
                print(f"[REASONING]: {reasoning[:40]}")
            if content:
                full_text += content
                print(f"[CONTENT]: {content}")
    print(f"\nCompleted in {time.time()-t0:.2f}s! Final content: {full_text}")
except Exception as e:
    print(f"Failed in {time.time()-t0:.2f}s: {e}")
