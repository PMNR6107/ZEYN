import json

lines = [json.loads(x) for x in open('benchmark/results/live_groq_gpt120b_seed42.jsonl').readlines()]
for idx, r in enumerate(lines, 1):
    steps = r.get('steps_executed', 0)
    print(f"{idx}: task={r.get('task_id')} sys={r.get('system_type')} steps={steps} verdict={r.get('verdict')}")
