import json
import glob
import os

for fname in ['benchmark/results/benchmark_live_gemini_seed42.json', 'benchmark/results/benchmark_live_gemini_173.json', 'benchmark/results/glm53_m8_seed42.json', 'benchmark/results/nvidia_glm53_smoke_12.json']:
    if os.path.exists(fname):
        with open(fname, 'r', encoding='utf-8') as f:
            d = json.load(f)
        meta = d.get('metadata', {})
        sample_run = d['runs'][0] if d.get('runs') else {}
        print(f"=== {fname} ===")
        print(f"  Metadata: {meta}")
        print(f"  Sample run system: {sample_run.get('system_type')}, live_model: {sample_run.get('live_model')}")
        print(f"  Summary sample: {sample_run.get('summary')}")
        # Look for model indicators in summary or fields
        print(f"  Run keys: {list(sample_run.keys())}")
