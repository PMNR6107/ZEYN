"""
ZEYN_AI Gmail Intelligence Blueprint v1.1 — Deterministic Temporal Resolver
Converts natural language dates and times into exact ISO-8601 timestamps.
Core Invariant: Model never invents a date. Calculation is deterministic using:
Current Date + Current Time + User Timezone + Temporal Expression.
"""

from datetime import date, datetime, time, timedelta, timezone
import re
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

from src.zeyn.workflows.gmail.schema import TemporalAnchor


class TemporalResolver:
    """
    Deterministic resolver for natural language date and time expressions.
    Preserves both raw expression and absolute mathematical basis for auditing.
    """

    DEFAULT_TIMEZONE = "Asia/Kolkata"
    TZ_OFFSET = timezone(timedelta(hours=5, minutes=30))

    WEEKDAYS = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    MONTHS = {
        "january": 1, "jan": 1,
        "february": 2, "feb": 2,
        "march": 3, "mar": 3,
        "april": 4, "apr": 4,
        "may": 5,
        "june": 6, "jun": 6,
        "july": 7, "jul": 7,
        "august": 8, "aug": 8,
        "september": 9, "sep": 9, "sept": 9,
        "october": 10, "oct": 10,
        "november": 11, "nov": 11,
        "december": 12, "dec": 12,
    }

    @classmethod
    def get_current_now(cls, tz_str: str = DEFAULT_TIMEZONE) -> datetime:
        """Returns current timezone-aware datetime."""
        try:
            tz = ZoneInfo(tz_str)
            return datetime.now(tz)
        except Exception:
            return datetime.now(cls.TZ_OFFSET)

    @classmethod
    def resolve(
        cls,
        text: str,
        now: Optional[datetime] = None,
        user_tz: str = DEFAULT_TIMEZONE
    ) -> Optional[TemporalAnchor]:
        """
        Extracts and resolves temporal expressions from natural language text.
        Returns TemporalAnchor containing resolved date, time, iso, and basis.
        """
        ref_now = now or cls.get_current_now(user_tz)
        clean_text = text.lower()

        # 0. Check for unanchored/indeterminate expressions (e.g. "sometime this year", "sometime next week")
        m_sometime = re.search(r"\b(?:sometime|some\s+time)\b(?:\s+(?:this|next|in)?\s*[a-z0-9_-]+)?", clean_text)
        if m_sometime:
            expr_found = m_sometime.group(0).strip()
            return TemporalAnchor(
                original_expression=expr_found,
                timezone=user_tz,
                resolution_basis="INDETERMINATE_TEMPORAL_WINDOW",
                is_ambiguous=True,
                ambiguity_reason=f"The expression '{expr_found}' does not specify an exact date or execution time. Please provide a specific date and time."
            )

        # 1. Ambiguous Date Check (e.g. 10/11 or 04/05 where both numbers are <= 12)
        ambig_match = re.search(r"\b(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?\b", text)
        if ambig_match:
            n1 = int(ambig_match.group(1))
            n2 = int(ambig_match.group(2))
            yr = ambig_match.group(3)
            # If both numbers <= 12 and different, it's ambiguous between Day/Month and Month/Day
            if 1 <= n1 <= 12 and 1 <= n2 <= 12 and n1 != n2:
                month1_name = [k for k, v in cls.MONTHS.items() if v == n1 and len(k) > 3][0].capitalize()
                month2_name = [k for k, v in cls.MONTHS.items() if v == n2 and len(k) > 3][0].capitalize()
                return TemporalAnchor(
                    original_expression=ambig_match.group(0),
                    timezone=user_tz,
                    resolution_basis="AMBIGUOUS_NUMERIC_DATE_FORMAT",
                    is_ambiguous=True,
                    ambiguity_reason=f"Do you mean {month1_name} {n2} or {month2_name} {n1}?"
                )

        # 2. Extract explicit time of day (e.g. 10 AM, 5:30 PM, 17:00)
        resolved_time: Optional[time] = None
        time_basis = ""
        time_match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", clean_text)
        
        # Check standard time keywords
        if "morning" in clean_text:
            resolved_time = time(9, 0)
            time_basis = "standard morning default (09:00)"
        elif "afternoon" in clean_text:
            resolved_time = time(14, 0)
            time_basis = "standard afternoon default (14:00)"
        elif "evening" in clean_text or "tonight" in clean_text:
            resolved_time = time(18, 0)
            time_basis = "standard evening default (18:00)"

        if time_match and (time_match.group(3) or ":" in time_match.group(0)):
            hr = int(time_match.group(1))
            mn = int(time_match.group(2)) if time_match.group(2) else 0
            meridiem = time_match.group(3)
            if meridiem:
                if meridiem == "pm" and hr < 12:
                    hr += 12
                elif meridiem == "am" and hr == 12:
                    hr = 0
            if 0 <= hr <= 23 and 0 <= mn <= 59:
                resolved_time = time(hr, mn)
                time_basis = f"explicit time: {hr:02d}:{mn:02d}"

        # 3. Resolve Date
        resolved_date: Optional[date] = None
        orig_expr = ""
        date_basis = ""

        # Relative days
        if "today" in clean_text:
            resolved_date = ref_now.date()
            orig_expr = "today"
            date_basis = "current_date"
        elif "tomorrow" in clean_text:
            resolved_date = ref_now.date() + timedelta(days=1)
            orig_expr = "tomorrow"
            date_basis = f"current_date ({ref_now.date()}) + 1 day"
        elif "yesterday" in clean_text:
            resolved_date = ref_now.date() - timedelta(days=1)
            orig_expr = "yesterday"
            date_basis = f"current_date ({ref_now.date()}) - 1 day"
        elif "tonight" in clean_text:
            resolved_date = ref_now.date()
            orig_expr = "tonight"
            date_basis = "current_date evening"

        # "in X days" / "in X weeks"
        in_match = re.search(r"\bin\s+(\d+)\s+(day|days|week|weeks)\b", clean_text)
        if in_match:
            num = int(in_match.group(1))
            unit = in_match.group(2)
            orig_expr = in_match.group(0)
            if "day" in unit:
                resolved_date = ref_now.date() + timedelta(days=num)
                date_basis = f"current_date ({ref_now.date()}) + {num} days"
            else:
                resolved_date = ref_now.date() + timedelta(weeks=num)
                date_basis = f"current_date ({ref_now.date()}) + {num} weeks"

        # Days of the week (e.g., next Monday, this Friday)
        for w_name, w_idx in cls.WEEKDAYS.items():
            if w_name in clean_text:
                curr_w = ref_now.weekday()
                if "next " + w_name in clean_text:
                    days_ahead = (w_idx - curr_w) % 7
                    if days_ahead == 0:
                        days_ahead = 7
                    # Next week's occurrence
                    days_ahead += 7 if days_ahead < 7 else 0
                    resolved_date = ref_now.date() + timedelta(days=days_ahead)
                    orig_expr = f"next {w_name.capitalize()}"
                    date_basis = f"upcoming {w_name.capitalize()} in next week (+{days_ahead} days)"
                    break
                elif "this " + w_name in clean_text or w_name in clean_text:
                    days_ahead = (w_idx - curr_w) % 7
                    if days_ahead == 0:
                        days_ahead = 7  # Next upcoming occurrence
                    resolved_date = ref_now.date() + timedelta(days=days_ahead)
                    orig_expr = f"this {w_name.capitalize()}"
                    date_basis = f"upcoming {w_name.capitalize()} (+{days_ahead} days)"
                    break

        # "next week" / "this week"
        if not resolved_date:
            if "next week" in clean_text:
                days_until_next_mon = (7 - ref_now.weekday()) % 7 or 7
                resolved_date = ref_now.date() + timedelta(days=days_until_next_mon)
                orig_expr = "next week"
                date_basis = f"Monday of following calendar week (+{days_until_next_mon} days)"
            elif "this week" in clean_text:
                resolved_date = ref_now.date()
                orig_expr = "this week"
                date_basis = "current calendar week"

        # "next month" / "this month"
        if not resolved_date:
            if "next month" in clean_text:
                y = ref_now.year + (1 if ref_now.month == 12 else 0)
                m = 1 if ref_now.month == 12 else ref_now.month + 1
                resolved_date = date(y, m, 1)
                orig_expr = "next month"
                date_basis = f"1st of next month ({y}-{m:02d}-01)"
            elif "this month" in clean_text:
                resolved_date = date(ref_now.year, ref_now.month, 1)
                orig_expr = "this month"
                date_basis = f"current month ({ref_now.year}-{ref_now.month:02d})"

        # "this year" / "next year" / "last year"
        if not resolved_date:
            if "next year" in clean_text:
                resolved_date = date(ref_now.year + 1, 1, 1)
                orig_expr = "next year"
                date_basis = f"calendar year {ref_now.year + 1}"
            elif "last year" in clean_text:
                resolved_date = date(ref_now.year - 1, 1, 1)
                orig_expr = "last year"
                date_basis = f"calendar year {ref_now.year - 1}"
            elif "this year" in clean_text:
                resolved_date = date(ref_now.year, ref_now.month, ref_now.day)
                orig_expr = "this year"
                date_basis = f"calendar year {ref_now.year}"

        # Explicit date by month name (e.g. October 21, 21st October, Oct 10, 2027)
        for m_name, m_val in cls.MONTHS.items():
            # Pattern: October 21 or 21 October or 21st of October
            m_pat = re.search(
                rf"(?:(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{m_name}|{m_name}\s+(\d{{1,2}})(?:st|nd|rd|th)?)(?:,?\s*(\d{{4}}))?",
                clean_text
            )
            if m_pat:
                day_num = int(m_pat.group(1) or m_pat.group(2))
                yr_val = int(m_pat.group(3)) if m_pat.group(3) else ref_now.year
                try:
                    resolved_date = date(yr_val, m_val, day_num)
                    orig_expr = m_pat.group(0).strip()
                    date_basis = f"explicit date: {yr_val}-{m_val:02d}-{day_num:02d}"
                    break
                except ValueError:
                    pass

        if not resolved_date and not resolved_time:
            return None

        # Assemble ISO-8601
        res_date_str = resolved_date.isoformat() if resolved_date else ref_now.date().isoformat()
        res_time_str = resolved_time.strftime("%H:%M") if resolved_time else "09:00"
        
        full_dt = datetime.combine(
            resolved_date or ref_now.date(),
            resolved_time or time(9, 0)
        ).replace(tzinfo=cls.TZ_OFFSET)

        full_basis = f"{date_basis}; {time_basis}".strip("; ")
        if not orig_expr:
            orig_expr = time_match.group(0) if time_match else "unspecified"

        return TemporalAnchor(
            original_expression=orig_expr,
            resolved_date=res_date_str,
            resolved_time=res_time_str,
            resolved_iso=full_dt.isoformat(),
            timezone=user_tz,
            resolution_basis=full_basis or "deterministic temporal compilation",
            is_ambiguous=False
        )
