import sys
sys.path.insert(0, ".")
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()

from src.zeyn.workflows.gmail.executor import GmailWorkflowExecutor

raw_goal = "send mail to manju.papasani@gmail.com from 2024cse.r270@svce.edu.in, regading tomoorow is holiday due to heavy rain"
now = datetime(2026, 10, 5, 17, 5, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

print("Executing Gmail Workflow for:", raw_goal)
draft, message, report = GmailWorkflowExecutor.process_request(raw_goal, now=now)

print("\n--- Execution Report ---")
print("Verdict:", report.verdict)
print("Is T2 Verified:", report.is_verified)
print("Summary:", report.summary)

print("\n--- Compiled Draft ---")
print("Subject:", draft.subject)
print("Recipient:", draft.recipient_email)
print("Sender:", draft.sender_email)
print("Message ID:", draft.message_id)
print("Google Message ID:", draft.google_message_id)
print("\nBody:\n" + draft.body)
