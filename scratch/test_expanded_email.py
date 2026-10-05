import sys
sys.path.insert(0, ".")
from datetime import datetime
from zoneinfo import ZoneInfo
from src.zeyn.workflows.gmail.compiler import GmailGoalCompiler

raw_goal = "send mail to manju.papasani@gmail.com from 2024cse.r270@svce.edu.in, regading tomoorow is holiday due to heavy rain"
now = datetime(2026, 10, 5, 16, 50, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

contract = GmailGoalCompiler.compile_canonical(raw_goal, now=now)
print("--- Compiled Contract ---")
print("Subject:", contract.subject)
print("Recipient:", contract.recipient.email)
print("Sender:", contract.sender.email)
print("\nBody Content:\n" + contract.body.content)
