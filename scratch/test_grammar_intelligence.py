import sys
sys.path.insert(0, ".")
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from src.zeyn.workflows.calendar.compiler import CalendarGoalCompiler
from src.zeyn.core.temporal.resolver import TemporalResolver

now = datetime(2026, 10, 5, 16, 41, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
raw_goal = "for tommoow make a schedule had a presetation about the project at 9 am"

# Check temporal resolver
anchor = TemporalResolver.resolve(raw_goal, now=now, user_tz="Asia/Kolkata")
print("Temporal anchor:", anchor)
if anchor:
    print("Resolved ISO:", anchor.resolved_iso)

contract = CalendarGoalCompiler.compile(raw_goal, now=now)
print("\nContract:")
print("Title:", contract.title)
print("Start:", contract.start_iso)
print("End:", contract.end_iso)
print("Attendees:", contract.attendees)
print("Status:", contract.validation_status)
print("Questions:", contract.clarification_questions)
