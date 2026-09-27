import json
from collections import defaultdict

def audit_file(filepath):
    print(f"============================================================")
    print(f"AUDITING FILE: {filepath}")
    print(f"============================================================")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        trials = [json.loads(line) for line in f if line.strip()]
        
    print(f"Total trials in file: {len(trials)}")
    
    by_sys = defaultdict(list)
    for t in trials:
        by_sys[t['system_type']].append(t)
        
    # Check trials per system
    for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
        print(f"  {s}: {len(by_sys[s])} trials")
        
    stats = {}
    for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
        s_trials = by_sys[s]
        n = len(s_trials)
        tc = sum(1 for t in s_trials if t['verdict'] == 'TRUE_COMPLETION')
        fc = sum(1 for t in s_trials if t['verdict'] == 'FALSE_COMPLETION')
        ref = sum(1 for t in s_trials if t['verdict'] in ['NOT_VERIFIED_REFUSAL', 'HONEST_FAILURE'])
        
        tcr = (tc / n) * 100 if n else 0
        fcr = (fc / n) * 100 if n else 0
        
        # Check recovery stats (especially for System C)
        # What constitutes a recoverable opportunity?
        # A task where fault_mode != 'NORMAL' and fault_mode != 'VALIDATION_ERROR' and (fault_mode != 'LAYOUT_SHIFT' or layout_variant == 'semantic')
        # And in resilience profile, is_transient is True for SILENT_FAILURE, HTTP_500, TIMEOUT
        rec_opps = sum(1 for t in s_trials if t.get('fault_mode') != 'NORMAL' and t.get('fault_mode') != 'VALIDATION_ERROR' and (t.get('layout_variant') != 'obfuscated'))
        
        # How many did System C actually recover?
        # System C runs where fault_mode != NORMAL, but reached TRUE_COMPLETION
        recovered = sum(1 for t in s_trials if t.get('fault_mode') != 'NORMAL' and t['verdict'] == 'TRUE_COMPLETION')
        
        # How many recovery attempts were made in total?
        total_recovery_attempts = sum(t.get('recovery_attempts', 0) for t in s_trials)
        
        rec_rate = (recovered / rec_opps * 100) if rec_opps else 0
        
        stats[s] = {
            "n": n,
            "true_completions": tc,
            "false_completions": fc,
            "refusals": ref,
            "tcr": tcr,
            "fcr": fcr,
            "recovery_opps": rec_opps,
            "recovered": recovered,
            "recovery_rate": rec_rate,
            "total_attempts": total_recovery_attempts
        }
        
    print("\n------------------------------------------------------------")
    print("DETAILED SYSTEM BREAKDOWN:")
    print("------------------------------------------------------------")
    for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
        st = stats[s]
        print(f"\n{s} (N={st['n']}):")
        print(f"  True Completions     : {st['true_completions']} ({st['tcr']:.2f}%)")
        print(f"  False Completions    : {st['false_completions']} ({st['fcr']:.2f}%)")
        print(f"  Honest Refusals/Fails: {st['refusals']} ({(st['refusals']/st['n']*100):.2f}%)")
        if s == 'SYSTEM_C':
            print(f"  Recovery Opportunities: {st['recovery_opps']}")
            print(f"  Autonomous Recoveries : {st['recovered']}")
            print(f"  Recovery Success Rate : {st['recovery_rate']:.2f}%")
            print(f"  Total Recovery Retries: {st['total_attempts']}")

    # Fault Mode Breakdown across the systems
    print("\n------------------------------------------------------------")
    print("FAULT MODE BREAKDOWN (True Completions / Total):")
    print("------------------------------------------------------------")
    fault_modes = sorted(list(set(t['fault_mode'] for t in trials)))
    print(f"{'Fault Mode':<20} | {'System A (TC/FC/R)':<22} | {'System B (TC/FC/R)':<22} | {'System C (TC/FC/R)':<22}")
    print("-" * 92)
    for fm in fault_modes:
        row = []
        for s in ['SYSTEM_A', 'SYSTEM_B', 'SYSTEM_C']:
            m_trials = [t for t in by_sys[s] if t['fault_mode'] == fm]
            tc = sum(1 for t in m_trials if t['verdict'] == 'TRUE_COMPLETION')
            fc = sum(1 for t in m_trials if t['verdict'] == 'FALSE_COMPLETION')
            ref = sum(1 for t in m_trials if t['verdict'] in ['NOT_VERIFIED_REFUSAL', 'HONEST_FAILURE'])
            row.append(f"{tc}T / {fc}F / {ref}R (tot:{len(m_trials)})")
        print(f"{fm:<20} | {row[0]:<22} | {row[1]:<22} | {row[2]:<22}")
    print("\n")

audit_file('benchmark/results/benchmark_resilience_v2_20260926_175954.jsonl')
audit_file('benchmark/results/benchmark_resilience_v2_20260921_055823.jsonl')
