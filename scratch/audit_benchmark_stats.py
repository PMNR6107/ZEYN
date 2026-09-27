import json
from collections import defaultdict

with open('benchmark/results/benchmark_live_gemini_173.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

runs = d['runs']
print(f'Total runs in benchmark_live_gemini_173.json: {len(runs)}')

breakdown = defaultdict(lambda: defaultdict(lambda: {'TRUE': 0, 'FALSE': 0, 'REFUSAL': 0}))

for r in runs:
    mode = r['fault_mode']
    sys = r['system_type']
    v = r['verdict']
    if v == 'TRUE_COMPLETION':
        breakdown[mode][sys]['TRUE'] += 1
    elif v == 'FALSE_COMPLETION':
        breakdown[mode][sys]['FALSE'] += 1
    else:
        breakdown[mode][sys]['REFUSAL'] += 1

print(f"{'Fault Mode':<18} | {'System A':<20} | {'System B':<20} | {'System C':<20}")
print('-' * 85)
for mode in sorted(breakdown.keys()):
    a = breakdown[mode]['SYSTEM_A']
    b = breakdown[mode]['SYSTEM_B']
    c = breakdown[mode]['SYSTEM_C']
    a_str = f"{a['TRUE']}T, {a['FALSE']}F, {a['REFUSAL']}R"
    b_str = f"{b['TRUE']}T, {b['FALSE']}F, {b['REFUSAL']}R"
    c_str = f"{c['TRUE']}T, {c['FALSE']}F, {c['REFUSAL']}R"
    print(f"{mode:<18} | {a_str:<20} | {b_str:<20} | {c_str:<20}")
