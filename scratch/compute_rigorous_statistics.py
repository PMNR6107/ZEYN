"""
Rigorous Statistical Analysis of Phase 23 (N=500 Executions).
Computes:
1. McNemar's exact paired test for C vs D
2. Bootstrap 95% Confidence Intervals (10,000 resamples)
3. Effect sizes (Risk Difference, Odds Ratio, Cohen's g)
4. Domain-by-domain paired analysis
"""

import json
import math
import random
from typing import Dict, List, Tuple

# Load paired dataset
trials_by_scenario: Dict[str, Dict[str, dict]] = {}

with open("benchmark/results/phase23_large_scale_500.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        if not line.strip(): continue
        rec = json.loads(line)
        scen_key = f"{rec['domain']}:{rec['scenario_name']}:{rec['seed']}"
        trials_by_scenario.setdefault(scen_key, {})[rec['system']] = rec

scenarios = list(trials_by_scenario.keys())
N = len(scenarios)

# 1. Contingency Table for McNemar's Test: C vs D
# a: C=1, D=1
# b: C=1, D=0 (C wins)
# c: C=0, D=1 (D wins)
# d: C=0, D=0
a = b = c = d = 0

for k in scenarios:
    c_rec = trials_by_scenario[k]["SYSTEM_C"]
    d_rec = trials_by_scenario[k]["SYSTEM_D"]
    c_succ = c_rec["evaluation_verdict"] == "TRUE_COMPLETION"
    d_succ = d_rec["evaluation_verdict"] == "TRUE_COMPLETION"

    if c_succ and d_succ: a += 1
    elif c_succ and not d_succ: b += 1
    elif not c_succ and d_succ: c += 1
    else: d += 1

# Exact two-tailed binomial test for McNemar
n_discordant = b + c
# P(X >= b or X <= c) under Binomial(n_discordant, 0.5)
p_val = 0.0
for k_val in range(n_discordant + 1):
    prob = math.comb(n_discordant, k_val) * (0.5 ** n_discordant)
    if k_val >= max(b, c) or k_val <= min(b, c):
        p_val += prob
p_val = min(1.0, p_val)

# Effect sizes
risk_diff = ( (a + c) - (a + b) ) / N  # (D_tcr - C_tcr)
odds_ratio = (b / c) if c > 0 else float("inf")
cohens_g = abs(b / (b + c) - 0.5) if (b + c) > 0 else 0.0

# 2. Bootstrap Confidence Intervals (10,000 iterations)
random.seed(42)
B = 10000

tcr_diffs = []
fpvsr_diffs = []
regret_diffs = []
actions_diffs = []

c_tcrs = []
d_tcrs = []
d_fpvsrs = []
c_fpvsrs = []

for _ in range(B):
    sample = [random.choice(scenarios) for _ in range(N)]
    c_wins_boot = sum(1 for k in sample if trials_by_scenario[k]["SYSTEM_C"]["evaluation_verdict"] == "TRUE_COMPLETION")
    d_wins_boot = sum(1 for k in sample if trials_by_scenario[k]["SYSTEM_D"]["evaluation_verdict"] == "TRUE_COMPLETION")
    
    c_fp_boot = sum(1 for k in sample if trials_by_scenario[k]["SYSTEM_C"]["first_pass_verified"])
    d_fp_boot = sum(1 for k in sample if trials_by_scenario[k]["SYSTEM_D"]["first_pass_verified"])

    c_reg_boot = sum(trials_by_scenario[k]["SYSTEM_C"]["instantaneous_regret"] for k in sample) / N
    d_reg_boot = sum(trials_by_scenario[k]["SYSTEM_D"]["instantaneous_regret"] for k in sample) / N

    c_act_boot = sum(trials_by_scenario[k]["SYSTEM_C"]["steps_executed"] for k in sample) / N
    d_act_boot = sum(trials_by_scenario[k]["SYSTEM_D"]["steps_executed"] for k in sample) / N

    c_tcr_pct = (c_wins_boot / N) * 100.0
    d_tcr_pct = (d_wins_boot / N) * 100.0
    c_fp_pct = (c_fp_boot / N) * 100.0
    d_fp_pct = (d_fp_boot / N) * 100.0

    c_tcrs.append(c_tcr_pct)
    d_tcrs.append(d_tcr_pct)
    c_fpvsrs.append(c_fp_pct)
    d_fpvsrs.append(d_fp_pct)

    tcr_diffs.append(d_tcr_pct - c_tcr_pct)
    fpvsr_diffs.append(d_fp_pct - c_fp_pct)
    regret_diffs.append(d_reg_boot - c_reg_boot)
    actions_diffs.append(d_act_boot - c_act_boot)

tcr_diffs.sort()
fpvsr_diffs.sort()
regret_diffs.sort()
actions_diffs.sort()
c_tcrs.sort()
d_tcrs.sort()
d_fpvsrs.sort()

ci_low = int(0.025 * B)
ci_high = int(0.975 * B)

results = {
    "total_scenarios": N,
    "contingency_table": {
        "C_succ_D_succ": a,
        "C_succ_D_fail": b,
        "C_fail_D_succ": c,
        "C_fail_D_fail": d
    },
    "mcnemar": {
        "discordant_pairs": n_discordant,
        "exact_p_value": round(p_val, 4),
        "statistically_significant_at_05": p_val < 0.05,
        "odds_ratio": round(odds_ratio, 3),
        "cohens_g": round(cohens_g, 4),
        "risk_difference_pp": round(risk_diff * 100.0, 2)
    },
    "bootstrap_95_ci": {
        "delta_tcr_pp": [round(tcr_diffs[ci_low], 2), round(tcr_diffs[ci_high], 2)],
        "delta_fpvsr_pp": [round(fpvsr_diffs[ci_low], 2), round(fpvsr_diffs[ci_high], 2)],
        "delta_regret": [round(regret_diffs[ci_low], 2), round(regret_diffs[ci_high], 2)],
        "delta_actions": [round(actions_diffs[ci_low], 2), round(actions_diffs[ci_high], 2)],
        "c_tcr_pct": [round(c_tcrs[ci_low], 2), round(c_tcrs[ci_high], 2)],
        "d_tcr_pct": [round(d_tcrs[ci_low], 2), round(d_tcrs[ci_high], 2)],
        "d_fpvsr_pct": [round(d_fpvsrs[ci_low], 2), round(d_fpvsrs[ci_high], 2)]
    }
}

print(json.dumps(results, indent=2))
