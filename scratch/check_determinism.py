"""
Diagnostic script to test Seed-42 Determinism across processes and runs.
Tests Catalog V3 task generation, matrix construction, and parameter compilation.
"""
import sys
import json
from benchmark.runner import build_benchmark_matrix, generate_benchmark_tasks
from src.zeyn.contracts.compiler import GoalContractCompiler

def get_run_data():
    matrix = build_benchmark_matrix(profile="resilience", catalog="v3", seeds=[42])
    tasks = []
    for trial in matrix:
        task_id = trial["task_id"]
        workflow = trial["workflow"]
        fault_mode = trial["fault_mode"]
        seed = trial["seed"]
        system = trial["system"]
        is_transient = trial.get("transient", False)
        layout_variant = trial.get("layout_variant", "semantic")
        trial_num = trial.get("trial_number")
        
        # Mirror runner parameter logic
        if workflow == "EMPLOYEE_PROFILE_UPDATE":
            emp_id = 1000 + ((trial_num % 50) + 1) if trial_num is not None else 1000 + (abs(hash(f"{task_id}_{system}_{seed}")) % 50 + 1)
            if fault_mode == "VALIDATION_ERROR":
                emp_id = 99999
                eff_date = "2020-01-01"
            else:
                eff_date = "2027-06-15"
            departments = ["Engineering", "Sales", "Marketing", "Operations", "HR", "Finance"]
            dept = departments[(emp_id + seed) % len(departments)]
            mgr_email = f"manager_{dept.lower()}_{seed}@enterprise.corp"
            notes = f"Bench Trial {task_id} Seed {seed} System {system}"
            params = {
                "employee_id": emp_id,
                "department": dept,
                "effective_date": eff_date,
                "manager_email": mgr_email,
                "notes": notes,
            }
        else:
            params = {}
            
        tasks.append({
            "task_id": task_id,
            "system": system,
            "fault_mode": fault_mode,
            "transient": is_transient,
            "layout_variant": layout_variant,
            "params": params
        })
    return tasks

if __name__ == "__main__":
    data = get_run_data()
    print(f"Generated {len(data)} trials")
    print("Sample trial 0:", json.dumps(data[0]))
    print("Sample trial 1:", json.dumps(data[1]))
    print("Sample trial 2:", json.dumps(data[2]))
