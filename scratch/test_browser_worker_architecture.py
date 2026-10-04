import multiprocessing
import queue
import time
from playwright.sync_api import sync_playwright

def browser_worker_loop(ready_q, task_q, result_q):
    t0 = time.perf_counter()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        launch_ms = (time.perf_counter() - t0) * 1000.0
        ready_q.put(f"READY in {launch_ms:.1f}ms")
        try:
            while True:
                msg = task_q.get()
                if msg is None:
                    break
                
                trial_id = msg.get("id")
                simulate_hang = msg.get("simulate_hang", False)
                if simulate_hang:
                    time.sleep(30)
                
                # Create isolated context
                t_ctx = time.perf_counter()
                ctx = browser.new_context()
                page = ctx.new_page()
                page.set_content(f"<h1>Trial {trial_id}</h1>")
                title = page.text_content("h1")
                ctx.close()
                ctx_ms = (time.perf_counter() - t_ctx) * 1000.0
                
                result_q.put({"id": trial_id, "title": title, "ctx_ms": ctx_ms})
        finally:
            browser.close()

if __name__ == "__main__":
    ready_q = multiprocessing.Queue()
    task_q = multiprocessing.Queue()
    result_q = multiprocessing.Queue()
    
    proc = multiprocessing.Process(target=browser_worker_loop, args=(ready_q, task_q, result_q))
    proc.start()
    
    # Wait for Chromium to launch ONCE
    print("[PARENT] Waiting for Chromium cold launch...")
    ready_msg = ready_q.get(timeout=30.0)
    print(f"[PARENT] Browser worker reported: {ready_msg}")
    
    # 1. Run 5 fast trials on the same persistent browser
    for i in range(1, 6):
        t0 = time.perf_counter()
        task_q.put({"id": f"task_{i}", "simulate_hang": False})
        res = result_q.get(timeout=10.0)
        dt = (time.perf_counter() - t0) * 1000.0
        print(f"[PARENT] Trial {res['id']}: executed in {dt:.1f}ms (context setup: {res['ctx_ms']:.1f}ms)")
    
    # 2. Test watchdog: Send a hung task with 2.0s watchdog deadline
    print("[PARENT] Testing process-level watchdog on hanging task...")
    task_q.put({"id": "task_hang", "simulate_hang": True})
    try:
        res = result_q.get(timeout=2.0)
        print("[PARENT] Unexpected success:", res)
    except queue.Empty:
        print("[PARENT] WATCHDOG TRIGGERED! Killing stuck worker process at OS level...")
        proc.kill()
        proc.join(timeout=2.0)
        print(f"[PARENT] Worker proc alive? {proc.is_alive()}, exitcode={proc.exitcode}")
    
    print("[PARENT] Architecture verification successful!")
