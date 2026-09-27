import json

src_file = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl"
with open(src_file, "r", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]

for tid in ["task_036", "task_016"]:
    matching = [r for r in rows if r["task_id"] == tid]
    print("=" * 80)
    print(f"DEEP DIVE: {tid}")
    for r in matching:
        print(f"  Sys: {r['system_type']} | Mode: {r['fault_mode']} | Trans: {r['is_transient']} | Verdict: {r['verdict']}")
        print(f"    RefID: {r['reference_id']} | Steps: {r['steps_executed']} | Dur: {r['duration_ms']:.1f}ms")
        print(f"    Summary: {r['summary']}")
        prof = r.get('profiling') or {}
        print(f"    Profiling: startup={prof.get('browser_startup_ms',0):.1f}ms, nav={prof.get('navigation_ms',0):.1f}ms, act={prof.get('action_ms',0):.1f}ms, t2={prof.get('t2_verification_ms',0):.1f}ms")
