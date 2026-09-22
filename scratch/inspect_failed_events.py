import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json
from src.zeyn.core.db import get_session
from src.zeyn.core.models import Task, TaskEvent

with open("benchmark/results/benchmark_live_gemini_seed42.json", "r", encoding="utf-8") as f:
    data = json.load(f)

runs = data.get("runs", [])
failed_c = [r for r in runs if r.get("system_type") == "SYSTEM_C" and r.get("verdict") != "TRUE_COMPLETION"]

session = get_session()
for r in failed_c:
    run_id = r["run_id"]
    t = session.query(Task).filter_by(task_id=run_id).first()
    print(f"\n=======================================================")
    print(f"Task ID: {r['task_id']} | Workflow: {r['workflow']} | Mode: {r['fault_mode']} | Variant: {r.get('layout_variant')}")
    print(f"Run ID : {run_id}")
    if t:
        print(f"Final DB State: {t.current_state} | Recovery Attempts: {t.recovery_attempts}")
        events = session.query(TaskEvent).filter_by(task_id=run_id).order_by(TaskEvent.timestamp).all()
        print(f"Total Events  : {len(events)}")
        for ev in events:
            if any(k in ev.event_type for k in ["RECOVERY", "VERIFY", "FAIL", "CONCLUSION", "REFUSAL"]):
                print(f"  * {ev.event_type}: {json.dumps(ev.payload)}")
    else:
        print("Not found in DB")
