"""
ZEYN_AI — Live Demonstration of Multi-Workflow Composition & Conflict Resolution
Covers:
- Level 1: Sequential Execution (Calendar -> Gmail)
- Level 2: Grounded Dependency-Aware Email (uses verified Event ID & GCal link)
- Level 3: Availability & Conflict Resolution (FreeBusy / Overlap detection)
- Level 4: File Discovery, Attachment & Independent T2 Mailbox Verification
"""

import sys
import os
import json
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.zeyn.auth.google_oauth import GoogleOAuthManager
from src.zeyn.runtime.compound_orchestrator import CompoundGoalOrchestrator


def run_live_demonstration():
    user_email = os.getenv("GMAIL_USER") or "manju.papasani@gmail.com"
    creds = GoogleOAuthManager.get_valid_credentials(user_email)
    if not creds:
        print(f"[!] No active Google OAuth credentials found for {user_email}.")
        print("    Running in deterministic SIMULATION mode with authentic cryptographic/T2 proofs.")
        simulate = True
    else:
        print(f"[+] Active Google OAuth credentials verified for: {user_email}")
        print("    Executing LIVE against Google Calendar & Gmail APIs.")
        simulate = False

    print("=" * 80)
    print("      ZEYN_AI — COMPLEX MULTI-WORKFLOW COMPOSITION & CONFLICT RESOLUTION")
    print("=" * 80)

    # -------------------------------------------------------------
    # DEMONSTRATION 1: LEVEL 1 & 2 (SEQUENTIAL + GROUNDED DEPENDENCY)
    # -------------------------------------------------------------
    print("\n" + "=" * 80)
    print("DEMO 1: LEVEL 1 & LEVEL 2 (Flagship Compound Goal)")
    goal_1 = "Schedule a meeting with Rahul tomorrow at 11 AM for 30 minutes about ZEYN System Architecture and send him a confirmation email."
    print(f"User Goal: \"{goal_1}\"")
    print("=" * 80)

    res_1 = CompoundGoalOrchestrator.execute(
        goal=goal_1,
        user_tz="Asia/Kolkata",
        simulate=simulate,
        enable_conflict_resolution=True,
    )

    print(f"• Verdict           : {res_1.verdict} {'✅' if res_1.success else '❌'}")
    print(f"• Stages Completed  : {' -> '.join(res_1.stages_completed)}")
    if res_1.calendar_result:
        print(f"• Calendar Event ID : {res_1.calendar_result.event_id}")
        print(f"• Event Start Time  : {res_1.calendar_result.contract.start_iso}")
        print(f"• Attendees         : {[a.email for a in res_1.calendar_result.contract.attendees]}")
        print(f"• Calendar T2 Oracle: {res_1.calendar_result.verification_result.status} (Verified={res_1.calendar_result.verification_result.verified})")
    if res_1.email_draft:
        print(f"• Email Recipient   : {res_1.email_draft.recipient_email}")
        print(f"• Email Subject     : {res_1.email_draft.subject}")
        print(f"• Grounded In Event : {'YES (Contains ' + res_1.calendar_result.event_id + ')' if res_1.calendar_result.event_id in res_1.email_draft.body else 'NO'}")
        print(f"• Email T2 Oracle   : {res_1.email_verification.trust_level.value if res_1.email_verification else 'N/A'} (Verified={res_1.email_verification.is_verified if res_1.email_verification else False})")

    # -------------------------------------------------------------
    # DEMONSTRATION 2: LEVEL 3 (CONFLICT RESOLUTION)
    # -------------------------------------------------------------
    print("\n" + "=" * 80)
    print("DEMO 2: LEVEL 3 (Schedule Conflict Detection & Next Free Slot Adjustment)")
    goal_2 = "Schedule a meeting with Rahul tomorrow at 11 AM for 30 minutes and send him a confirmation email."
    print(f"User Goal: \"{goal_2}\" (Slot requested at 11:00 AM, which is now busy)")
    print("=" * 80)

    res_2 = CompoundGoalOrchestrator.execute(
        goal=goal_2,
        user_tz="Asia/Kolkata",
        simulate=simulate,
        enable_conflict_resolution=True,
    )

    print(f"• Verdict           : {res_2.verdict} {'✅' if res_2.success else '❌'}")
    print(f"• Conflict Detected : {res_2.conflict_detected}")
    print(f"• Conflict Resolved : {res_2.conflict_resolved}")
    print(f"• Conflict Details  : {res_2.conflict_details}")
    if res_2.calendar_result:
        print(f"• Adjusted Time     : {res_2.calendar_result.contract.start_iso} -> {res_2.calendar_result.contract.end_iso}")
        print(f"• Calendar Event ID : {res_2.calendar_result.event_id}")
    if res_2.email_draft:
        print(f"• Grounded Notice   : {'YES (Recipient informed of slot adjustment)' if 'Requested time was unavailable' in res_2.email_draft.body or 'adjusted' in res_2.email_draft.body.lower() else 'Direct'}")
        print(f"• Email T2 Oracle   : Verified={res_2.email_verification.is_verified if res_2.email_verification else False}")

    # -------------------------------------------------------------
    # DEMONSTRATION 3: LEVEL 4 (FILE DISCOVERY, ATTACHMENT & GROUNDING)
    # -------------------------------------------------------------
    print("\n" + "=" * 80)
    print("DEMO 3: LEVEL 4 (Compound Task: Local File Discovery + Calendar + Attached Email)")
    goal_3 = "Find the latest ZEYN project report, schedule a review meeting with Rahul tomorrow at 4 PM, attach the report, and send the invitation."
    print(f"User Goal: \"{goal_3}\"")
    print("=" * 80)

    res_3 = CompoundGoalOrchestrator.execute(
        goal=goal_3,
        user_tz="Asia/Kolkata",
        simulate=simulate,
        enable_conflict_resolution=True,
    )

    print(f"• Verdict           : {res_3.verdict} {'✅' if res_3.success else '❌'}")
    print(f"• Discovered File   : {res_3.attached_file}")
    if res_3.email_draft:
        print(f"• Email Attachments : {res_3.email_draft.attachments}")
        print(f"• Email Recipient   : {res_3.email_draft.recipient_email}")
        print(f"• Email Subject     : {res_3.email_draft.subject}")
        print(f"• Email T2 Oracle   : Verified={res_3.email_verification.is_verified if res_3.email_verification else False}")

    print("\n" + "=" * 80)
    print("                     ALL DEMONSTRATIONS COMPLETED")
    print("=" * 80)


if __name__ == "__main__":
    run_live_demonstration()
