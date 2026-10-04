"""
ZEYN_AI V1.0 Live Gmail End-to-End Test Runner
Executes a real-world dispatch and out-of-band verification against Google's live servers:
1. Prompts or reads GMAIL_APP_PASSWORD from .env
2. Compiles test draft (Safe self-test: manju.papasani@gmail.com -> manju.papasani@gmail.com)
3. Renders Human-in-the-Loop review card & generates HMAC token
4. Validates Security Control Plane authorization
5. Dispatches via live smtp.gmail.com:465 (SSL)
6. Performs Level T2 independent verification via live imap.gmail.com:993 (SSL) Sent Mailbox inspection
7. Confirms TRUE_COMPLETION grounded in authentic Google cloud state.
"""

import sys
import os
import re
from datetime import datetime, timezone
from getpass import getpass

# Add workspace root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.zeyn.workflows.gmail.compiler import GmailGoalCompiler, EmailDraft
from src.zeyn.workflows.gmail.review_gate import HumanReviewGate
from src.zeyn.workflows.gmail.control_plane import EmailControlPlane
from src.zeyn.workflows.gmail.transport import GmailTransportAdapter
from src.zeyn.workflows.gmail.verifier import IndependentMailboxVerifier
from src.zeyn.workflows.gmail.executor import GmailWorkflowExecutor


def run_live_test(recipient: str = "manju.papasani@gmail.com"):
    print("=" * 80)
    print("       ZEYN_AI V1.0 — REAL LIVE GMAIL END-TO-END VERIFICATION TEST")
    print("=" * 80)

    sender = "manju.papasani@gmail.com"
    raw_pw = os.getenv("GMAIL_APP_PASSWORD", "")
    app_pw = raw_pw.replace(" ", "").strip()

    if not app_pw:
        print("\n[!] GMAIL_APP_PASSWORD not found in .env file.")
        print("    A 16-character Google App Password is required for live SMTP/IMAP.")
        print("    (Generate via: Google Account -> Security -> 2-Step Verification -> App Passwords)")
        try:
            raw_input = input("\nEnter Google App Password (or press Enter to abort): ").strip()
            app_pw = raw_input.replace(" ", "").strip()
        except EOFError:
            app_pw = ""

        if not app_pw:
            print("\nAborted. Set GMAIL_APP_PASSWORD in .env or provide it interactively.")
            return False
    os.environ["GMAIL_APP_PASSWORD"] = app_pw

    # Safe test instruction
    user_goal = f"Send {recipient} a test email confirming TaskPilot V1.0 Gmail vertical slice verification."
    print(f"\n>> User Instruction: \"{user_goal}\"")
    print(f">> Authenticated Sender: {sender}")
    print(f">> Test Recipient     : {recipient}")

    is_self_test = (recipient.lower() == sender.lower())
    if is_self_test:
        print("\n[NOTE]: SENDER EQUALS RECIPIENT (SELF-TEST)")
        print("        This test validates SMTP/IMAP protocol mechanics only.")
        print("        It does NOT validate real-world spam/deliverability behavior.")
    else:
        print("\n[NOTE]: EXTERNAL RECIPIENT DELIVERABILITY TEST")
        print("        Validates real-world inbox placement (Inbox vs. Spam folder).")

    # Step 1: Goal Understanding & Draft
    print("\n--- STEP 1: GOAL COMPILATION & PROPOSAL ---")
    draft = GmailGoalCompiler.compile_from_natural_language(user_goal)
    draft.sender_email = sender
    draft.recipient_email = recipient
    
    # Resolve recipient name cleanly
    if is_self_test:
        draft.recipient_name = "Manju"
    elif "@" in recipient:
        local_part = recipient.split("@")[0]
        # Clean numeric / alphanumeric usernames
        clean_name = re.sub(r"[0-9_.]+", " ", local_part).strip().title()
        draft.recipient_name = clean_name if clean_name else "There"
    else:
        draft.recipient_name = "There"

    draft.subject = "Quick check-in from Manju"
    # 100% human-natural visible body (ZERO machine logs or system dumps)
    draft.body = (
        f"Hi {draft.recipient_name},\n\n"
        f"Hope you are having a productive week!\n\n"
        f"I am sending this quick note to test my email connectivity and make sure my messages "
        f"are landing properly in your primary inbox.\n\n"
        f"Could you please confirm or reply whenever you see this?\n\n"
        f"Best regards,\n"
        f"Manju Papasani"
    )

    contract = GmailGoalCompiler.compile_contract(draft)
    print(f"  Proposal ID   : {draft.proposal_id}")
    print(f"  Message ID    : {draft.message_id}")
    print(f"  Subject       : {draft.subject}")
    print(f"  Content SHA   : {draft.compute_payload_hash()[:16]}...")

    # Step 2: Human Review Gate (HITL Card)
    print("\n--- STEP 2: HUMAN REVIEW GATE (HITL) ---")
    card = HumanReviewGate.render_review_card(draft)
    print(card)

    print(">> Issuing Cryptographic Approval Token...")
    token = HumanReviewGate.approve(draft)
    print(f"  Token Decision: {token.decision.value}")
    print(f"  Approved By   : {token.approved_by}")
    print(f"  HMAC Signature: {token.signature[:24]}...")
    print(f"  Tamper Check  : {token.is_valid_for(draft)}")

    # Step 3: Security Control Plane Gatekeeper
    print("\n--- STEP 3: SECURITY CONTROL PLANE GATEKEEPER ---")
    auth_res = EmailControlPlane.authorize_dispatch(contract, draft, approval_token=token)
    print(f"  Authorized    : {auth_res.is_authorized}")
    print(f"  Authorization : {auth_res.authorization_id}")
    if not auth_res.is_authorized:
        print(f"  Rejection     : {auth_res.rejection_reasons}")
        return False

    # Step 4: Live SMTP Dispatch
    print("\n--- STEP 4: LIVE GMAIL DISPATCH (smtp.gmail.com:465 SSL) ---")
    dispatch_res = GmailTransportAdapter.dispatch(draft, force_mock=False)
    print(f"  Transport     : {dispatch_res.transport_type}")
    print(f"  Status Code   : {dispatch_res.status_code}")
    print(f"  Client Signal : {dispatch_res.client_signal}")
    print(f"  Latency       : {dispatch_res.duration_ms:.2f} ms")

    if not dispatch_res.success:
        print(f"  [ERROR] SMTP dispatch failed: {dispatch_res.error_message}")
        return False

    # Step 5: Independent Level T2 IMAP Verification
    print("\n--- STEP 5: LEVEL T2 INDEPENDENT MAILBOX VERIFICATION (imap.gmail.com:993 SSL) ---")
    print("  Connecting out-of-band to Google Cloud IMAP server...")
    ver_res = IndependentMailboxVerifier.verify(contract, draft, force_mock=False)
    print(f"  Oracle Result : {'VERIFIED' if ver_res.is_verified else 'NOT_VERIFIED'}")
    print(f"  Trust Level   : {ver_res.trust_level.value}")
    print(f"  Reason        : {ver_res.reason}")

    if ver_res.persisted_record:
        print(f"  [Google Cloud Sent Mailbox Record Found]")
        for k, v in ver_res.persisted_record.items():
            print(f"    {k}: {v}")

    print("\n" + "=" * 80)
    if ver_res.is_verified:
        print("  FINAL OUTCOME : [TRUE_COMPLETION] - AUTHENTIC GOOGLE SENT MAILBOX CONFIRMED")
    else:
        print("  FINAL OUTCOME : [NOT_VERIFIED_REFUSAL] - INDEPENDENT VERIFICATION FAILED")
    print("=" * 80)

    return ver_res.is_verified


if __name__ == "__main__":
    test_recip = sys.argv[1] if len(sys.argv) > 1 else "manju.papasani@gmail.com"
    run_live_test(recipient=test_recip)
