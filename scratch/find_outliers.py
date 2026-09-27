import glob
import json

print("Searching all JSONL files for durations > 100s...")
for f in glob.glob('benchmark/results/*.jsonl'):
    with open(f, 'r', encoding='utf-8') as fh:
        lines = [line.strip() for line in fh if line.strip()]
    for i, line in enumerate(lines):
        try:
            d = json.loads(line)
            dur = d.get('duration_ms', 0) / 1000.0
            if dur > 100:
                print(f"{f} line {i+1}: dur={dur:.2f}s, task={d.get('task_id')}, sys={d.get('system_type')}, mode={d.get('fault_mode')}, workflow={d.get('workflow')}")
        except Exception as e:
            pass

print("\nSearching all JSON files for 2192 or 294...")
for f in glob.glob('benchmark/results/*.json'):
    with open(f, 'r', encoding='utf-8') as fh:
        content = fh.read()
    if '2192' in content:
        print(f"Found '2192' in {f}")
    if '294' in content:
        print(f"Found '294' in {f}")
