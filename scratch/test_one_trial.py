import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, ".")

from benchmark.runner import build_benchmark_matrix, _execute_trial_inner
from conftest import get_free_port
from mock_env.database import init_mock_db
import multiprocessing
import uvicorn
from mock_env.app import app
import time

def _run_srv(p):
    uvicorn.run(app, host="127.0.0.1", port=p, log_level="warning")

if __name__ == "__main__":
    init_mock_db()
    port = get_free_port()
    server_proc = multiprocessing.Process(target=_run_srv, args=(port,), daemon=True)
    server_proc.start()
    time.sleep(1.5)

    trials = build_benchmark_matrix(
        catalog="v3",
        seeds=[42],
        live_model=True,
        provider="groq",
        model="openai/gpt-oss-120b"
    )

    target_trial = None
    for t in trials:
        if t["task_id"] == "task_046" and t["system"] == "SYSTEM_B":
            target_trial = t
            break

    print("Target trial:", target_trial)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        t0 = time.time()
        print("Calling _execute_trial_inner...")
        try:
            res = _execute_trial_inner(
                trial=target_trial,
                server_host="127.0.0.1",
                port=port,
                headless=True,
                browser=browser
            )
            print("Completed in", time.time() - t0, "s!")
            print("Result:", res)
        except Exception as e:
            print("Exception in", time.time() - t0, "s:", type(e), e)
            import traceback
            traceback.print_exc()

    server_proc.kill()
