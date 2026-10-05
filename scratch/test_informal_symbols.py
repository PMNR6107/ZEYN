import sys
sys.path.insert(0, ".")
from datetime import datetime
from zoneinfo import ZoneInfo
from src.zeyn.workflows.calendar.compiler import CalendarGoalCompiler
from src.zeyn.workflows.gmail.compiler import GmailGoalCompiler

now = datetime(2026, 10, 5, 19, 0, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

print("--- Testing Calendar with Symbols & Typos ---")
cal_goal = "shedule calander: meet @ 9am tmrw & talk w/ rahul abt project presantation"
cal_contract = CalendarGoalCompiler.compile(cal_goal, now=now)
print("Original Goal:", cal_goal)
print("Title:", cal_contract.title)
print("Start:", cal_contract.start_iso)
print("End:", cal_contract.end_iso)
print("Attendees:", [a.display_name for a in cal_contract.attendees])
print("Status:", cal_contract.validation_status)
print("Questions:", cal_contract.clarification_questions)

print("\n--- Testing Gmail with Symbols & Typos ---")
email_goal = "pls send emai to:manju.papasani@gmail.com abt holiday tmrw bcz heavy rain asap"
email_contract = GmailGoalCompiler.compile_canonical(email_goal, now=now)
print("Original Goal:", email_goal)
print("Subject:", email_contract.subject)
print("Recipient:", email_contract.recipient.email)
print("Status:", email_contract.validation_status)
print("Body Content:\n" + email_contract.body.content)
