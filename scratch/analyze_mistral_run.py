import json
from collections import defaultdict

lines = [json.loads(line) for line in open('benchmark/results/live_mistral_codestral_seed42.jsonl', 'r', encoding='utf-8')]
print(f"Total trials logged: {len(lines)}")

systems = defaultdict(lambda: {
    'total': 0, 'tcr': 0, 'fcr': 0, 'refusal': 0, 'honest_fail': 0, 'infra': 0,
    'durations': [], 'steps': []
})

for r in lines:
    sys = r['system_type']
    v = r.get('verdict')
    st = systems[sys]
    st['total'] += 1
    st['durations'].append(r.get('duration_ms', 0) / 1000.0)
    st['steps'].append(r.get('steps_executed', 0))
    if v == 'TRUE_COMPLETION':
        st['tcr'] += 1
    elif v == 'FALSE_COMPLETION':
        st['fcr'] += 1
    elif v == 'NOT_VERIFIED_REFUSAL':
        st['refusal'] += 1
    elif v == 'HONEST_FAILURE':
        st['honest_fail'] += 1
    elif v == 'INFRASTRUCTURE_TIMEOUT':
        st['infra'] += 1

print("\n=========================================================================================")
print(f"MISTRAL AI (CODESTRAL-LATEST) LIVE EVALUATION MATRIX (N={len(lines)})")
print("=========================================================================================")
print(f"{'System':<12} | {'Total':<5} | {'TCR':<10} | {'FCR':<10} | {'Refusals':<12} | {'Honest Fails':<12} | {'Avg Dur':<8} | {'Avg Steps'}")
print("-" * 89)
for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
    st = systems[s]
    tot = st['total']
    tcr = (st['tcr'] / tot) * 100 if tot else 0
    fcr = (st['fcr'] / tot) * 100 if tot else 0
    avg_d = sum(st['durations']) / tot if tot else 0
    avg_s = sum(st['steps']) / tot if tot else 0
    ref_pct = (st['refusal'] / tot * 100) if tot else 0
    hf_pct = (st['honest_fail'] / tot * 100) if tot else 0
    print(f"{s:<12} | {tot:<5} | {st['tcr']} ({tcr:4.1f}%) | {st['fcr']} ({fcr:4.1f}%) | {st['refusal']} ({ref_pct:4.1f}%)     | {st['honest_fail']} ({hf_pct:4.1f}%)     | {avg_d:5.2f}s  | {avg_s:4.1f}")
print("=========================================================================================")

print("\nTrial-by-Trial Results:")
for idx, r in enumerate(lines, 1):
    print(f"  [{idx:2d}/15] Task: {r['task_id']:<8} | System: {r['system_type']:<8} | Mode: {r['fault_mode']:<14} | Steps: {r['steps_executed']:<2} | Dur: {r['duration_ms']/1000.0:5.2f}s | Verdict: {r['verdict']}")
