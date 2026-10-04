import json
import glob
import os

def analyze(filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return
    rows = [json.loads(line) for line in open(filepath, "r", encoding="utf-8") if line.strip()]
    print(f"\n============================================================")
    print(f"Run: {os.path.basename(filepath)}")
    print(f"Total Trials: {len(rows)}")
    print(f"============================================================")
    for s in ["SYSTEM_A", "SYSTEM_B", "SYSTEM_C"]:
        sub = [r for r in rows if r.get("system_type") == s]
        n = len(sub)
        t = sum(1 for r in sub if r.get("verdict") == "TRUE_COMPLETION")
        f = sum(1 for r in sub if r.get("claimed_completion") and not r.get("ground_truth_persisted"))
        ref = sum(1 for r in sub if r.get("verdict") == "NOT_VERIFIED_REFUSAL")
        hon = sum(1 for r in sub if r.get("verdict") == "HONEST_FAILURE")
        tcr = (t / n * 100) if n else 0
        fcr = (f / n * 100) if n else 0
        print(f"  {s:<9}: N={n:<2} | True={t:<2} | False={f:<2} | Refusal={ref:<2} | Honest={hon:<2} | TCR={tcr:.1f}% | FCR={fcr:.1f}%")

if __name__ == "__main__":
    runs = [
        "benchmark/results/single_SYSTEM_B_REGISTRATION_SILENT_FAILURE_20260927_100014.jsonl",
        "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl",
        "benchmark/results/benchmark_resilience_v3_seed42_20260928_140252.jsonl",
        "benchmark/results/benchmark_resilience_v3_seed42_20260930_162944.jsonl",
    ]
    for r in runs:
        if os.path.exists(r):
            analyze(r)
