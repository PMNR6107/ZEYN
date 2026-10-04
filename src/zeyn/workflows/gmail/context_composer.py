"""
ZEYN_AI Gmail Natural-Language Intelligence v1.1 — Context Composer
Bridges Intent Parsing and Email Generation.

Extracts, structures, and preserves all meaningful facts explicitly supplied by the user:
- WHO: Recipient name and identity
- WHY: Purpose of the email (follow-up, project update, meeting coordination, review request, reschedule)
- WHAT: Core accomplishment or statement
- IMPORTANT DETAILS: Relevant technical details, components, completed tests
- DATES/TIMES: Temporal expressions and schedules
- REQUESTS: Explicit requests (review, feedback, meeting availability)
- REASONS: Explicit rationale
- NEXT STEPS: Upcoming milestones (e.g. Calendar integration)
- EXPECTED RESPONSE: Expected feedback or confirmation
- ATTACHMENTS: Resolved attachment files
- TONE: Professional, formal, casual, friendly

Rules:
1. Zero Hallucination: Extract and preserve all meaningful facts explicitly supplied by the user.
2. No Fabrications: Never invent dates, metrics, architecture details, or results.
3. Controlled Elaboration: Context expansion is strictly a natural restatement, organization, or
   elaboration of facts present in user intent and trusted context.
4. Casual Conciseness: For casual emails, remain concise and conversational.
"""

import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from src.zeyn.workflows.gmail.intent_parser import ParsedEmailIntent
from src.zeyn.workflows.gmail.schema import (
    EmailTone,
    ResolvedAttachment,
    ResolvedRecipient,
    TemporalAnchor,
)


class EmailFactContext(BaseModel):
    """
    Structured representation of explicit facts extracted from the user request
    and surrounding trusted execution context.
    """
    who_name: str
    who_display: str
    recipient_email: Optional[str] = None
    sender_name: str = "Manju Papasani"
    project_topic: Optional[str] = None
    why_purpose: str = "general_communication"
    what_core: Optional[str] = None
    completed_work: List[str] = Field(default_factory=list)
    important_details: List[str] = Field(default_factory=list)
    dates_and_times: List[str] = Field(default_factory=list)
    requests: List[str] = Field(default_factory=list)
    reasons: List[str] = Field(default_factory=list)
    next_steps: List[str] = Field(default_factory=list)
    expected_response: Optional[str] = None
    attachments: List[str] = Field(default_factory=list)
    tone: EmailTone = EmailTone.PROFESSIONAL
    raw_goal: str


class ContextComposer:
    """
    Composes structured factual context between Intent Parsing and Email Generation.
    Guarantees zero factual invention while capturing complete semantic richness.
    """

    @classmethod
    def compose(
        cls,
        raw_goal: str,
        intent: ParsedEmailIntent,
        recipient: ResolvedRecipient,
        sender: Optional[ResolvedRecipient] = None,
        temporal_anchor: Optional[TemporalAnchor] = None,
        attachments: Optional[List[ResolvedAttachment]] = None,
    ) -> EmailFactContext:
        lower_goal = raw_goal.strip().lower()
        sender_name = sender.display_name if sender and sender.display_name else "Manju Papasani"

        # 1. WHO
        who_display = recipient.display_name or "there"
        # Extract first name or title
        if any(t in who_display.lower() for t in ["prof", "dr."]):
            who_name = who_display
        else:
            who_name = who_display.split()[0] if who_display else "there"

        # 2. PROJECT / TOPIC
        project_topic: Optional[str] = None
        proj_match = re.search(
            r"\b(?:regarding|about|on|for)\s+(?:the\s+)?([A-Za-z0-9_]+(?:\s+project)?)\b",
            raw_goal,
            re.IGNORECASE,
        )
        if proj_match:
            cand = proj_match.group(1).strip()
            if cand.lower().startswith("a "):
                cand = cand[2:].strip()
            if cand.lower() not in {"an", "a", "the", "tomorrow", "this", "my", "your", "our", "their", "its"}:
                project_topic = cand
        if not project_topic and "zeyn_ai" in lower_goal:
            project_topic = "ZEYN_AI project"
        elif not project_topic and "project" in lower_goal:
            project_topic = "project"

        # 3. WHY (Purpose)
        why_purpose = "general_communication"
        if "follow-up" in lower_goal or "follow up" in lower_goal:
            why_purpose = "project_follow_up"
        elif "progress update" in lower_goal or "project progress" in lower_goal:
            why_purpose = "project_progress_update"
        elif "project update" in lower_goal or "update" in lower_goal:
            why_purpose = "project_progress_update"
        elif "available" in lower_goal or "availability" in lower_goal or "discussion" in lower_goal:
            why_purpose = "meeting_coordination"
        elif "review" in lower_goal and ("feedback" in lower_goal or "implementation" in lower_goal or "request" in lower_goal):
            why_purpose = "review_request"
        elif "moved to" in lower_goal or "reschedul" in lower_goal:
            why_purpose = "meeting_reschedule"
        elif "extension" in lower_goal:
            why_purpose = "extension_request"
        elif "internship" in lower_goal:
            why_purpose = "internship_announcement"
        elif "leave" in lower_goal or "sick" in lower_goal:
            why_purpose = "leave_request"
        elif "thank" in lower_goal or "grateful" in lower_goal or "appreciat" in lower_goal:
            why_purpose = "appreciation"
        elif "just testing" in lower_goal or "testing the new" in lower_goal or "testing zeyn_ai" in lower_goal or "gmail test" in lower_goal:
            why_purpose = "system_test_update"
        elif "successfully tested" in lower_goal or "next step" in lower_goal:
            why_purpose = "integration_progress_update"

        # 4. COMPLETED WORK & IMPORTANT DETAILS
        completed_work: List[str] = []
        important_details: List[str] = []
        directive_pattern = r"(?:\.\s*|\s+)?(?:keep\s+it\s+(?:professional|short|friendly|formal)|use\s+a\s+(?:concise\s+)?professional\s+(?:tone|subject)|use\s+a\s+suitable\s+subject)\.?$"

        # Pattern: "mention that ... [have been completed successfully]"
        mention_match = re.search(
            r"\bmention\s+that\s+(.*?)(?:\s*,?\s*and\s+(?:that\s+)?(?:the\s+)?next\s+step\b|\s*\.?$)",
            raw_goal,
            re.IGNORECASE,
        )
        if mention_match:
            mention_clause = re.sub(directive_pattern, "", mention_match.group(1).strip(), flags=re.IGNORECASE).strip()
            # Split items joined by comma or 'and'
            parts = re.split(r",\s*(?:and\s+)?|\s+and\s+", mention_clause)
            for p in parts:
                clean_p = re.sub(
                    r"\b(?:have\s+been|has\s+been|are|is)\s+(?:completed|tested|verified|working)\s+(?:successfully|properly)?\b",
                    "",
                    p,
                    flags=re.IGNORECASE,
                ).strip()
                clean_p = re.sub(r"^(?:the|that)\s+", "", clean_p, flags=re.IGNORECASE).strip()
                clean_p = re.sub(directive_pattern, "", clean_p, flags=re.IGNORECASE).strip(". ")
                if clean_p and clean_p.lower() not in {"use a professional tone", "keep it professional"}:
                    completed_work.append(clean_p)
            important_details.append(mention_clause)

        # Pattern: "saying that ... [is complete / working successfully]"
        saying_match = re.search(
            r"\bsaying\s+that\s+(.*?)(?:\s*,?\s*and\s+(?:that\s+)?(?:the\s+)?next\s+step\b|\s*\.?$)",
            raw_goal,
            re.IGNORECASE,
        )
        if saying_match and not completed_work:
            saying_clause = re.sub(directive_pattern, "", saying_match.group(1).strip(), flags=re.IGNORECASE).strip()
            # Check for multiple milestones joined by 'and'
            sub_clauses = re.split(r",\s*(?:and\s+)?|\s+and\s+(?:that\s+)?", saying_clause)
            for sc in sub_clauses:
                clean_sc = sc.strip()
                clean_sc = re.sub(r"^(?:the|that)\s+", "", clean_sc, flags=re.IGNORECASE).strip()
                clean_sc = re.sub(directive_pattern, "", clean_sc, flags=re.IGNORECASE).strip(". ")
                if clean_sc:
                    completed_work.append(clean_sc)
            important_details.append(saying_clause)

        # 5. NEXT STEPS
        next_steps: List[str] = []
        next_step_match = re.search(
            r"\bnext\s+(?:step|phase|milestone)\s+is\s+(?:the\s+)?([^.,]+)",
            raw_goal,
            re.IGNORECASE,
        )
        if next_step_match:
            ns = next_step_match.group(1).strip()
            ns = re.sub(r"^(?:the|that)\s+", "", ns, flags=re.IGNORECASE).strip()
            # Strip trailing directives
            ns = re.sub(r"\b(?:use|keep|with)\s+.*$", "", ns, flags=re.IGNORECASE).strip()
            if ns:
                next_steps.append(ns)

        # 6. REQUESTS & EXPECTED RESPONSE
        requests: List[str] = []
        expected_response: Optional[str] = None

        if "review" in lower_goal and "feedback" in lower_goal:
            requests.append("review the latest project implementation")
            expected_response = "share feedback when they have time"
        elif "review" in lower_goal:
            requests.append("review project updates")
        elif "ask whether they are available" in lower_goal or "ask if they are available" in lower_goal:
            requests.append("check availability for a project discussion")
            expected_response = "confirm availability"
        elif why_purpose == "leave_request":
            requests.append("request approval for sick leave")
            expected_response = "grant leave approval"

        # 7. DATES & TIMES
        dates_and_times: List[str] = []
        time_m = re.search(
            r"\b(?:tomorrow(?:\s+afternoon|\s+evening|\s+morning|\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)?|in\s+\d+\s+days?|next\s+week|monday(?:\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)?)\b",
            raw_goal,
            re.IGNORECASE,
        )
        if time_m:
            dates_and_times.append(time_m.group(0).strip())
        elif temporal_anchor and temporal_anchor.original_expression:
            dates_and_times.append(temporal_anchor.original_expression)

        # 8. ATTACHMENTS
        att_filenames: List[str] = []
        if attachments:
            att_filenames = [a.filename for a in attachments if a.filename]

        # 9. REASONS
        reasons: List[str] = []
        reason_m = re.search(r"\b(?:because|due to|since|for)\s+([A-Za-z\s]+)", raw_goal, re.IGNORECASE)
        if "sick" in lower_goal or "fever" in lower_goal or "unwell" in lower_goal:
            reasons.append("feeling unwell")
        elif reason_m:
            cand_r = reason_m.group(1).strip()
            cand_r = re.sub(r"\b(?:tomorrow|today|manju|2024|hr|the|a|an)\b.*$", "", cand_r, flags=re.IGNORECASE).strip()
            if cand_r:
                reasons.append(cand_r)

        # 10. WHAT CORE (Fallback or Summary)
        what_core = intent.body_core or raw_goal

        return EmailFactContext(
            who_name=who_name,
            who_display=who_display,
            recipient_email=recipient.email,
            sender_name=sender_name,
            project_topic=project_topic,
            why_purpose=why_purpose,
            what_core=what_core,
            completed_work=completed_work,
            important_details=important_details,
            dates_and_times=dates_and_times,
            requests=requests,
            reasons=reasons,
            next_steps=next_steps,
            expected_response=expected_response,
            attachments=att_filenames,
            tone=intent.tone,
            raw_goal=raw_goal,
        )
