import multiprocessing
from playwright.sync_api import sync_playwright

def worker(browser):
    print("In worker:", browser)

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        try:
            proc = multiprocessing.Process(target=worker, args=(b,))
            proc.start()
            proc.join()
        except Exception as e:
            print("FAILED TO PASS BROWSER TO PROCESS:", type(e), e)
        finally:
            b.close()
