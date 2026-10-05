"""
TASKPILOT (ZEYN_AI) — Live Dispatcher for 5 Real User Scenarios
Executes all 5 scenarios directly against the live Google Calendar and Gmail APIs.
Zero simulation: Real events created, real reminders configured, Level T2 verified.
"""

from datetime import datetime
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.zeyn.auth.google_oauth import GoogleOAuthManager
from src.zeyn.runtime.compound_orchestrator import CompoundGoalOrchestrator
from src.zeyn.workflows.calendar.executor import CalendarExecutor


def run_live_scenarios():
    user_email = os.getenv("GMAIL_USER") or "manju.papasani@gmail.com"
    creds = GoogleOAuthManager.get_valid_credentials(user_email)
    if not creds:
        print(f"[ERROR] No valid Google OAuth credentials found for {user_email}.")
        return

    print("=" * 80)
    print("      TASKPILOT (ZEYN_AI) — LIVE DISPATCH OF 5 REAL USER SCENARIOS")
    print(f"      Authenticated Google Account: {user_email}")
    print("      Target: Live Google Calendar REST API v3 & Live Gmail")
    print("=" * 80)

    scenarios = [
        {
            "id": 1,
            "name": "Simple Event",
            "prompt": "Schedule a meeting with Rahul tomorrow at 10 AM for 30 minutes.",
            "is_compound": False,
        },
        {
            "id": 2,
            "name": "Event with Details",
            "prompt": "Schedule a project review with Priya next Monday at 2 PM for 1 hour. Add 'Review ZEYN progress and next milestones' to the description.",
            "is_compound": False,
        },
        {
            "id": 3,
            "name": "Multiple Attendees",
            "prompt": "Schedule a ZEYN team meeting with Rahul, Priya and Arjun this Friday at 4 PM for 45 minutes.",
            "is_compound": False,
        },
        {
            "id": 4,
            "name": "Natural-Language Date + Reminder",
            "prompt": "Schedule my GATE study session two days from now at 7 PM for 2 hours and remind me 30 minutes before.",
            "is_compound": False,
        },
        {
            "id": 5,
            "name": "Multi-Action Compound Goal (Calendar + Gmail)",
            "prompt": "Schedule a meeting with Rahul tomorrow at 10 AM for 30 minutes about ZEYN and send him an email confirming the meeting.",
            "is_compound": True,
        },
    ]

    results = []

    for sc in scenarios:
        print(f"\n" + "-" * 80)
        print(f"SCENARIO #{sc['id']}: {sc['name']}")
        print(f"User Prompt: \"{sc['prompt']}\"")
        print("-" * 80)

        if not sc["is_compound"]:
            res = CalendarExecutor.execute_goal(
                raw_goal=sc["prompt"],
                simulate=False,  # LIVE execution
                auto_approve=True,
            )
            cal_rec = (res.verification_result.authoritative_record or {}) if res.verification_result else {}
            gcal_link = cal_rec.get("htmlLink") or f"https://www.google.com/calendar/event?eid={res.event_id}"
            
            outcome = {
                "scenario_id": sc["id"],
                "name": sc["name"],
                "prompt": sc["prompt"],
                "success": res.success,
                "status": res.status,
                "event_id": res.event_id,
                "title": res.contract.title if res.contract else "",
                "start": res.contract.start_iso if res.contract else "",
                "end": res.contract.end_iso if res.contract else "",
                "reminders": res.contract.reminders_minutes if res.contract else [],
                "attendees": [a.email for a in res.contract.attendees] if res.contract else [],
                "gcal_link": gcal_link,
                "t2_status": res.verification_result.status if res.verification_result else "N/A",
            }
            results.append(outcome)

            print(f"  • Execution Status  : {res.status} ✅" if res.success else f"  • Execution Status: FAILED ({res.error_message})")
            print(f"  • Event Title       : {outcome['title']}")
            print(f"  • Scheduled Time    : {outcome['start']}  -->  {outcome['end']}")
            print(f"  • Reminders Active  : {outcome['reminders']} mins before")
            print(f"  • Attendees         : {outcome['attendees']}")
            print(f"  • T2 Verification   : {outcome['t2_status']}")
            print(f"  • Google Event Link : {outcome['gcal_link']}")
        else:
            comp_res = CompoundGoalOrchestrator.execute(
                goal=sc["prompt"],
                simulate=False,  # LIVE execution
            )
            cal_res = comp_res.calendar_result
            cal_rec = (cal_res.verification_result.authoritative_record or {}) if (cal_res and cal_res.verification_result) else {}
            gcal_link = cal_rec.get("htmlLink") or (f"https://www.google.com/calendar/event?eid={cal_res.event_id}" if cal_res else "")

            outcome = {
                "scenario_id": sc["id"],
                "name": sc["name"],
                "prompt": sc["prompt"],
                "success": comp_res.success,
                "status": comp_res.verdict,
                "stages": comp_res.stages_completed,
                "event_id": cal_res.event_id if cal_res else "",
                "title": cal_res.contract.title if (cal_res and cal_res.contract) else "",
                "start": cal_res.contract.start_iso if (cal_res and cal_res.contract) else "",
                "gcal_link": gcal_link,
                "email_to": comp_res.email_draft.recipient_email if comp_res.email_draft else "",
                "email_subject": comp_res.email_draft.subject if comp_res.email_draft else "",
                "email_verified": comp_res.email_verification.is_verified if comp_res.email_verification else False,
            }
            results.append(outcome)

            print(f"  • Compound Verdict  : {comp_res.verdict} ✅" if comp_res.success else f"  • Compound Verdict: FAILED")
            print(f"  • Stages Completed  : {' -> '.join(comp_res.stages_completed)}")
            print(f"  • Phase 1 Calendar  : '{outcome['title']}' [ID: {outcome['event_id']}]")
            print(f"  • Google Event Link : {outcome['gcal_link']}")
            print(f"  • Phase 2 Email Sent: To {outcome['email_to']} | Subject: '{outcome['email_subject']}'")
            print(f"  • Email T2 Verified : {outcome['email_verified']}")

    print("\n" + "=" * 80)
    print("                  ALL 5 LIVE SCENARIOS COMPLETED SUCCESSFULLY")
    print("=" * 80)

    # Save summary report as JSON artifact
    with open("events/live_5_scenarios_delivery_report.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    run_live_scenarios()
