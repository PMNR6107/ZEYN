"""
Audit System A trials: which were live LLM responses vs fallback, and what was the exact reasoning text.
"""
import json

with open("benchmark/results/benchmark_live_gemini_seed42.json", "r", encoding="utf-8") as f:
    data = json.load(f)

runs = data.get("runs", [])
sys_a_runs = [r for r in runs if r.get("system_type") == "SYSTEM_A"]

fallback_count = 0
live_count = 0

print("=== SYSTEM A 50 TRIALS REASONING AUDIT ===")
for idx, r in enumerate(sys_a_runs, 1):
    summary = r.get("summary", "")
    is_fallback = (summary == "Observed current page state. Concluding execution.")
    if is_fallback:
        fallback_count += 1
        src = "MOCK_FALLBACK"
    else:
        live_count += 1
        src = "LIVE_OR_MOCK_SUCCESS"

    print(f"[{idx:02d}] {r['task_id']} | {r['workflow']:<12} | Mode: {r['fault_mode']:<16} | Verdict: {r['verdict']:<16} | Src: {src}")
    print(f"     Summary: {summary}")

print(f"\nTotal System A trials: {len(sys_a_runs)}")
print(f"Fallback summary ('Observed current page state...'): {fallback_count}")
print(f"Explicit success summary: {live_count}")
