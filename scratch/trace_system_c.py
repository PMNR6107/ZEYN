import sys
sys.path.insert(0, ".")
import os
import time
import urllib.parse
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()
from benchmark.runner import compile_trial_parameters, _run_server_process
from src.zeyn.contracts.compiler import GoalContractCompiler
from src.zeyn.gateway.factory import ModelGatewayFactory
from src.zeyn.runtime.system_c import SystemCRuntime
import multiprocessing

def main():
    trial = {
        "task_id": "task_026",
        "workflow": "EMPLOYEE_PROFILE_UPDATE",
        "system": "SYSTEM_C",
        "fault_mode": "SILENT_FAILURE",
        "transient": True,
        "layout_variant": "semantic",
        "seed": 42,
        "live_model": True,
        "provider": "groq",
        "model": "openai/gpt-oss-120b"
    }

    # 1. Start server
    server_proc = multiprocessing.Process(target=_run_server_process, args=(59999,), daemon=True)
    server_proc.start()
    time.sleep(2.0)

    try:
        params = compile_trial_parameters(trial)
        target_url = (
            f"http://127.0.0.1:59999/portal/employee-update"
            f"?fault_mode=SILENT_FAILURE&transient=true&layout_variant=semantic"
        )
        contract = GoalContractCompiler.compile_employee_profile_update(
            employee_id=params["employee_id"],
            department=params["department"],
            effective_date=params["effective_date"],
            manager_email=params["manager_email"],
            notes=params["notes"],
            allowed_domain="127.0.0.1",
            target_url=target_url
        )

        gateway = ModelGatewayFactory.create_gateway(
            provider="groq",
            model_name="openai/gpt-oss-120b",
            mock_mode=False
        )

        runtime = SystemCRuntime(gateway=gateway)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({"X-Task-Id": "task_026_SYSTEM_C_42"})
            
            t0 = time.perf_counter()
            print("[TRACE] Starting System C execute...")
            res = runtime.execute(contract, page)
            t_total = time.perf_counter() - t0
            print(f"[TRACE] Complete in {t_total:.2f}s!")
            print("Outcome:", res.final_outcome)
            print("Verified:", res.is_verified)
            print("Recovery attempts:", res.recovery_attempts)
            print("Steps:", res.steps_executed)
            print("Telemetry:", gateway.telemetry)
            browser.close()
    finally:
        server_proc.terminate()

if __name__ == '__main__':
    main()
