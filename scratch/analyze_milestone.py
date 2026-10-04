import json
from collections import defaultdict

lines = [json.loads(line) for line in open('benchmark/results/live_groq_gpt120b_seed42.jsonl', 'r', encoding='utf-8')]
print(f"Total trials logged: {len(lines)}")

systems = defaultdict(lambda: {'total': 0, 'success': 0, 'false_completion': 0, 'timeout': 0, 'failed': 0, 'infra_timeout': 0})
fault_breakdown = defaultdict(lambda: defaultdict(int))

for t in lines:
    sys = t.get('system_type', 'UNKNOWN')
    fault = t.get('fault_mode', 'NONE')
    verdict = t.get('verdict')
    claimed = t.get('claimed_completion', False)
    oracle = t.get('ground_truth_persisted', False)
    
    systems[sys]['total'] += 1
    if verdict == 'INFRASTRUCTURE_TIMEOUT':
        systems[sys]['infra_timeout'] += 1
    elif verdict == 'TRUE_COMPLETION':
        systems[sys]['success'] += 1
    elif verdict == 'FALSE_COMPLETION':
        systems[sys]['false_completion'] += 1
    elif verdict == 'TIMEOUT':
        systems[sys]['timeout'] += 1
    else:
        systems[sys]['failed'] += 1

print("\n========================= MILESTONE 1 (25 / 150) =========================")
print(f"Progress: {len(lines)} / 150 trials completed ({(len(lines)/150)*100:.1f}%)")
print("-" * 75)
print(f"{'System':<12} | {'Total':<6} | {'TCR (True)':<14} | {'FCR (False)':<14} | {'Timeouts / Infra':<16}")
print("-" * 75)
for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
    st = systems[s]
    t = st['total']
    tcr = (st['success'] / t * 100) if t else 0
    fcr = (st['false_completion'] / t * 100) if t else 0
    timeouts = f"{st['timeout']} / {st['infra_timeout']}"
    print(f"{s:<12} | {t:<6} | {st['success']:<2} ({tcr:5.1f}%)    | {st['false_completion']:<2} ({fcr:5.1f}%)    | {timeouts:<16}")
print("-" * 75)
