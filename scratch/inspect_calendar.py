"""
TASKPILOT (ZEYN_AI) — Calendar Event Inspector
Inspects all persisted calendar events in the PostgreSQL / SQLite database.
Equivalent to checking your Sent Mailbox for emails.
"""

from datetime import datetime
import os
import sys

# Ensure repo root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from mock_env.database import CalendarEventRecord, get_mock_session


def inspect_events():
    session = get_mock_session()
    try:
        events = session.query(CalendarEventRecord).order_by(CalendarEventRecord.created_at.desc()).all()
        print("\n" + "=" * 80)
        print("          TASKPILOT (ZEYN_AI) — AUTHORITATIVE CALENDAR EVENT STORE")
        print("=" * 80)
        print(f"Total Persisted Events Found: {len(events)}\n")

        if not events:
            print("  (No events found in the database. Run `python scratch/interactive_calendar_runner.py` to create one!)")
            print("=" * 80 + "\n")
            return

        for idx, evt in enumerate(events, 1):
            print(f"[{idx}] Event ID  : {evt.event_id}")
            print(f"    Title     : {evt.title}")
            print(f"    When      : {evt.start_time}  -->  {evt.end_time}")
            print(f"    Attendees : {evt.attendees}")
            print(f"    Location  : {evt.location}")
            print(f"    Status    : {evt.status}")
            print(f"    Logged At : {evt.created_at}")
            print("-" * 80)
        print("=" * 80 + "\n")
    finally:
        session.close()


if __name__ == "__main__":
    inspect_events()
