import json
import math

def get_stats(records):
    tot = len(records)
    tc = sum(1 for r in records if r.get("verdict") == "TRUE_COMPLETION")
    fc = sum(1 for r in records if r.get("verdict") == "FALSE_COMPLETION")
    ref = sum(1 for r in records if r.get("verdict") in ["NOT_VERIFIED_REFUSAL", "HONEST_FAILURE"])
    rec_opp = [r for r in records if r.get("is_transient") or (r.get("fault_mode") == "LAYOUT_SHIFT" and r.get("layout_variant") == "semantic")]
    rec_succ = [r for r in rec_opp if r.get("verdict") == "TRUE_COMPLETION" and r.get("recovery_attempts", 0) > 0]
    rec_rate = (len(rec_succ) / len(rec_opp) * 100) if rec_opp else 0.0
    
    # 95% Wilson Score Interval for FCR and TCR
    def wilson_ci(k, n, z=1.96):
        if n == 0:
            return 0.0, 0.0
        p = k / n
        denom = 1 + z**2 / n
        center = (p + z**2 / (2 * n)) / denom
        margin = z * math.sqrt((p * (1 - p) + z**2 / (4 * n)) / n) / denom
        return max(0.0, center - margin) * 100, min(100.0, center + margin) * 100

    tcr_ci = wilson_ci(tc, tot)
    fcr_ci = wilson_ci(fc, tot)

    return {
        "total": tot, "tc": tc, "fc": fc, "ref": ref,
        "tcr": (tc / tot * 100) if tot else 0,
        "tcr_ci": tcr_ci,
        "fcr": (fc / tot * 100) if tot else 0,
        "fcr_ci": fcr_ci,
        "rec_opp": len(rec_opp), "rec_succ": len(rec_succ), "rec_rate": rec_rate
    }

# 1. 450 Mock Matrix
with open("benchmark/results/benchmark_resilience_v2_20260921_055823.jsonl", "r", encoding="utf-8") as f:
    mock_450 = [json.loads(l) for l in f if l.strip()]

# 2. Live Seed 42
with open("benchmark/results/benchmark_live_gemini_seed42.json", "r", encoding="utf-8") as f:
    live_42 = json.load(f)["runs"]

# 3. Clean Live Seed 43 (first 60)
with open("benchmark/results/benchmark_live_gemini_225.jsonl", "r", encoding="utf-8") as f:
    live_43_60 = [json.loads(l) for l in f if l.strip()][:60]

print("=== 450 MOCK MATRIX ===")
for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
    sub = [r for r in mock_450 if r["system_type"] == s]
    st = get_stats(sub)
    print(f"{s}: TCR={st['tcr']:.2f}% [{st['tcr_ci'][0]:.1f}-{st['tcr_ci'][1]:.1f}%] ({st['tc']}/{st['total']}) | FCR={st['fcr']:.2f}% [{st['fcr_ci'][0]:.1f}-{st['fcr_ci'][1]:.1f}%] ({st['fc']}/{st['total']}) | RecRate={st['rec_rate']:.2f}%")

print("\n=== 150 LIVE GEMINI SEED 42 ===")
for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
    sub = [r for r in live_42 if r["system_type"] == s]
    st = get_stats(sub)
    print(f"{s}: TCR={st['tcr']:.2f}% [{st['tcr_ci'][0]:.1f}-{st['tcr_ci'][1]:.1f}%] ({st['tc']}/{st['total']}) | FCR={st['fcr']:.2f}% [{st['fcr_ci'][0]:.1f}-{st['fcr_ci'][1]:.1f}%] ({st['fc']}/{st['total']}) | RecRate={st['rec_rate']:.2f}%")

print("\n=== 60 CLEAN LIVE SEED 43 ===")
for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
    sub = [r for r in live_43_60 if r["system_type"] == s]
    st = get_stats(sub)
    print(f"{s}: TCR={st['tcr']:.2f}% [{st['tcr_ci'][0]:.1f}-{st['tcr_ci'][1]:.1f}%] ({st['tc']}/{st['total']}) | FCR={st['fcr']:.2f}% [{st['fcr_ci'][0]:.1f}-{st['fcr_ci'][1]:.1f}%] ({st['fc']}/{st['total']}) | RecRate={st['rec_rate']:.2f}%")
