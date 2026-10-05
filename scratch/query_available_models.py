import os
import httpx
from dotenv import load_dotenv

load_dotenv()

nv_key = os.getenv("NVIDIA_API_KEY", "")
mistral_key = os.getenv("MISTRAL_API_KEY", "")

# 1. NVIDIA Models List
print("--- Querying NVIDIA NIM models ---")
try:
    headers = {"Authorization": f"Bearer {nv_key}"}
    r = httpx.get("https://integrate.api.nvidia.com/v1/models", headers=headers, timeout=10.0)
    print("NVIDIA status:", r.status_code)
    if r.status_code == 200:
        models = [m["id"] for m in r.json().get("data", [])]
        print(f"Total NVIDIA models: {len(models)}")
        # Filter for nemotron and glm
        nemo_models = [m for m in models if "nemotron" in m.lower()]
        glm_models = [m for m in models if "glm" in m.lower()]
        print("Nemotron models:", nemo_models)
        print("GLM models:", glm_models)
    else:
        print("NVIDIA response:", r.text[:200])
except Exception as e:
    print("NVIDIA query failed:", e)

# 2. Mistral Models List
print("\n--- Querying Mistral AI models ---")
try:
    headers = {"Authorization": f"Bearer {mistral_key}"}
    r = httpx.get("https://api.mistral.ai/v1/models", headers=headers, timeout=10.0)
    print("Mistral status:", r.status_code)
    if r.status_code == 200:
        models = [m["id"] for m in r.json().get("data", [])]
        print(f"Total Mistral models: {len(models)}")
        codestral_models = [m for m in models if "codestral" in m.lower() or "mistral" in m.lower()]
        print("Codestral/Mistral models:", codestral_models[:10])
    else:
        print("Mistral response:", r.text[:200])
except Exception as e:
    print("Mistral query failed:", e)
