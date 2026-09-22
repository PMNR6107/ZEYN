import json
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import set_key

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>ZEYN_AI — Puter AI Connector</title>
    <script src="https://js.puter.com/v2/"></script>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; display: flex; align-items: center; justify-content: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; }
        .card { background: #1e293b; padding: 36px; border-radius: 12px; box-shadow: 0 10px 25px rgba(0,0,0,0.5); text-align: center; max-width: 520px; width: 100%; border: 1px solid #334155; }
        h1 { font-size: 22px; margin-bottom: 8px; color: #38bdf8; }
        p { color: #94a3b8; font-size: 14px; line-height: 1.5; margin-bottom: 20px; }
        .btn-primary { background: #0284c7; color: white; border: none; padding: 12px 24px; font-size: 15px; font-weight: 600; border-radius: 8px; cursor: pointer; transition: 0.2s; width: 100%; }
        .btn-primary:hover { background: #0369a1; }
        .divider { display: flex; align-items: center; margin: 24px 0; color: #64748b; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; }
        .divider::before, .divider::after { content: ""; flex: 1; height: 1px; background: #334155; }
        .divider span { padding: 0 10px; }
        .manual-box { text-align: left; }
        label { display: block; font-size: 13px; color: #cbd5e1; margin-bottom: 6px; font-weight: 500; }
        .code-box { background: #0f172a; padding: 10px; border-radius: 6px; font-family: monospace; font-size: 12px; color: #a5f3fc; border: 1px solid #334155; word-break: break-all; margin-bottom: 12px; user-select: all; cursor: pointer; }
        input[type="text"] { width: 100%; padding: 10px 12px; background: #0f172a; border: 1px solid #475569; border-radius: 6px; color: white; font-family: monospace; font-size: 13px; box-sizing: border-box; margin-bottom: 12px; }
        input[type="text"]:focus { outline: none; border-color: #38bdf8; }
        .btn-secondary { background: #334155; color: white; border: none; padding: 10px 18px; font-size: 14px; font-weight: 600; border-radius: 6px; cursor: pointer; width: 100%; }
        .btn-secondary:hover { background: #475569; }
        #status { margin-top: 18px; font-size: 14px; font-weight: 500; min-height: 24px; }
        .success { color: #4ade80; }
        .error { color: #f87171; }
    </style>
</head>
<body>
    <div class="card">
        <h1>Connect Puter AI to ZEYN_AI</h1>
        <p>Links your Puter session to run live <strong>Google Gemini 3.8 Flash</strong> models.</p>
        
        <button id="btn-popup" class="btn-primary" onclick="tryPopupAuth()">
            Authorize via Puter Popup
        </button>

        <div class="divider"><span>OR PASTE TOKEN DIRECTLY</span></div>

        <div class="manual-box">
            <label>1. On your <strong>puter.com</strong> tab, open Console (F12) and run:</label>
            <div class="code-box" onclick="navigator.clipboard.writeText(this.innerText)">localStorage.getItem('puter.auth.token.v2') || localStorage.getItem('puter.auth.token')</div>
            
            <label for="input-token">2. Paste the returned token here:</label>
            <input type="text" id="input-token" placeholder="e.g. puter_auth_..." />
            <button class="btn-secondary" onclick="saveManualToken()">Save Token to ZEYN_AI</button>
        </div>

        <div id="status"></div>
    </div>

    <script>
        async function saveTokenToBackend(token) {
            const st = document.getElementById("status");
            st.innerHTML = "<span style='color: #38bdf8;'>Saving token to ZEYN_AI .env...</span>";
            try {
                const res = await fetch("/api/save-token", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ token: token.trim() })
                });
                const data = await res.json();
                if (data.status === "ok") {
                    st.innerHTML = "<span class='success'>Connected successfully! Token saved to .env.<br>You can return to the chat now!</span>";
                } else {
                    st.innerHTML = "<span class='error'>Error saving token: " + data.message + "</span>";
                }
            } catch (err) {
                st.innerHTML = "<span class='error'>Network error: " + err.message + "</span>";
            }
        }

        async function tryPopupAuth() {
            const st = document.getElementById("status");
            st.innerHTML = "<span style='color: #38bdf8;'>Opening Puter sign-in popup (please check popup blockers)...</span>";
            try {
                if (puter.ui && typeof puter.ui.authenticateWithPuter === "function") {
                    await puter.ui.authenticateWithPuter();
                } else if (puter.auth && typeof puter.auth.signIn === "function") {
                    await puter.auth.signIn();
                }
                const token = puter.authToken || localStorage.getItem("puter.auth.token.v2") || localStorage.getItem("puter.auth.token");
                if (token) {
                    await saveTokenToBackend(token);
                } else {
                    st.innerHTML = "<span class='error'>Popup was closed or token not received. Please use the direct paste option below.</span>";
                }
            } catch (err) {
                st.innerHTML = "<span class='error'>Popup blocked or dismissed. Please use the direct paste option below.</span>";
            }
        }

        function saveManualToken() {
            const val = document.getElementById("input-token").value;
            if (!val || val.trim().length < 5) {
                document.getElementById("status").innerHTML = "<span class='error'>Please enter a valid token.</span>";
                return;
            }
            saveTokenToBackend(val.trim());
        }
    </script>
</body>
</html>
"""

class BridgeHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode("utf-8"))

    def do_POST(self):
        if self.path == "/api/save-token":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                data = json.loads(body.decode("utf-8"))
                token = data.get("token", "").strip().strip('"').strip("'")
                if token and len(token) > 5:
                    env_path = os.path.abspath(".env")
                    set_key(env_path, "PUTER_AUTH_TOKEN", token)
                    print(f"\n[PUTER BRIDGE] SUCCESS! PUTER_AUTH_TOKEN saved to {env_path}")
                    print(f"[PUTER BRIDGE] Token: {token[:8]}...{token[-6:]} (Length: {len(token)})")

                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "ok"}).encode("utf-8"))

                    def shutdown():
                        import time
                        time.sleep(2)
                        print("[PUTER BRIDGE] Bridge task complete. Shutting down server.")
                        os._exit(0)
                    threading.Thread(target=shutdown, daemon=True).start()
                    return
            except Exception as e:
                print(f"[PUTER BRIDGE] Error saving token: {e}")

            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "error", "message": "Invalid token"}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

def run_bridge(port=8765):
    server = HTTPServer(("127.0.0.1", port), BridgeHandler)
    server.serve_forever()

if __name__ == "__main__":
    run_bridge()
