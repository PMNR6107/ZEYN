import sys
sys.path.insert(0, ".")
import multiprocessing
import time
from playwright.sync_api import sync_playwright
import uvicorn
from mock_env.app import app
from conftest import get_free_port

SERVER_PORT = get_free_port()

def run_server(port: int):
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")

if __name__ == "__main__":
    proc = multiprocessing.Process(target=run_server, args=(SERVER_PORT,), daemon=True)
    proc.start()
    time.sleep(1.5)

    captured_requests = []
    fault_headers = {
        "X-Fault-Mode": "SILENT_FAILURE",
        "X-Fault-Transient": "false",
        "X-Layout-Variant": "semantic"
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            context.set_extra_http_headers(fault_headers)
            page = context.new_page()

            page.on("request", lambda r: captured_requests.append({
                "url": r.url,
                "headers": dict(r.headers)
            }))

            # Clean URL without fault parameters
            clean_url = f"http://127.0.0.1:{SERVER_PORT}/portal/vendor-registration"
            page.goto(clean_url)

            reg_req = next(r for r in captured_requests if "/portal/vendor-registration" in r["url"])
            print("--- LIVE GATE 7 NETWORK INSPECTION ---")
            print("Actual Requested URL          :", reg_req["url"])
            print("Received X-Fault-Mode Header  :", reg_req["headers"].get("x-fault-mode"))
            print("Received X-Fault-Transient    :", reg_req["headers"].get("x-fault-transient"))
            print("Received X-Layout-Variant     :", reg_req["headers"].get("x-layout-variant"))
            print("Is 'fault_mode' in the URL?   :", "fault_mode" in reg_req["url"])
            print("Is 'fault_mode' in the DOM?   :", "fault_mode" in page.content().lower())
            print("---------------------------------------")
            browser.close()
    finally:
        proc.terminate()
        proc.join(timeout=3)
