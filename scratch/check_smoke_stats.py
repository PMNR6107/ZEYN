import json

with open("benchmark/results/smoke_live_groq_seed42.jsonl", "r", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]

total_calls = 0
total_prompt = 0
total_completion = 0
total_tokens = 0

print(f"Total trials in smoke test: {len(rows)}")
for r in rows:
    p = r.get("profiling") or {}
    calls = p.get("model_calls", 0)
    prompt = p.get("prompt_tokens", 0)
    comp = p.get("completion_tokens", 0)
    toks = p.get("total_tokens", 0)
    total_calls += calls
    total_prompt += prompt
    total_completion += comp
    total_tokens += toks
    dur = r["duration_ms"] / 1000.0
    print(f"{r['task_id']} | {r['system_type']:<8} | {r['fault_mode']:<16} | Verdict: {r['verdict']:<21} | Claimed: {str(r['claimed_completion']):<5} | Oracle: {str(r['ground_truth_persisted']):<5} | Calls: {int(calls):<2} | Tokens: {int(toks):<6} | Duration: {dur:.1f}s")

print("-" * 65)
print(f"TOTAL MODEL CALLS       : {int(total_calls)}")
print(f"TOTAL PROMPT TOKENS     : {int(total_prompt):,}")
print(f"TOTAL COMPLETION TOKENS : {int(total_completion):,}")
print(f"TOTAL TOKENS            : {int(total_tokens):,}")

# Cost projections
groq_cost = 0.00
gemini_input_rate = 0.30 / 1_000_000
gemini_output_rate = 2.50 / 1_000_000
gemini_smoke_cost = (total_prompt * gemini_input_rate) + (total_completion * gemini_output_rate)
gemini_150_cost = gemini_smoke_cost * (150 / len(rows))

print(f"ACTUAL COST (Groq)      : ${groq_cost:.4f} (Free Tier)")
print(f"PROJECTED (Gemini Smoke): ${gemini_smoke_cost:.4f} (6 trials)")
print(f"PROJECTED (Gemini 150)  : ${gemini_150_cost:.4f} (150 trials)")
