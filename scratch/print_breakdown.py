import json

with open("benchmark/results/live_mistral_codestral_seed42.jsonl", "r") as f:
    trials = [json.loads(line) for line in f]

fault_modes = sorted(list(set(t["fault_mode"] for t in trials)))
systems = ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]

print(f"{'Fault Mode':<18} | {'Sys A (TC/FC/Ref)':<18} | {'Sys B (TC/FC/Ref)':<18} | {'Sys C (TC/FC/Ref)':<18}")
print("-" * 76)

for fm in fault_modes:
    res = {}
    for sys in systems:
        matching = [t for t in trials if t["system_type"] == sys and t["fault_mode"] == fm]
        tc = sum(1 for t in matching if t["verdict"] == "TRUE_COMPLETION")
        fc = sum(1 for t in matching if t["verdict"] == "FALSE_COMPLETION")
        ref = sum(1 for t in matching if t["verdict"] in ["NOT_VERIFIED_REFUSAL", "HONEST_FAILURE"])
        res[sys] = f"{tc}/{fc}/{ref} (n={len(matching)})"
    print(f"{fm:<18} | {res['SYSTEM_A']:^18} | {res['SYSTEM_B']:^18} | {res['SYSTEM_C']:^18}")
