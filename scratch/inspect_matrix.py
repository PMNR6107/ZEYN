from benchmark.runner import build_benchmark_matrix

matrix = build_benchmark_matrix(profile="resilience", catalog="v2")
print(f"Total matrix size: {len(matrix)}")
for i, t in enumerate(matrix[:24]):
    print(f"[{i+1:02d}] {t['task_id']} | {t['workflow']:<13} | {t['fault_mode']:<16} | transient={str(t['transient']):<5} | variant={t['layout_variant']:<10} | {t['system']}")
