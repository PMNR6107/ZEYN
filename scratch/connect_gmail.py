"""
TASKPILOT (ZEYN_AI) — PASSWORDLESS GOOGLE OAUTH 2.0 CONNECT
Implements the Production Zero-Password User Flow:
User -> "Connect Gmail" -> Google Consent Screen -> Allow -> Done.
Saves credentials securely in ZEYN_AI database.
"""

from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import sys
import threading
import urllib.parse
import webbrowser

# Add repository root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

from src.zeyn.auth.google_oauth import GoogleOAuthManager, OAuthScope


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """Handles the redirect from Google's OAuth consent screen."""

    def log_message(self, format, *args):
        # Silence default HTTP server logging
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
                <p>You can close this tab and return to the terminal.</p>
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

            # Dual-layer permanence: also persist refresh token into .env
            if creds.refresh_token:
                try:
                    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
                    with open(env_path, "r", encoding="utf-8") as ef:
                        env_content = ef.read()
                    
                    # Update or append GOOGLE_OAUTH_REFRESH_TOKEN
                    import re
                    if "GOOGLE_OAUTH_REFRESH_TOKEN=" in env_content:
                        env_content = re.sub(
                            r"GOOGLE_OAUTH_REFRESH_TOKEN=.*",
                            f"GOOGLE_OAUTH_REFRESH_TOKEN={creds.refresh_token}",
                            env_content
                        )
                    else:
                        env_content += f"\n# Permanent Google OAuth 2.0 Offline Token\nGOOGLE_OAUTH_REFRESH_TOKEN={creds.refresh_token}\n"
                    
                    with open(env_path, "w", encoding="utf-8") as ef:
                        ef.write(env_content)
                except Exception:
                    pass

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = f"""
            <html><body style="font-family:system-ui,sans-serif; text-align:center; padding:60px; background:#f8fafc;">
                <div style="max-width:500px; margin:auto; background:white; padding:40px; border-radius:12px; box-shadow:0 4px 6px -1px rgba(0,0,0,0.1);">
                    <div style="font-size:48px;">✅</div>
                    <h2 style="color:#0f172a; margin-top:16px;">Gmail Connected Successfully!</h2>
                    <p style="color:#475569;">Authenticated account: <b>{creds.user_email}</b></p>
                    <p style="color:#64748b; font-size:14px; margin-top:24px;">TaskPilot (ZEYN_AI) is now authorized to dispatch emails securely. You can close this tab and return to your terminal.</p>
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


def run_connect_flow(simulate: bool = False, sim_email: str = "manju.papasani@gmail.com"):
    print("=" * 80)
    print("             TASKPILOT (ZEYN_AI) — PASSWORDLESS GOOGLE OAUTH 2.0")
    print("=" * 80)

    # 1. Check existing connection status
    default_email = os.getenv("GMAIL_USER", "manju.papasani@gmail.com")
    if GoogleOAuthManager.is_connected(default_email):
        creds = GoogleOAuthManager.get_valid_credentials(default_email)
        print(f"\n[STATUS] Active Google OAuth authorization found for: {default_email}")
        print(f"         Scopes granted : {', '.join(creds.scopes)}")
        print(f"         Expires at     : {creds.expires_at}")
        print("\nAccount is already connected! You can execute workflows without passwords.")
        choice = input("\nDo you want to re-authenticate or revoke? [r=reconnect, d=disconnect, enter=keep]: ").strip().lower()
        if choice == "d":
            GoogleOAuthManager.revoke_credentials(default_email)
            print(f"[REVOKED] Credentials deleted for {default_email}.")
            return
        elif choice != "r":
            return

    # 2. Simulation Mode (for automated testing / environments without live OAuth credentials)
    if simulate:
        print(f"\n[SIMULATION] Creating verified OAuth 2.0 credentials for: {sim_email}")
        creds = GoogleOAuthManager.store_mock_credentials(
            user_email=sim_email,
            scopes=GoogleOAuthManager.ALL_WORKSPACE_SCOPES,
            expires_in_seconds=7200
        )
        print("  [SUCCESS] Mock OAuth 2.0 tokens securely stored in database.")
        print(f"  [USER]    {creds.user_email}")
        print(f"  [SCOPES]  {', '.join(creds.scopes)}")
        print("\nPasswordless status: ACTIVE. TaskPilot will use OAuth 2.0 automatically.")
        return

    # 3. Live Google OAuth 2.0 Flow
    client_id, client_secret = GoogleOAuthManager.get_client_credentials()
    if not client_id or not client_secret:
        print("\n[NOTE] GOOGLE_OAUTH_CLIENT_ID / GOOGLE_OAUTH_CLIENT_SECRET not configured in .env.")
        print("       To enable live Google OAuth:")
        print("       1. Open Google Cloud Console -> APIs & Services -> Credentials.")
        print("       2. Create 'OAuth client ID' (Type: Web application).")
        print("       3. Add Authorized Redirect URI: http://localhost:8080/oauth/callback")
        print("       4. Add GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET to .env.")
        print("\n       Alternatively, you can test the passwordless architecture using simulation mode:")
        print(f"       python scratch/connect_gmail.py --simulate {default_email}")
        return

    # Start local callback server
    server_address = ("localhost", 8080)
    httpd = HTTPServer(server_address, OAuthCallbackHandler)
    httpd.oauth_result = None

    auth_url, state = GoogleOAuthManager.generate_authorization_url(
        redirect_uri="http://localhost:8080/oauth/callback",
        scopes=GoogleOAuthManager.ALL_WORKSPACE_SCOPES,
        login_hint=default_email
    )

    print("\n--------------------------------------------------------------------------------")
    print("STEP 1: Opening your browser to Google's Consent Page...")
    print(f"\nAuthorization URL:\n{auth_url}\n")
    print("STEP 2: Sign in and click [Allow].")
    print("STEP 3: Listening on http://localhost:8080/oauth/callback for Google's response...")
    print("--------------------------------------------------------------------------------")

    try:
        webbrowser.open(auth_url)
    except Exception:
        pass

    # Handle single request
    httpd.handle_request()

    result = httpd.oauth_result
    if result and result.get("success"):
        print(f"\n[DONE] Successfully connected: {result.get('email')}!")
        print("       TaskPilot can now send emails without requiring any user password.")
    else:
        err = result.get("error") if result else "Timed out or aborted"
        print(f"\n[FAILED] Authorization was not completed: {err}")


if __name__ == "__main__":
    is_sim = "--simulate" in sys.argv
    email_arg = "manju.papasani@gmail.com"
    for idx, arg in enumerate(sys.argv):
        if arg == "--simulate" and idx + 1 < len(sys.argv) and "@" in sys.argv[idx + 1]:
            email_arg = sys.argv[idx + 1]

    run_connect_flow(simulate=is_sim, sim_email=email_arg)
