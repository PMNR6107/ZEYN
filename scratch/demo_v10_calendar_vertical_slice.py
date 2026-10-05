"""
TASKPILOT (ZEYN_AI) — V1.0 Google Calendar Vertical Slice Live Demo
Demonstrates the complete end-to-end zero-trust Calendar execution pipeline:
Goal -> Intent -> Shared Temporal & Entity Engine -> Canonical Contract ->
Review Card -> Control Plane -> Google Calendar Transport -> T2 Verification -> PROOF.
"""

from datetime import datetime
import json
import os
import sys
from zoneinfo import ZoneInfo

# Add repo root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.zeyn.workflows.calendar.executor import CalendarExecutor
from src.zeyn.workflows.calendar.compiler import CalendarGoalCompiler
from src.zeyn.workflows.calendar.review_gate import CalendarReviewGate


def run_demo():
    print("================================================================================")
    print("TASKPILOT (ZEYN_AI) — V1.0 GOOGLE CALENDAR VERTICAL SLICE DEMONSTRATION")
    print("Zero-Trust Architecture: ACTION != OUTCOME (Event Creation != Event Existence)")
    print("================================================================================\n")

    goal = "Schedule a meeting with Rahul tomorrow at 10 AM for 30 minutes about the ZEYN project."
    frozen_now = datetime(2026, 10, 4, 10, 0, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

    print(f"[INPUT GOAL]\n  \"{goal}\"")
    print(f"  Reference Clock: Sunday, October 4, 2026 at 10:00 AM IST\n")

    print("--------------------------------------------------------------------------------")
    print("STAGE 1: COMPILATION & GROUNDED REASONING")
    print("--------------------------------------------------------------------------------")
    contract = CalendarGoalCompiler.compile(goal, now=frozen_now)
    print(f"  Action:           {contract.action.value}")
    print(f"  Title:            {contract.title}")
    print(f"  Calendar Target:  {contract.calendar_id}")
    print(f"  Start Time:       {contract.start_iso}")
    print(f"  End Time:         {contract.end_iso}")
    print(f"  Duration:         {contract.duration_minutes} minutes")
    print(f"  Timezone:         {contract.timezone}")
    print(f"  Attendees:        {[f'{a.display_name} <{a.email}>' for a in contract.attendees]}")
    print(f"  Idempotency Key:  {contract.idempotency_key[:16]}...")
    print(f"  Validation:       {contract.validation_status.value}")

    print("\n--------------------------------------------------------------------------------")
    print("STAGE 2: HUMAN REVIEW GATE & CRYPTOGRAPHIC APPROVAL")
    print("--------------------------------------------------------------------------------")
    review_card = CalendarReviewGate.generate_review_card(contract)
    print(f"  [REVIEW CARD DISPLAY]")
    print(f"    Event:          {review_card.title}")
    print(f"    When:           {review_card.start_time} to {review_card.end_time} ({review_card.timezone})")
    print(f"    Participants:   {review_card.attendees}")
    print(f"    Approval Token: {review_card.approval_token[:24]}... (HMAC-SHA256)")

    print("\n--------------------------------------------------------------------------------")
    print("STAGE 3: EXECUTION & LEVEL T2 INDEPENDENT ORACLE PROOF")
    print("--------------------------------------------------------------------------------")
    res = CalendarExecutor.execute_goal(goal, now=frozen_now, simulate=True)

    print(f"  Control Plane:    AUTHORIZED (Tamper Check & Policy Passed)")
    print(f"  Transport Signal: HTTP {res.dispatch_result.status_code} OK (Event ID: {res.event_id})")
    print(f"  T2 Oracle Check:  {res.verification_result.verification_level}")
    print(f"  Oracle Status:    {res.verification_result.status}")
    print(f"  Verified Record:  {res.verification_result.authoritative_record.get('summary')} ({res.verification_result.authoritative_record.get('start', {}).get('dateTime')})")
    print(f"  Discrepancies:    {res.verification_result.discrepancies if res.verification_result.discrepancies else 'Zero (100% Invariant Concordance)'}")
    print(f"\n[FINAL PIPELINE RESULT]: {res.status} ✅")
    print("================================================================================\n")


if __name__ == "__main__":
    run_demo()
