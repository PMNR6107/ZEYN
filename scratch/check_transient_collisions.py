import sys
sys.path.insert(0, ".")
from benchmark.runner import build_benchmark_matrix

matrix = build_benchmark_matrix(profile='resilience', catalog='v3', seeds=[42])

emp_history = {}
collisions = []

for idx, t in enumerate(matrix):
    tnum = t['trial_number']
    emp_id = 1000 + ((tnum % 50) + 1)
    mode = t['fault_mode']
    trans = t['transient']
    key = f"emp_update_{emp_id}_{mode}"
    if trans:
        if key in emp_history:
            collisions.append({
                "trial_idx": idx + 1,
                "task_id": t['task_id'],
                "system": t['system'],
                "emp_id": emp_id,
                "mode": mode,
                "first_seen_trial": emp_history[key]
            })
        else:
            emp_history[key] = idx + 1

print(f"Total transient trials with key collisions across the 150-run: {len(collisions)}")
for c in collisions[:15]:
    print(f"  Trial {c['trial_idx']}: {c['task_id']} ({c['system']}) mode={c['mode']} emp_id={c['emp_id']} -> PREVIOUSLY SEEN at Trial {c['first_seen_trial']}!")
