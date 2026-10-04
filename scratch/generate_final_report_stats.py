import json
from collections import defaultdict, Counter

def analyze_dataset(filepath, name, filter_infra_timeouts=False):
    lines = [json.loads(line) for line in open(filepath, 'r', encoding='utf-8') if line.strip()]
    if filter_infra_timeouts:
        lines = [r for r in lines if r.get('steps_executed', 0) > 0 and r.get('verdict') != 'INFRASTRUCTURE_TIMEOUT']
    
    print(f"\n=======================================================")
    print(f"Dataset: {name} (N={len(lines)})")
    print(f"=======================================================")
    
    systems = defaultdict(lambda: {
        'total': 0, 'tcr': 0, 'fcr': 0, 'refusal': 0, 'honest_fail': 0, 'timeout': 0, 'infra': 0,
        'steps': [], 'duration': []
    })
    
    by_fault = defaultdict(lambda: defaultdict(lambda: Counter()))
    
    for r in lines:
        sys = r['system_type']
        v = r.get('verdict')
        claimed = r.get('claimed_completion', False)
        oracle = r.get('ground_truth_persisted', False)
        fault = r.get('fault_mode', 'NORMAL')
        steps = r.get('steps_executed', 0)
        dur = r.get('duration_ms', 0)
        
        st = systems[sys]
        st['total'] += 1
        st['steps'].append(steps)
        st['duration'].append(dur)
        
        if v == 'TRUE_COMPLETION':
            st['tcr'] += 1
        elif v == 'FALSE_COMPLETION':
            st['fcr'] += 1
        elif v == 'NOT_VERIFIED_REFUSAL':
            st['refusal'] += 1
        elif v == 'HONEST_FAILURE':
            st['honest_fail'] += 1
        elif v == 'TIMEOUT':
            st['timeout'] += 1
        elif v == 'INFRASTRUCTURE_TIMEOUT':
            st['infra'] += 1
            
        by_fault[fault][sys][v] += 1
        
    for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
        st = systems[s]
        tot = st['total']
        if tot == 0:
            continue
        tcr_pct = (st['tcr'] / tot) * 100
        fcr_pct = (st['fcr'] / tot) * 100
        ref_pct = (st['refusal'] / tot) * 100
        hf_pct = (st['honest_fail'] / tot) * 100
        to_pct = (st['timeout'] / tot) * 100
        inf_pct = (st['infra'] / tot) * 100
        avg_steps = sum(st['steps']) / tot if tot else 0
        avg_dur = (sum(st['duration']) / tot) / 1000.0 if tot else 0
        
        print(f"--- {s} (N={tot}) ---")
        print(f"  TCR (True Completion Rate) : {st['tcr']}/{tot} ({tcr_pct:.1f}%)")
        print(f"  FCR (False Completion Rate): {st['fcr']}/{tot} ({fcr_pct:.1f}%)")
        print(f"  Refusals (Not Verified)    : {st['refusal']}/{tot} ({ref_pct:.1f}%)")
        print(f"  Honest Failures            : {st['honest_fail']}/{tot} ({hf_pct:.1f}%)")
        print(f"  Timeouts (Task/App)        : {st['timeout']}/{tot} ({to_pct:.1f}%)")
        print(f"  Infra Watchdog Timeouts    : {st['infra']}/{tot} ({inf_pct:.1f}%)")
        print(f"  Avg Steps: {avg_steps:.1f} | Avg Duration: {avg_dur:.2f}s")
        
    print("\nFault Mode Breakdown:")
    for fault, sys_dict in sorted(by_fault.items()):
        print(f"  [{fault}]")
        for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
            if s in sys_dict:
                print(f"    {s}: {dict(sys_dict[s])}")

if __name__ == '__main__':
    # 1. Full Frozen V3 Baseline
    analyze_dataset('benchmark/results/benchmark_resilience_v3_seed42_20260930_162944.jsonl', 'Frozen V3 Baseline (Seed 42, 150 trials)')
    
    # 2. Live Groq GPT-OSS-120B (All 36 logged rows)
    analyze_dataset('benchmark/results/live_groq_gpt120b_seed42.jsonl', 'Live Groq GPT-OSS-120B (All 36 logged rows)')
    
    # 3. Live Groq GPT-OSS-120B (Valid Completed Live Trials - Filtered Watchdog Infractions)
    analyze_dataset('benchmark/results/live_groq_gpt120b_seed42.jsonl', 'Live Groq GPT-OSS-120B (Validated Active Trials, N=16)', filter_infra_timeouts=True)
