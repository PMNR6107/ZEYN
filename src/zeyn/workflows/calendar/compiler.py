"""
ZEYN_AI Calendar Workflow — Natural-Language Goal Compiler
Transforms natural-language calendar requests into a verified, canonical Calendar Contract.
Uses shared Core Engines:
- Core Temporal Engine (src.zeyn.core.temporal)
- Core Entity Engine (src.zeyn.core.entities)
- Core Grounding Engine (src.zeyn.core.grounding)
"""

from datetime import datetime, time
import re
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

from src.zeyn.core.contracts.calendar_contract import (
    CalendarActionType,
    CalendarValidationStatus,
    CanonicalCalendarContract,
)
from src.zeyn.core.entities.models import (
    EntityAuthorizationStatus,
    EntityResolutionStatus,
    ResolvedEntity,
)
from src.zeyn.core.entities.resolver import EntityResolver
from src.zeyn.core.grounding.ledger import GroundingLedger, GroundingSource
from src.zeyn.core.grounding.validator import GroundingValidator
from src.zeyn.core.temporal.calendar_rules import (
    DEFAULT_EVENT_DURATION_MINUTES,
    compute_event_window,
    format_rfc3339,
    parse_duration_minutes,
)
from src.zeyn.core.temporal.resolver import (
    DEFAULT_TIMEZONE,
    TemporalResolver,
    get_current_now,
)
from src.zeyn.core.temporal.schema import TemporalAnchor


class CalendarGoalCompiler:
    """
    Deterministic natural language to CanonicalCalendarContract compiler.
    Zero LLM hallucinations for dates, entities, or duration.
    """

    @classmethod
    def compile(
        cls,
        raw_goal: str,
        now: Optional[datetime] = None,
        user_tz: str = DEFAULT_TIMEZONE,
        calendar_id: str = "primary",
    ) -> CanonicalCalendarContract:
        from src.zeyn.intelligence.text_normalizer import TextNormalizer
        clean_goal = TextNormalizer.normalize(raw_goal)
        lower_goal = clean_goal.lower()
        ledger = GroundingLedger()

        # 1. TIMEZONE DETECTION
        active_tz = user_tz
        tz_patterns = [
            (r"\b(?:in\s+)?utc\b", "UTC"),
            (r"\b(?:in\s+)?gmt\b", "GMT"),
            (r"\b(?:in\s+)?pst\b", "America/Los_Angeles"),
            (r"\b(?:in\s+)?est\b", "America/New_York"),
            (r"\b(?:in\s+)?ist\b", "Asia/Kolkata"),
            (r"\basia/kolkata\b", "Asia/Kolkata"),
        ]
        for pat, tz_id in tz_patterns:
            if re.search(pat, lower_goal):
                active_tz = tz_id
                ledger.record("timezone", active_tz, GroundingSource.USER_EXPLICIT, raw_snippet=pat)
                break
        if "timezone" not in ledger.entries:
            ledger.record("timezone", active_tz, GroundingSource.SYSTEM_POLICY_DEFAULT, derivation_notes="Default user timezone")

        ref_now = now or get_current_now(active_tz)

        # 2. DURATION RESOLUTION
        duration_mins = parse_duration_minutes(clean_goal, default_minutes=DEFAULT_EVENT_DURATION_MINUTES)
        m_dur = re.search(r"\b(?:for\s+)?(?:half\s+an\s+hour|an\s+hour|\d+(?:\.\d+)?(?:-|\s*)(?:hours?|hrs?|minutes?|mins?))\b", lower_goal)
        if m_dur:
            ledger.record("duration_minutes", duration_mins, GroundingSource.USER_EXPLICIT, raw_snippet=m_dur.group(0))
        else:
            ledger.record("duration_minutes", duration_mins, GroundingSource.SYSTEM_POLICY_DEFAULT, derivation_notes="Standard 30 minute meeting default")

        # 2b. REMINDER RESOLUTION (Default 10 & 20 minutes before)
        reminder_mins: List[int] = [10, 20]
        explicit_reminders = re.findall(r"(?:remind(?:\s+me)?\s+)?(\d+)\s*(?:mins?|minutes?)\s*before", lower_goal)
        if explicit_reminders:
            reminder_mins = sorted(list(set(int(x) for x in explicit_reminders)))
            ledger.record("reminders_minutes", reminder_mins, GroundingSource.USER_EXPLICIT, raw_snippet=", ".join(explicit_reminders))
        else:
            ledger.record("reminders_minutes", reminder_mins, GroundingSource.SYSTEM_POLICY_DEFAULT, derivation_notes="Standard automatic 10m & 20m dual popup reminders")

        # 3. ATTENDEE / PERSON EXTRACTION & RESOLUTION
        attendee_queries: List[str] = []
        stopwords = {
            "a", "an", "the", "and", "meeting", "call", "sync", "event", "session", "discussion",
            "team", "code", "design", "review", "tomorrow", "today", "yesterday", "next",
            "this", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
            "sunday", "at", "for", "in", "on", "about", "with", "calendar",
            "had", "have", "has", "having", "make", "making", "create", "creating", "set", "setting", "up",
            "schedule", "scheduling", "presentation", "presetation", "presentaion", "demo", "talk", "prep",
            "project", "class", "exam", "viva", "defense", "workshop"
        }

        # Priority 1: Match "with <Name/Email...>"
        m_with = re.search(r"\bwith\s+([A-Za-z0-9_.,@\s-]+?)(?=\s+(?:tomorrow|tomorow|tommoow|tmrw|today|yesterday|next|this|on|at|in|about|regarding|for\s+\d|\d{1,2}:|\d{1,2}\s*(?:am|pm)|$))\b", clean_goal, re.IGNORECASE)
        # Priority 2: Match "schedule/invite <Name/Email...>"
        temporal_or_event_starts = r"^(?:had|have|has|make|create|set|next|this|tomorrow|tomorow|tommoow|tmrw|today|first|second|last|a|an|the|my|our|event|meeting|sync|call|session|review|class|exam|study|presentation|presetation|demo)\b"
        event_keywords = {
            "meeting", "session", "review", "class", "exam", "study", "sync", "discussion",
            "event", "call", "presentation", "presetation", "presentaion", "demo", "talk",
            "defense", "viva", "interview", "workshop", "webinar", "standup", "prep", "schedule"
        }
        is_schedule_noun = bool(re.search(r"\b(?:make|create|set\s+up)\s+(?:a\s+)?schedule\b", clean_goal, re.IGNORECASE))
        m_sch_match = re.search(r"\b(?:schedule|invite)\s+([A-Za-z0-9_.,@\s-]+?)(?=\s+(?:tomorrow|tomorow|tommoow|tmrw|today|yesterday|next|this|on|at|in|two|three|four|five|\d+\s+days|for\s+\d|\d{1,2}:|\d{1,2}\s*(?:am|pm)|$))\b", clean_goal, re.IGNORECASE)
        m_sch = None
        if m_sch_match and not is_schedule_noun:
            candidate = m_sch_match.group(1).strip()
            is_invite_cmd = bool(re.search(r"\binvite\b", m_sch_match.group(0), re.IGNORECASE))
            has_email = bool(re.search(r"[\w\.-]+@[\w\.-]+\.\w+", candidate))
            is_known_contact = False
            for c in EntityResolver._CONTACTS:
                if candidate.lower() in [c["name"].lower(), c.get("alias", "").lower(), c["email"].lower()]:
                    is_known_contact = True
                    break
            if (not re.search(temporal_or_event_starts, candidate, re.IGNORECASE)
                and " as " not in candidate.lower()
                and not any(kw in candidate.lower().split() for kw in event_keywords)
                and (is_invite_cmd or has_email or is_known_contact)):
                m_sch = m_sch_match

        target_match = m_with if m_with else m_sch
        if target_match:
            raw_cand = target_match.group(1).strip()
            # Split multiple attendees on ' and ' or ','
            chunks = re.split(r",|\band\b", raw_cand, flags=re.IGNORECASE)
            for chunk in chunks:
                words = chunk.strip().split()
                cand_words = [w for w in words if w.lower() not in stopwords]
                if cand_words:
                    cand = " ".join(cand_words)
                    attendee_queries.append(cand)

        # Also search for explicit email addresses anywhere in goal
        all_emails = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", clean_goal)
        for em in all_emails:
            if em not in attendee_queries:
                attendee_queries.append(em)

        resolved_attendees: List[ResolvedEntity] = []
        clarification_questions: List[str] = []

        if attendee_queries:
            entities, att_clarifications = EntityResolver.resolve_attendees(attendee_queries)
            resolved_attendees.extend(entities)
            clarification_questions.extend(att_clarifications)
            for ent in entities:
                ledger.record(
                    f"attendee:{ent.display_name}",
                    ent.email,
                    GroundingSource.VERIFIED_DIRECTORY if ent.resolution_source == "VERIFIED_DIRECTORY" else GroundingSource.USER_EXPLICIT,
                    raw_snippet=ent.display_name
                )
        else:
            ledger.record("attendees", [], GroundingSource.SYSTEM_POLICY_DEFAULT, derivation_notes="Solo event or unassigned attendees")

        # 4. TEMPORAL RESOLUTION
        # Check if temporal reference exists
        time_m = re.search(r"\b(\d{1,2}:\d{2}\s*(?:am|pm)?|\d{1,2}\s*(?:am|pm))\b", lower_goal)
        has_explicit_time = bool(time_m)
        has_time_period = any(p in lower_goal for p in ["morning", "afternoon", "evening", "tonight"])
        has_date_phrase = (
            any(w in lower_goal for w in ["today", "tomorrow", "yesterday", "next", "this", "in ", "two days", "days from now", "tommoow", "tomorow", "tmrw", "tommow", "tday", "yday"])
            or any(m in lower_goal for m in ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])
        )

        temporal_anchor: Optional[TemporalAnchor] = None
        if has_date_phrase or has_explicit_time or has_time_period:
            temporal_anchor = TemporalResolver.resolve(
                text=clean_goal,
                now=ref_now,
                user_tz=active_tz,
            )

        if not temporal_anchor or not temporal_anchor.resolved_date:
            clarification_questions.append("What date would you like to schedule this event for?")
            start_iso = ref_now.isoformat()
            end_iso = (ref_now).isoformat()
        elif not (has_explicit_time or has_time_period):
            clarification_questions.append("What time of day should this event start? (e.g. 10:00 AM)")
            start_iso = f"{temporal_anchor.resolved_date}T09:00:00"
            end_iso = f"{temporal_anchor.resolved_date}T09:30:00"
        else:
            # Full start and end times
            start_dt = datetime.fromisoformat(temporal_anchor.resolved_iso)
            start_dt, end_dt = compute_event_window(start_dt, duration_minutes=duration_mins, user_timezone=active_tz)
            start_iso = format_rfc3339(start_dt)
            end_iso = format_rfc3339(end_dt)
            ledger.record("start_time", start_iso, GroundingSource.CALCULATED_TEMPORAL, raw_snippet=temporal_anchor.original_expression, derivation_notes=temporal_anchor.resolution_basis)
            ledger.record("end_time", end_iso, GroundingSource.CALCULATED_TEMPORAL, derivation_notes=f"start_time + {duration_mins} mins")

        # 5. TITLE / TOPIC SYNTHESIS
        # Extract explicit event type (e.g. "Schedule a project review with Priya", "Schedule my GATE study session...", "Schedule a ZEYN team meeting with...")
        event_type_str = None
        m_ev_type = re.search(r"\b(?:schedule|set\s+up|create)\s+(?:a\s+|an\s+|my\s+|our\s+)?([A-Za-z0-9_ -]+?)\s+(?:with\b|for\s+[A-Za-z]|on\b|at\b|tomorrow|today|yesterday|next|this|two|in\s+\d|\d{1,2}:|\d{1,2}\s*(?:am|pm))", clean_goal, re.IGNORECASE)
        if m_ev_type:
            cand_type = m_ev_type.group(1).strip()
            if cand_type.lower() not in {"meeting", "call", "sync", "event", "a", "an", "the"}:
                event_type_str = cand_type

        # Extract topic (e.g. "about the ZEYN project", "regarding project review")
        topic_match = re.search(r"\b(?:about|regarding|on)\s+(?:the\s+)?([A-Za-z0-9_ -]+?)(?:\s+(?:tomorrow|today|at|for\s+\d+|in\s+\d+|with|and\s+send|and\s+email)|[.]?$)", clean_goal, re.IGNORECASE)
        topic_str = topic_match.group(1).strip() if topic_match else None
        if not topic_str:
            # Fallback for "for <topic>" (ignoring durations like "for 30 minutes", "for 1 hour")
            m_for = re.search(r"\bfor\s+(?:the\s+)?([A-Za-z0-9_ -]+?)(?:\s+(?:tomorrow|today|at|in\s+\d+|with|and\s+send)|[.]?$)", clean_goal, re.IGNORECASE)
            if m_for:
                cand_for = m_for.group(1).strip()
                if not any(u in cand_for.lower() for u in ["minute", "min", "hour", "hr", "half"]):
                    topic_str = cand_for

        if not topic_str:
            # Check for "as <topic>" e.g. "as fresher day in the college"
            m_as = re.search(r"\bas\s+([A-Za-z0-9_ -]+?)(?:\s+(?:tomorrow|today|at|in\s+\d+|with|evening|morning|afternoon|\d{1,2}\s*(?:am|pm))|[.]?$)", clean_goal, re.IGNORECASE)
            if m_as:
                topic_str = m_as.group(1).strip()

        if topic_str and topic_str.lower() in {"a", "an", "the"}:
            topic_str = None

        # Check for presentation / demo keywords
        has_pres = bool(re.search(r"\b(?:presentation|presetation|presentaion)\b", clean_goal, re.IGNORECASE))
        has_demo = bool(re.search(r"\b(?:demo|demonstration)\b", clean_goal, re.IGNORECASE))

        if has_pres:
            if topic_str:
                if topic_str.lower() in ["project", "the project"]:
                    title = "Project Presentation"
                elif topic_str.lower().endswith("presentation"):
                    title = topic_str.title()
                else:
                    title = f"{topic_str.title()} Presentation"
            else:
                title = "Project Presentation" if "project" in lower_goal else "Presentation"
        elif has_demo:
            if topic_str:
                title = f"{topic_str.title()} Demo"
            else:
                title = "Product Demo"
        elif event_type_str:
            clean_type = re.sub(r"\b(?:had\s+a|have\s+a|make\s+a\s+schedule|make\s+a)\b", "", event_type_str, flags=re.IGNORECASE).strip()
            title = (clean_type or event_type_str).title()
        elif resolved_attendees and resolved_attendees[0].display_name:
            att_name = resolved_attendees[0].display_name
            if topic_str:
                title = f"Meeting with {att_name}: {topic_str.title()}"
            else:
                title = f"Meeting with {att_name}"
        elif topic_str:
            title = topic_str.title()
        else:
            title = "Scheduled Meeting"

        ledger.record("title", title, GroundingSource.USER_EXPLICIT if (event_type_str or topic_str or has_pres or has_demo) else GroundingSource.SYSTEM_POLICY_DEFAULT)

        # 6. DESCRIPTION SYNTHESIS
        # Check for explicit description clause: "Add '...' to the description" or "Add ‘...’ to the description"
        explicit_description = None
        m_desc_add = re.search(r"(?:add|with)\s+['\"‘“](.*?)['\"’”]\s+(?:to\s+(?:the\s+)?description|in\s+(?:the\s+)?description)", clean_goal, re.IGNORECASE)
        if not m_desc_add:
            m_desc_add = re.search(r"add\s+(.*?)\s+(?:to\s+(?:the\s+)?description|in\s+(?:the\s+)?description)", clean_goal, re.IGNORECASE)
        if m_desc_add:
            explicit_description = m_desc_add.group(1).strip()

        description_lines = []
        if explicit_description:
            description_lines.append(explicit_description)
            description_lines.append("")
        description_lines.extend([
            f"Event created via ZEYN_AI Autonomous Execution Engine.",
            f"Goal: {clean_goal}",
        ])
        if topic_str:
            description_lines.append(f"Topic: {topic_str}")
        if resolved_attendees:
            description_lines.append(f"Participants: {', '.join([f'{a.display_name} <{a.email}>' for a in resolved_attendees if a.email])}")
        description = "\n".join(description_lines)
        ledger.record("description", description, GroundingSource.USER_EXPLICIT if explicit_description else GroundingSource.SYSTEM_POLICY_DEFAULT)

        # 7. VALIDATION STATUS
        validation_status = CalendarValidationStatus.VALID
        if clarification_questions:
            validation_status = CalendarValidationStatus.WAITING_FOR_USER

        return CanonicalCalendarContract(
            action=CalendarActionType.CREATE_EVENT,
            calendar_id=calendar_id,
            title=title,
            start_iso=start_iso,
            end_iso=end_iso,
            timezone=active_tz,
            duration_minutes=duration_mins,
            description=description,
            attendees=resolved_attendees,
            organizer_email=EntityResolver.DEFAULT_USER_EMAIL,
            reminders_minutes=reminder_mins,
            raw_goal=clean_goal,
            temporal_anchor=temporal_anchor,
            grounding_ledger=ledger,
            validation_status=validation_status,
            clarification_questions=clarification_questions,
        )
