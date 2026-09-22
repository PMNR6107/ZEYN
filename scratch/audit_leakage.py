"""
Audit 2: Search for fault configuration leakage in model reasoning and task events.
Checks if Gemini referenced fault_mode, transient, or layout_variant in its generated reasoning.
"""
import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json
from src.zeyn.core.db import get_session
from src.zeyn.core.models import Task, TaskEvent

# Check in benchmark_live_gemini_seed42.json runs
with open("benchmark/results/benchmark_live_gemini_seed42.json", "r", encoding="utf-8") as f:
    data = json.load(f)

runs = data.get("runs", [])
leakage_in_summaries = []

keywords = ["fault_mode", "transient", "silent_failure", "layout_shift", "http_500"]

for idx, r in enumerate(runs, 1):
    summary = r.get("summary", "").lower()
    for kw in keywords:
        if kw in summary:
            leakage_in_summaries.append((idx, r["task_id"], r["system_type"], kw, summary))

print(f"Total runs checked: {len(runs)}")
print(f"Leakage found in run summaries: {len(leakage_in_summaries)}")
for item in leakage_in_summaries:
    print(f"  Trial {item[0]} | {item[1]} | {item[2]} | Keyword '{item[3]}': {item[4][:100]}...")

# Also check database TaskEvent payloads for live runs
session = get_session()
db_events = session.query(TaskEvent).all()
leakage_in_actions = []

for ev in db_events:
    payload_str = json.dumps(ev.payload or {}).lower()
    # check if the reasoning inside action proposed by model mentioned these
    if "action" in ev.payload and isinstance(ev.payload["action"], dict):
        action_reasoning = ev.payload["action"].get("reasoning", "").lower()
        for kw in keywords:
            if kw in action_reasoning:
                leakage_in_actions.append((ev.task_id, ev.event_type, kw, action_reasoning))

print(f"\nTotal DB TaskEvents checked: {len(db_events)}")
print(f"Leakage found in model proposed action reasoning: {len(leakage_in_actions)}")
for item in leakage_in_actions[:10]:
    print(f"  Task {item[0]} | Event {item[1]} | Keyword '{item[2]}': {item[3][:120]}...")
