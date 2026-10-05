import sys
sys.path.insert(0, ".")
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()

from src.zeyn.workflows.calendar.executor import CalendarExecutor
from src.zeyn.auth.google_oauth import GoogleOAuthManager

raw_goal = "for tommoow make a schedule had a presetation about the project at 9 am"
now = datetime(2026, 10, 5, 16, 45, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

print("Testing Calendar Execution for:", raw_goal)
result = CalendarExecutor.execute_goal(
    raw_goal=raw_goal,
    now=now,
    user_tz="Asia/Kolkata",
    auto_approve=True,
)

print("\n--- Execution Result ---")
print("Success:", result.success)
print("Status:", result.status)
print("Event ID:", result.event_id)
print("Contract Title:", result.contract.title)
print("Contract Start:", result.contract.start_iso)
print("Contract End:", result.contract.end_iso)
print("Clarifications:", result.clarifications_needed)
print("Error Message:", result.error_message)

if result.dispatch_result:
    print("\nDispatch Result:")
    print("Success:", result.dispatch_result.success)
    print("Status Code:", result.dispatch_result.status_code)
    print("Event ID:", result.dispatch_result.event_id)

if result.verification_result:
    print("\nVerification Result:")
    print("Verified:", result.verification_result.verified)
    print("Verification Level:", result.verification_result.verification_level)
    print("Discrepancies:", result.verification_result.discrepancies)
    print("Authoritative Record ID:", result.verification_result.authoritative_record.get("id"))
    print("Authoritative Record Status:", result.verification_result.authoritative_record.get("status"))
