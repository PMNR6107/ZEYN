"""
ZEYN_AI Calendar Workflow — Transport Adapter
Dispatches calendar event creation to Google Calendar REST API v3.
Supports both live Google Workspace OAuth and deterministic testing/simulation.
Enforces the fundamental architectural invariant:
Action Signal (HTTP 200 POST response) != Authoritative State (authoritative event existence).
"""

from datetime import datetime, timezone
import json
import os
import random
import string
from typing import Any, Dict, List, Optional
import httpx
from pydantic import BaseModel

from src.zeyn.auth.google_oauth import GoogleOAuthCredentials, GoogleOAuthManager
from src.zeyn.core.contracts.calendar_contract import CanonicalCalendarContract


class TransportDispatchResult(BaseModel):
    success: bool
    status_code: int
    event_id: Optional[str] = None
    raw_response: Dict[str, Any] = {}
    error_message: Optional[str] = None


class CalendarTransport:
    """
    HTTP client for Google Calendar API v3.
    """

    GOOGLE_CALENDAR_API_BASE = "https://www.googleapis.com/calendar/v3"

    # Simulated Authoritative Google Calendar Backend Store for testing and offline environments
    _MOCK_CALENDAR_STORE: Dict[str, Dict[str, Any]] = {}
    _FAULT_INJECTION_MODE: Optional[str] = None  # None, "SILENT_FAILURE", "DELAYED_VISIBILITY", "HTTP_500", "TIMEOUT"
    _DELAYED_VISIBILITY_ATTEMPTS: Dict[str, int] = {}

    @classmethod
    def reset_mock_store(cls) -> None:
        """Resets the mock store and fault injection hooks."""
        cls._MOCK_CALENDAR_STORE.clear()
        cls._FAULT_INJECTION_MODE = None
        cls._DELAYED_VISIBILITY_ATTEMPTS.clear()

    @classmethod
    def set_fault_injection(cls, mode: Optional[str]) -> None:
        cls._FAULT_INJECTION_MODE = mode

    @classmethod
    def dispatch_create_event(
        cls,
        contract: CanonicalCalendarContract,
        credentials: Optional[GoogleOAuthCredentials] = None,
        simulate: bool = False,
    ) -> TransportDispatchResult:
        """
        Creates an event in the target Google Calendar.
        """
        # Determine execution mode: live vs simulation
        if credentials is None and not simulate:
            configured_user = os.getenv("GMAIL_USER") or os.getenv("GOOGLE_USER_EMAIL")
            if configured_user and GoogleOAuthManager.is_connected(configured_user):
                credentials = GoogleOAuthManager.get_valid_credentials(configured_user)

        use_sim = simulate or (credentials is None and not os.getenv("GOOGLE_OAUTH_CLIENT_ID"))

        payload = {
            "summary": contract.title,
            "description": contract.description or "",
            "start": {
                "dateTime": contract.start_iso,
                "timeZone": contract.timezone,
            },
            "end": {
                "dateTime": contract.end_iso,
                "timeZone": contract.timezone,
            },
            "attendees": [
                {"email": a.email, "displayName": a.display_name}
                for a in contract.attendees if a.email
            ],
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "popup", "minutes": m}
                    for m in (contract.reminders_minutes or [10, 20])
                ],
            },
        }

        # 1. Fault Injection Checks
        if cls._FAULT_INJECTION_MODE == "TIMEOUT":
            return TransportDispatchResult(
                success=False,
                status_code=504,
                error_message="Google Calendar API Gateway Timeout after 30000ms",
            )
        elif cls._FAULT_INJECTION_MODE == "HTTP_500":
            return TransportDispatchResult(
                success=False,
                status_code=500,
                error_message="Google Calendar internal server error: Backend lock contention",
            )

        # 2. Simulation Mode
        if use_sim:
            event_id = f"gcal_evt_{''.join(random.choices(string.ascii_lowercase + string.digits, k=16))}"
            response_data = {
                "id": event_id,
                "status": "confirmed",
                "summary": contract.title,
                "start": {"dateTime": contract.start_iso, "timeZone": contract.timezone},
                "end": {"dateTime": contract.end_iso, "timeZone": contract.timezone},
                "attendees": payload["attendees"],
                "created": datetime.now(timezone.utc).isoformat(),
            }

            # Fault: SILENT FAILURE (API claims success, but backend dropped the write)
            if cls._FAULT_INJECTION_MODE == "SILENT_FAILURE":
                # Do NOT write to _MOCK_CALENDAR_STORE
                return TransportDispatchResult(
                    success=True,
                    status_code=200,
                    event_id=event_id,
                    raw_response=response_data,
                )

            # Fault: DELAYED VISIBILITY (Event appears only after subsequent poll attempts)
            if cls._FAULT_INJECTION_MODE == "DELAYED_VISIBILITY":
                cls._DELAYED_VISIBILITY_ATTEMPTS[event_id] = 0
                # Staged in separate holding dict
                cls._MOCK_CALENDAR_STORE[f"delayed_{event_id}"] = response_data
                return TransportDispatchResult(
                    success=True,
                    status_code=200,
                    event_id=event_id,
                    raw_response=response_data,
                )

            # Nominal write to authoritative backend store
            cls._MOCK_CALENDAR_STORE[event_id] = response_data

            # Persist to database CalendarEventRecord
            try:
                from mock_env.database import get_mock_session, CalendarEventRecord
                db_sess = get_mock_session()
                rec = CalendarEventRecord(
                    event_id=event_id,
                    title=contract.title,
                    start_time=contract.start_iso,
                    end_time=contract.end_iso,
                    attendees=", ".join([f"{a.display_name} <{a.email}>" for a in contract.attendees if a.email]),
                    status="CONFIRMED"
                )
                db_sess.add(rec)
                db_sess.commit()
                db_sess.close()
            except Exception:
                pass

            return TransportDispatchResult(
                success=True,
                status_code=200,
                event_id=event_id,
                raw_response=response_data,
            )

        # 3. Live Google Calendar REST API Execution
        try:
            url = f"{cls.GOOGLE_CALENDAR_API_BASE}/calendars/{contract.calendar_id}/events"
            if payload.get("attendees"):
                url += "?sendUpdates=all"
            headers = {
                "Authorization": f"Bearer {credentials.access_token}",
                "Content-Type": "application/json",
            }
            from src.zeyn.auth.http_pool import GoogleApiClientPool
            client = GoogleApiClientPool.get_client()
            res = client.post(url, json=payload, headers=headers)
            if res.status_code in [200, 201]:
                data = res.json()
                try:
                    from mock_env.database import get_mock_session, CalendarEventRecord
                    db_sess = get_mock_session()
                    rec = CalendarEventRecord(
                        event_id=data.get("id"),
                        title=contract.title,
                        start_time=contract.start_iso,
                        end_time=contract.end_iso,
                        attendees=", ".join([f"{a.display_name} <{a.email}>" for a in contract.attendees if a.email]),
                        status="CONFIRMED"
                    )
                    db_sess.add(rec)
                    db_sess.commit()
                    db_sess.close()
                except Exception:
                    pass

                return TransportDispatchResult(
                    success=True,
                    status_code=res.status_code,
                    event_id=data.get("id"),
                    raw_response=data,
                )
            else:
                return TransportDispatchResult(
                    success=False,
                    status_code=res.status_code,
                    error_message=f"Google Calendar API returned error {res.status_code}: {res.text}",
                )
        except Exception as e:
            return TransportDispatchResult(
                success=False,
                status_code=500,
                error_message=f"Network or transport exception connecting to Google Calendar API: {str(e)}",
            )

    @classmethod
    def check_conflicts(
        cls,
        calendar_id: str,
        start_iso: str,
        end_iso: str,
        credentials: Optional[GoogleOAuthCredentials] = None,
        simulate: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        Pre-flight conflict probe: detects existing commitments overlapping with [start_iso, end_iso].
        """
        if credentials is None and not simulate:
            configured_user = os.getenv("GMAIL_USER") or os.getenv("GOOGLE_USER_EMAIL")
            if configured_user and GoogleOAuthManager.is_connected(configured_user):
                credentials = GoogleOAuthManager.get_valid_credentials(configured_user)

        use_sim = simulate or (credentials is None and not os.getenv("GOOGLE_OAUTH_CLIENT_ID"))
        conflicts = []

        if use_sim:
            for ev_id, ev_data in cls._MOCK_CALENDAR_STORE.items():
                ev_start = ev_data.get("start", {}).get("dateTime", "")
                ev_end = ev_data.get("end", {}).get("dateTime", "")
                if ev_start and ev_end and start_iso < ev_end and end_iso > ev_start:
                    conflicts.append({"id": ev_id, "summary": ev_data.get("summary", "Existing Event")})
            return conflicts

        try:
            from src.zeyn.auth.http_pool import GoogleApiClientPool
            client = GoogleApiClientPool.get_client()
            url = f"{cls.GOOGLE_CALENDAR_API_BASE}/calendars/{calendar_id}/events"
            headers = {
                "Authorization": f"Bearer {credentials.access_token}",
                "Accept": "application/json",
            }
            params = {
                "timeMin": start_iso,
                "timeMax": end_iso,
                "singleEvents": "true",
            }
            res = client.get(url, headers=headers, params=params)
            if res.status_code == 200:
                data = res.json()
                for item in data.get("items", []):
                    if item.get("status") != "cancelled":
                        conflicts.append({
                            "id": item.get("id"),
                            "summary": item.get("summary", "(No title)"),
                            "start": item.get("start", {}).get("dateTime"),
                            "end": item.get("end", {}).get("dateTime"),
                        })
        except Exception:
            pass
        return conflicts
