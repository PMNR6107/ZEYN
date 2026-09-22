import json
from playwright.sync_api import sync_playwright

def test_puter():
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <script src="https://js.puter.com/v2/"></script>
    </head>
    <body>
        <h1>Puter Test</h1>
        <div id="output">Waiting...</div>
        <script>
            async function runChat() {
                try {
                    const res = await puter.ai.chat("Respond with exactly: {\"status\": \"ok\", \"model\": \"puter\"}");
                    document.getElementById("output").innerText = JSON.stringify(res);
                } catch (e) {
                    document.getElementById("output").innerText = "ERROR: " + e.message;
                }
            }
            runChat();
        </script>
    </body>
    </html>
    """

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_content(html_content)
        
        # Wait for output to change
        page.wait_for_function("document.getElementById('output').innerText !== 'Waiting...'", timeout=30000)
        result = page.inner_text("#output")
        print("Puter Result:")
        print(result)
        browser.close()

if __name__ == "__main__":
    test_puter()
