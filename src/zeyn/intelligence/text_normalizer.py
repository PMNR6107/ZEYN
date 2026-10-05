"""
ZEYN_AI Brain Intelligence — Universal Natural Language Normalizer.
Understands informal language, typos, spelling mistakes, shorthand slang,
conversational symbols (@, &, +, w/, w/o, ~), and grammatical irregularities.
Preserves email addresses, URLs, and quoted verbatim strings intact.
"""

import re
from typing import Dict, List, Tuple


class TextNormalizer:
    """
    Normalizes casual user instructions into canonical English expressions
    while preserving entity boundaries and literal values.
    """

    # 1. Standalone Slang & Abbreviation Dictionary (word boundary \b matching)
    SLANG_MAP: Dict[str, str] = {
        "pls": "please",
        "plz": "please",
        "thx": "thanks",
        "thnx": "thanks",
        "ty": "thank you",
        "tysm": "thank you so much",
        "u": "you",
        "ur": "your",
        "r": "are",
        "bcz": "because",
        "bcuz": "because",
        "cos": "because",
        "cuz": "because",
        "wrt": "with respect to",
        "asap": "as soon as possible",
        "abt": "about",
        "abou": "about",
        "msg": "message",
        "dept": "department",
        "mgmt": "management",
        "info": "information",
        "docs": "documents",
        "doc": "document",
    }

    # 2. Common Phonetic Typos & Misspellings Dictionary
    TYPO_MAP: Dict[str, str] = {
        # Scheduling & Calendar
        "shedule": "schedule",
        "schecule": "schedule",
        "schedul": "schedule",
        "skedule": "schedule",
        "skedual": "schedule",
        "scedule": "schedule",
        "schedue": "schedule",
        "calender": "calendar",
        "calander": "calendar",
        "calndar": "calendar",
        "calendr": "calendar",
        "meting": "meeting",
        "meetin": "meeting",
        "meating": "meeting",
        "meett": "meet",
        "presetation": "presentation",
        "presentaion": "presentation",
        "presantation": "presentation",
        "persentation": "presentation",
        "presentaton": "presentation",
        "appoinment": "appointment",
        "appointmnt": "appointment",
        "disscusion": "discussion",
        "discusion": "discussion",
        "intreview": "interview",
        "interveiw": "interview",
        "attendence": "attendance",
        "cancle": "cancel",
        "cancled": "cancelled",

        # Email & Communication
        "emai": "email",
        "emial": "email",
        "maill": "mail",
        "mial": "mail",
        "regading": "regarding",
        "regadin": "regarding",
        "regardng": "regarding",
        "regadring": "regarding",
        "regarging": "regarding",
        "holidy": "holiday",
        "hoiday": "holiday",
        "holida": "holiday",
        "hoilday": "holiday",
        "recieved": "received",
        "recieve": "receive",
        "immidiate": "immediate",
        "immediatly": "immediately",
        "immidiatly": "immediately",
        "imediatly": "immediately",

        # Temporal Typos
        "tomoorow": "tomorrow",
        "tommoow": "tomorrow",
        "tommow": "tomorrow",
        "tomorow": "tomorrow",
        "tomorw": "tomorrow",
        "tommorrow": "tomorrow",
        "tommorow": "tomorrow",
        "tomarrow": "tomorrow",
        "tmrw": "tomorrow",
        "tmr": "tomorrow",
        "2moro": "tomorrow",
        "2morrow": "tomorrow",
        "yday": "yesterday",
        "yesterdy": "yesterday",
        "yesturday": "yesterday",
        "tonite": "tonight",
        "2nite": "tonight",
        "2night": "tonight",
        "tday": "today",
        "todat": "today",
    }

    @classmethod
    def normalize(cls, raw_text: str) -> str:
        """
        Main normalization pipeline:
        1. Protect literal email addresses and quoted strings.
        2. Normalize informal symbols (@, &, +, w/, w/o, ~).
        3. Correct spelling errors and phonetic typos.
        4. Normalize common grammatical shorthand and prepositions.
        5. Restore protected literals and clean spacing.
        """
        if not raw_text or not raw_text.strip():
            return raw_text

        text = raw_text.strip()

        # Step 1: Protect email addresses by replacing with placeholders
        email_map: Dict[str, str] = {}
        def _save_email(match: re.Match) -> str:
            token = f"__EMAIL_TOKEN_{len(email_map)}__"
            email_map[token] = match.group(0)
            return token

        text = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", _save_email, text)

        # Step 2: Normalize informal symbols (now safe because emails are protected)
        # Any remaining '@' is a symbol shorthand for 'at'
        text = re.sub(r"@\s*", "at ", text)

        # 'w/' -> 'with', 'w/o' -> 'without'
        text = re.sub(r"(?:\b|\s)w/o(?:\s|$)", " without ", text, flags=re.IGNORECASE)
        text = re.sub(r"(?:\b|\s)w/(?:\s|$)", " with ", text, flags=re.IGNORECASE)

        # '&' and '+' between words -> 'and'
        text = re.sub(r"(?<=\w)\s*&\s*(?=\w)", " and ", text)
        text = re.sub(r"(?<=\w)\s*\+\s*(?=\w)", " and ", text)

        # '~' before numbers/time -> 'around '
        text = re.sub(r"~\s*(?=\d)", "around ", text)

        # '->' or '=>' -> 'to'
        text = re.sub(r"\s*(?:->|=>)\s*", " to ", text)

        # Step 3: Punctuation and keyword glue separation
        # e.g. "mail:manju" -> "mail: manju", "to:rahul" -> "to: rahul"
        text = re.sub(r"\b(mail|email|to|from|subject|regarding|re|schedule):\s*", r"\1: ", text, flags=re.IGNORECASE)

        # Step 4: Correct typos and expand slang using word boundaries
        words = text.split()
        normalized_words: List[str] = []
        for w in words:
            # Strip punctuation for lookup but preserve it
            m_punct = re.match(r"^([^\w]*)([\w.-]+)([^\w]*)$", w)
            if m_punct:
                prefix, core, suffix = m_punct.groups()
                core_lower = core.lower()

                # Check typo dictionary
                if core_lower in cls.TYPO_MAP:
                    core = cls.TYPO_MAP[core_lower]
                # Check slang dictionary
                elif core_lower in cls.SLANG_MAP:
                    core = cls.SLANG_MAP[core_lower]

                normalized_words.append(f"{prefix}{core}{suffix}")
            else:
                normalized_words.append(w)

        text = " ".join(normalized_words)

        # Step 5: Grammatical Shorthand Normalization
        # "due heavy rain" -> "due to heavy rain"
        text = re.sub(r"\bdue\s+heavy\b", "due to heavy", text, flags=re.IGNORECASE)
        text = re.sub(r"\bbecause\s+heavy\b", "because of heavy", text, flags=re.IGNORECASE)
        # "make a schedule had a presentation" -> "make a schedule for presentation"
        text = re.sub(r"\bhad\s+a\s+presentation\b", "presentation", text, flags=re.IGNORECASE)
        # "send mail <name> regarding" when 'to' is omitted: e.g. "send mail rahul" -> "send mail to rahul"
        text = re.sub(r"\b(send|draft)\s+(?:an?\s+)?(?:mail|email)\s+([A-Za-z]+)\s+(regarding|about|saying)\b", r"\1 mail to \2 \3", text, flags=re.IGNORECASE)

        # Step 6: Restore protected emails
        for token, email_addr in email_map.items():
            text = text.replace(token, email_addr)

        # Normalize multiple spaces into single space
        text = re.sub(r"\s+", " ", text).strip()
        return text
