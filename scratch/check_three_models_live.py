"""
Test live availability and responsiveness of the 3 configured models:
1. Mistral Codestral (via Mistral AI API)
2. NVIDIA Nemotron (via NVIDIA NIM API)
3. GLM-5.3-Flash (via NVIDIA NIM API)
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

from openai import OpenAI

def test_models():
    nvidia_key = os.getenv("NVIDIA_API_KEY", "")
    mistral_key = os.getenv("MISTRAL_API_KEY", "")
    
    print(f"NVIDIA API Key present: {bool(nvidia_key)} (length: {len(nvidia_key)})")
    print(f"Mistral API Key present: {bool(mistral_key)} (length: {len(mistral_key)})")

    # 1. Test GLM-5.3-Flash on NVIDIA NIM
    print("\n--- Testing Model 3: GLM-5.3-Flash on NVIDIA NIM ---")
    try:
        client_nv = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=nvidia_key
        )
        resp_glm = client_nv.chat.completions.create(
            model="z-ai/glm-5.3-flash",
            messages=[{"role": "user", "content": "Respond with the single word: READY"}],
            max_tokens=20,
            temperature=0.1
        )
        print("GLM-5.3-Flash Response:", resp_glm.choices[0].message.content.strip())
        print("GLM-5.3-Flash SUCCESS!")
    except Exception as e:
        print("GLM-5.3-Flash ERROR:", e)

    # 2. Test Nemotron on NVIDIA NIM
    print("\n--- Testing Model 2: Nemotron on NVIDIA NIM ---")
    nemotron_models = [
        "nvidia/nemotron-3-ultra-550b-a55b",
        "nvidia/llama-3.1-nemotron-70b-instruct",
        "nvidia/nemotron-4-340b-instruct"
    ]
    for model_id in nemotron_models:
        try:
            print(f"Trying Nemotron model: {model_id}...")
            resp_nemo = client_nv.chat.completions.create(
                model=model_id,
                messages=[{"role": "user", "content": "Respond with the single word: READY"}],
                max_tokens=20,
                temperature=0.1
            )
            print(f"{model_id} Response:", resp_nemo.choices[0].message.content.strip())
            print(f"{model_id} SUCCESS!")
            break
        except Exception as e:
            print(f"{model_id} ERROR:", e)

    # 3. Test Mistral Codestral on Mistral AI
    print("\n--- Testing Model 1: Mistral Codestral on Mistral API ---")
    try:
        client_mistral = OpenAI(
            base_url="https://api.mistral.ai/v1",
            api_key=mistral_key
        )
        resp_mistral = client_mistral.chat.completions.create(
            model="codestral-latest",
            messages=[{"role": "user", "content": "Respond with the single word: READY"}],
            max_tokens=20,
            temperature=0.1
        )
        print("Mistral Codestral Response:", resp_mistral.choices[0].message.content.strip())
        print("Mistral Codestral SUCCESS!")
    except Exception as e:
        print("Mistral Codestral (api.mistral.ai) ERROR:", e)
        # Try fallback via OpenRouter if configured
        or_key = os.getenv("OPENROUTER_API_KEY", "")
        if or_key:
            print("Trying Codestral via OpenRouter...")
            try:
                client_or = OpenAI(
                    base_url="https://openrouter.ai/api/v1",
                    api_key=or_key
                )
                resp_or = client_or.chat.completions.create(
                    model="mistralai/codestral-2501",
                    messages=[{"role": "user", "content": "Respond with the single word: READY"}],
                    max_tokens=20,
                )
                print("Mistral Codestral (OpenRouter) Response:", resp_or.choices[0].message.content.strip())
                print("Mistral Codestral via OpenRouter SUCCESS!")
            except Exception as e_or:
                print("OpenRouter Codestral ERROR:", e_or)

if __name__ == "__main__":
    test_models()
