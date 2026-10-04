import os
import sys
import time

sys.path.insert(0, ".")
from dotenv import load_dotenv
load_dotenv()

from conftest import get_free_port
from mock_env.database import init_mock_db
from mock_env.app import app
import uvicorn
import threading

init_mock_db()
port = get_free_port()
server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
t = threading.Thread(target=server.run, daemon=True)
t.start()
time.sleep(1.0)
print(f"Mock server running on port {port}")

from benchmark.runner import build_benchmark_matrix, _execute_trial_inner
trials = build_benchmark_matrix(catalog="v3", seeds=[42], live_model=True, provider="groq", model="openai/gpt-oss-120b")

# Find task_046 SYSTEM_B
trial = next(tr for tr in trials if tr["task_id"] == "task_046" and tr["system"] == "SYSTEM_B")
print("Selected trial:", trial["task_id"], trial["system"], trial["fault_mode"])

from playwright.sync_api import sync_playwright
print("Launching Chromium...")
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    print("Browser launched. Executing inner trial...")
    t0 = time.time()
    try:
        res = _execute_trial_inner(trial, "127.0.0.1", port, headless=True, browser=browser)
        print("RESULT in", time.time() - t0, "s:", res.verdict, res.steps_executed)
    except Exception as e:
        print("ERROR in", time.time() - t0, "s:", e)
        import traceback
        traceback.print_exc()

server.should_exit = True
