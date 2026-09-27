import json
import os

src_jsonl = "benchmark/results/single_SYSTEM_B_REGISTRATION_SILENT_FAILURE_20260927_100014.jsonl"
src_json = "benchmark/results/single_SYSTEM_B_REGISTRATION_SILENT_FAILURE_20260927_100014.json"

dst_jsonl = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.jsonl"
dst_json = "benchmark/results/benchmark_resilience_v3_seed42_20260927_100014.json"

print(f"Reading {src_jsonl}...")
with open(src_jsonl, "r", encoding="utf-8") as f:
    lines = [json.loads(line) for line in f if line.strip()]

print(f"Total lines: {len(lines)}")

fixed_lines = []
for r in lines:
    # Ensure workflow is EMPLOYEE_PROFILE_UPDATE across all rows
    if r.get("workflow") != "EMPLOYEE_PROFILE_UPDATE":
        print(f"Fixing workflow for {r.get('task_id')}: was '{r.get('workflow')}', setting to 'EMPLOYEE_PROFILE_UPDATE'")
        r["workflow"] = "EMPLOYEE_PROFILE_UPDATE"
    fixed_lines.append(r)

print(f"Writing canonical JSONL: {dst_jsonl}")
with open(dst_jsonl, "w", encoding="utf-8") as f:
    for r in fixed_lines:
        f.write(json.dumps(r) + "\n")

print(f"Reading {src_json}...")
with open(src_json, "r", encoding="utf-8") as f:
    data = json.load(f)

# Update metadata
data["metadata"]["output_json"] = os.path.abspath(dst_json)
data["metadata"]["output_jsonl"] = os.path.abspath(dst_jsonl)

# Update runs in json
data["runs"] = fixed_lines

print(f"Writing canonical JSON: {dst_json}")
with open(dst_json, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print("Canonical dataset creation complete!")
