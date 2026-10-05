"""
TASKPILOT (ZEYN_AI) — Connect Google Calendar OAuth 2.0
One-time authorization connecting your real Google Calendar to TaskPilot.
"""

from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import sys
import threading
import urllib.parse
import webbrowser

# Add repository root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"), override=True)

from src.zeyn.auth.google_oauth import GoogleOAuthManager, OAuthScope


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """Handles the redirect from Google's OAuth consent screen."""

    def log_message(self, format, *args):
        return

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/oauth/callback":
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not Found")
            return

        query_params = urllib.parse.parse_qs(parsed.query)
        code = query_params.get("code", [None])[0]
        error = query_params.get("error", [None])[0]

        if error:
            self.send_response(400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = f"""
            <html><body style="font-family:sans-serif; text-align:center; padding:50px;">
                <h2 style="color:#d93025;">Authorization Declined</h2>
                <p>Google returned an error: <b>{error}</b></p>
            </body></html>
            """
            self.wfile.write(html.encode("utf-8"))
            self.server.oauth_result = {"success": False, "error": error}
            return

        if not code:
            self.send_response(400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Missing authorization code.")
            return

        try:
            creds = GoogleOAuthManager.exchange_code(
                code=code,
                redirect_uri="http://localhost:8080/oauth/callback"
            )
            self.server.oauth_result = {"success": True, "email": creds.user_email}

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = f"""
            <html><body style="font-family:system-ui,sans-serif; text-align:center; padding:60px; background:#f8fafc;">
                <div style="max-width:500px; margin:auto; background:white; padding:40px; border-radius:12px; box-shadow:0 4px 6px -1px rgba(0,0,0,0.1);">
                    <div style="font-size:48px;">✅</div>
                    <h2 style="color:#0f172a; margin-top:16px;">Google Calendar Connected!</h2>
                    <p style="color:#475569;">Authenticated account: <b>{creds.user_email}</b></p>
                    <p style="color:#64748b; font-size:14px; margin-top:24px;">TaskPilot can now automatically create and save events directly to your Google Calendar without any 'Save' button. You can close this tab.</p>
                </div>
            </body></html>
            """
            self.wfile.write(html.encode("utf-8"))
        except Exception as e:
            self.server.oauth_result = {"success": False, "error": str(e)}
            self.send_response(500)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = f"""
            <html><body style="font-family:sans-serif; text-align:center; padding:50px;">
                <h2 style="color:#d93025;">Token Exchange Error</h2>
                <p>Failed to exchange code: {str(e)}</p>
            </body></html>
            """
            self.wfile.write(html.encode("utf-8"))


def main():
    default_email = os.getenv("GMAIL_USER", "manju.papasani@gmail.com")
    client_id, client_secret = GoogleOAuthManager.get_client_credentials()

    if not client_id or not client_secret:
        print("[ERROR] GOOGLE_OAUTH_CLIENT_ID / GOOGLE_OAUTH_CLIENT_SECRET not found in .env.")
        return

    # Create local callback server
    server_address = ("localhost", 8080)
    httpd = HTTPServer(server_address, OAuthCallbackHandler)
    httpd.oauth_result = None

    auth_url, state = GoogleOAuthManager.generate_authorization_url(
        redirect_uri="http://localhost:8080/oauth/callback",
        scopes=GoogleOAuthManager.ALL_WORKSPACE_SCOPES,
        login_hint=default_email
    )

    print("=" * 80)
    print("      TASKPILOT (ZEYN_AI) — GOOGLE CALENDAR 1-CLICK AUTHORIZATION")
    print("=" * 80)
    print("\nClick or open this link in your browser to authorize:")
    print(f"\n👉 {auth_url}\n")
    print("Listening on http://localhost:8080/oauth/callback for Google's confirmation...")
    sys.stdout.flush()

    try:
        webbrowser.open(auth_url)
    except Exception:
        pass

    # Handle the OAuth redirect callback from Google
    httpd.handle_request()

    res = httpd.oauth_result
    if res and res.get("success"):
        print(f"\n✅ [SUCCESS] Google Calendar connected for {res.get('email')}!")
        print("   All events will now be saved directly to your Google Calendar automatically.\n")
    else:
        err = res.get("error") if res else "Aborted"
        print(f"\n❌ [ERROR] Could not complete authorization: {err}\n")


if __name__ == "__main__":
    main()
