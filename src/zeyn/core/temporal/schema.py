"""
ZEYN_AI Core Temporal Engine — Schema
Deterministic data models for temporal anchors and expressions.
"""

from typing import Optional
from pydantic import BaseModel


class TemporalAnchor(BaseModel):
    """
    Preserves original temporal expression alongside absolute resolution for auditing.
    Never lets model invent dates.
    """
    original_expression: str
    resolved_date: Optional[str] = None          # YYYY-MM-DD
    resolved_time: Optional[str] = None          # HH:MM or HH:MM:SS
    resolved_iso: Optional[str] = None           # Full ISO timestamp with offset (e.g. 2026-10-05T10:00:00+05:30)
    resolved_datetime: Optional[str] = None      # Canonical resolved datetime or date (e.g. 2026-10-05T10:00:00+05:30 or 2026-10-05)
    timezone: str = "Asia/Kolkata"
    resolution_basis: str                        # Explanation of mathematical basis
    formatted_explicit: Optional[str] = None     # Natural explicit date (e.g. "October 5, 2026")
    formatted_natural_explicit: Optional[str] = None  # Natural + explicit (e.g. "tomorrow, October 5, 2026")
    is_ambiguous: bool = False
    ambiguity_reason: Optional[str] = None
