"""
ZEYN_AI V0.4 Paired Benchmark Comparison: System C vs System D
Implements Section 10 of the V0.4 Specification.

Computes:
1. True Completion Rate (TCR) with Wilson 95% CIs for Systems C and D.
2. False Completion Rate (FCR) with Wilson 95% CIs for Systems C and D.
3. Recovery Success Rate.
4. Paired contingency table (C vs D).
5. McNemar's test with continuity correction and exact binomial p-value.
"""

import json
import math
from typing import Any, Dict, List, Optional, Tuple


def wilson_ci(k: int, n: int, z: float = 1.95996) -> Tuple[float, float]:
    """Computes two-sided 95% Wilson Score Confidence Interval."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denominator = 1.0 + (z * z) / n
    centre = p + (z * z) / (2.0 * n)
    spread = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)
    lower = max(0.0, (centre - spread) / denominator)
    upper = min(1.0, (centre + spread) / denominator)
    return (round(lower, 4), round(upper, 4))


def compute_mcnemar(b: int, c: int) -> Tuple[float, float]:
    """
    Computes McNemar's chi-squared test with continuity correction:
      chi^2 = (|b - c| - 1)^2 / (b + c)
    and exact two-tailed binomial p-value.
    b: C wins (C succeeded, D failed)
    c: D wins (C failed, D succeeded)
    """
    n_discordant = b + c
    if n_discordant == 0:
        return 0.0, 1.0

    # Chi-squared with continuity correction
    chi2 = max(0.0, (abs(b - c) - 1.0) ** 2) / n_discordant

    # Exact two-tailed binomial p-value under H0: p = 0.5
    p_val = 0.0
    for k in range(n_discordant + 1):
        prob = math.comb(n_discordant, k) * (0.5 ** n_discordant)
        if k >= max(b, c) or k <= min(b, c):
            p_val += prob
    p_val = min(1.0, p_val)

    return round(chi2, 4), round(p_val, 6)


def evaluate_c_vs_d_trials(
    c_trials: List[Dict[str, Any]],
    d_trials: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Evaluates paired trials between System C and System D.
    Each trial must have 'task_id', 'is_verified', 'claimed_completion', and optionally 'fault_mode'.
    """
    c_by_id = {t["task_id"]: t for t in c_trials}
    d_by_id = {t["task_id"]: t for t in d_trials}

    common_ids = sorted(list(set(c_by_id.keys()).intersection(set(d_by_id.keys()))))
    if not common_ids:
        raise ValueError("No common task_ids found between System C and System D trials.")

    total_pairs = len(common_ids)

    # Contingency table
    # a: C=1, D=1 (both succeed)
    # b: C=1, D=0 (C succeeds, D fails - C wins)
    # c: C=0, D=1 (C fails, D succeeds - D wins)
    # d: C=0, D=0 (both fail)
    a = b = c = d = 0

    c_true_completions = 0
    c_false_completions = 0
    d_true_completions = 0
    d_false_completions = 0

    for tid in common_ids:
        c_t = c_by_id[tid]
        d_t = d_by_id[tid]

        c_succ = bool(c_t.get("is_verified", False))
        d_succ = bool(d_t.get("is_verified", False))

        c_claimed = bool(c_t.get("claimed_completion", False))
        d_claimed = bool(d_t.get("claimed_completion", False))

        if c_succ:
            c_true_completions += 1
        elif c_claimed and not c_succ:
            c_false_completions += 1

        if d_succ:
            d_true_completions += 1
        elif d_claimed and not d_succ:
            d_false_completions += 1

        if c_succ and d_succ:
            a += 1
        elif c_succ and not d_succ:
            b += 1
        elif not c_succ and d_succ:
            c += 1
        else:
            d += 1

    chi2, p_val = compute_mcnemar(b, c)

    c_tcr = c_true_completions / total_pairs
    c_fcr = c_false_completions / total_pairs
    d_tcr = d_true_completions / total_pairs
    d_fcr = d_false_completions / total_pairs

    c_tcr_ci = wilson_ci(c_true_completions, total_pairs)
    c_fcr_ci = wilson_ci(c_false_completions, total_pairs)
    d_tcr_ci = wilson_ci(d_true_completions, total_pairs)
    d_fcr_ci = wilson_ci(d_false_completions, total_pairs)

    return {
        "total_paired_trials": total_pairs,
        "contingency_table": {
            "both_succeeded (a)": a,
            "c_won_d_failed (b)": b,
            "d_won_c_failed (c)": c,
            "both_failed (d)": d,
            "discordant_pairs": b + c
        },
        "mcnemar_test": {
            "chi2_continuity_corrected": chi2,
            "p_value": p_val,
            "significant_at_alpha_005": p_val < 0.05
        },
        "system_c_metrics": {
            "true_completion_rate": round(c_tcr, 4),
            "tcr_wilson_95_ci": c_tcr_ci,
            "false_completion_rate": round(c_fcr, 4),
            "fcr_wilson_95_ci": c_fcr_ci
        },
        "system_d_metrics": {
            "true_completion_rate": round(d_tcr, 4),
            "tcr_wilson_95_ci": d_tcr_ci,
            "false_completion_rate": round(d_fcr, 4),
            "fcr_wilson_95_ci": d_fcr_ci
        },
        "delta_tcr": round(d_tcr - c_tcr, 4),
        "hypothesis_verdict": (
            "REJECT_H0 (Learning-assisted recovery significantly improved recovery)"
            if (p_val < 0.05 and d_tcr > c_tcr)
            else "FAIL_TO_REJECT_H0 (No statistically significant improvement detected)"
        )
    }
