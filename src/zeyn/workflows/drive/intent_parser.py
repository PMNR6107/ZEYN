"""
ZEYN_AI — Google Drive Intent Parser (Priority #6.1)
Translates informal natural-language user requests into canonical DriveIntent structures.

Supported intent classes:
  - UPLOAD_FILE        : "upload report.pdf to Drive", "put the file in my Drive"
  - CREATE_FOLDER      : "create a folder called Q4 Reports"
  - LIST_FILES         : "list files in /reports", "show what's in my Drive"
  - DOWNLOAD_FILE      : "download the budget file from Drive"
  - MOVE_FILE          : "move report.pdf to /archive"
  - RENAME_FILE        : "rename budget.xlsx to budget_final.xlsx"
  - SHARE_FILE         : "share report.pdf with alice@corp.com as viewer"
  - DELETE_FILE        : "delete the old draft from Drive"
  - SEARCH_FILES       : "find all PDF files about Q3 in my Drive"
  - GET_FILE_METADATA  : "get info about report.pdf"

All inputs are first passed through TextNormalizer to handle typos, slang,
and informal phrasing before intent extraction.
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from src.zeyn.intelligence.text_normalizer import TextNormalizer


class DriveIntentType(str, Enum):
    UPLOAD_FILE = "UPLOAD_FILE"
    CREATE_FOLDER = "CREATE_FOLDER"
    LIST_FILES = "LIST_FILES"
    DOWNLOAD_FILE = "DOWNLOAD_FILE"
    MOVE_FILE = "MOVE_FILE"
    RENAME_FILE = "RENAME_FILE"
    SHARE_FILE = "SHARE_FILE"
    DELETE_FILE = "DELETE_FILE"
    SEARCH_FILES = "SEARCH_FILES"
    GET_FILE_METADATA = "GET_FILE_METADATA"
    UNKNOWN = "UNKNOWN"


class DriveSharePermission(str, Enum):
    VIEWER = "reader"
    COMMENTER = "commenter"
    EDITOR = "writer"


@dataclass
class DriveIntent:
    """Canonical representation of a parsed Drive operation intent."""
    intent_type: DriveIntentType = DriveIntentType.UNKNOWN
    file_name: Optional[str] = None
    file_path: Optional[str] = None           # local path to upload
    target_folder: Optional[str] = None       # Drive folder name / path
    file_id: Optional[str] = None             # Drive file / folder ID
    new_name: Optional[str] = None            # rename target
    destination_folder: Optional[str] = None  # move destination
    share_email: Optional[str] = None
    share_permission: DriveSharePermission = DriveSharePermission.VIEWER
    search_query: Optional[str] = None
    mime_type_filter: Optional[str] = None
    raw_utterance: str = ""
    normalized_utterance: str = ""
    confidence: float = 0.0
    ambiguous: bool = False
    notes: List[str] = field(default_factory=list)


class DriveIntentParser:
    """
    Parses natural-language user requests into DriveIntent structures.
    Employs regex heuristics after TextNormalizer pre-processing.
    Handles typos, shorthand, and conversational phrasing transparently.
    """

    # ------------------------------------------------------------------ helpers
    _EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
    _DRIVE_ID_RE = re.compile(r"\b([A-Za-z0-9_\-]{25,})\b")

    # -- intent trigger keywords --
    _UPLOAD_WORDS = re.compile(
        r"\b(upload|attach|send|put|push|save|store|add)\b.*\b(drive|cloud|folder)\b"
        r"|\b(drive|cloud|folder)\b.*\b(upload|save|store)\b",
        re.IGNORECASE,
    )
    _CREATE_FOLDER_WORDS = re.compile(
        r"\b(create|make|new|add)\b.*\b(folder|directory|dir)\b",
        re.IGNORECASE,
    )
    _LIST_WORDS = re.compile(
        r"\b(list|show|display|view|get|fetch|what.{0,10}in|files?\s+in|ls)\b.*\b(drive|folder|files?|documents?)\b"
        r"|\b(drive|folder|files?|documents?)\b.*\b(list|show|view)\b",
        re.IGNORECASE,
    )
    _DOWNLOAD_WORDS = re.compile(
        r"\b(download|fetch|pull|get|export|retrieve)\b.*\b(file|document|report|from drive|from cloud)\b"
        r"|\bdownload\b",
        re.IGNORECASE,
    )
    _MOVE_WORDS = re.compile(
        r"\b(move|relocate|transfer|put)\b.+\bto\b",
        re.IGNORECASE,
    )
    _RENAME_WORDS = re.compile(
        r"\b(rename|call it|change name|re-name)\b",
        re.IGNORECASE,
    )
    _SHARE_WORDS = re.compile(
        r"\b(share|give access|grant|allow|permit)\b",
        re.IGNORECASE,
    )
    _DELETE_WORDS = re.compile(
        r"\b(delete|remove|trash|destroy|erase|eliminate)\b.*\b(file|document|folder|from drive|from cloud)\b"
        r"|\bdelete\b",
        re.IGNORECASE,
    )
    _SEARCH_WORDS = re.compile(
        r"\b(search|find|look for|locate|query|where is)\b",
        re.IGNORECASE,
    )
    _META_WORDS = re.compile(
        r"\b(info|metadata|details|properties|about|inspect|stat)\b",
        re.IGNORECASE,
    )

    # -- file name extraction (quoted or bare)
    _FILENAME_QUOTED = re.compile(r'["\']([^"\']+\.[A-Za-z0-9]{1,10})["\']')
    _FILENAME_BARE = re.compile(r'\b([A-Za-z0-9_\-]+\.[A-Za-z0-9]{1,10})\b')

    # -- folder name extraction
    _FOLDER_NAMED = re.compile(
        r'(?:folder|directory|dir)\s+(?:called|named|as)?\s*["\']?([A-Za-z0-9 _\-/]+)["\']?',
        re.IGNORECASE,
    )
    _IN_FOLDER = re.compile(
        r'(?:in|to|into|from|under)\s+(?:folder\s+)?["\']?(/[A-Za-z0-9 _\-/]+|[A-Za-z0-9 _\-]+(?:/[A-Za-z0-9 _\-]+)+)["\']?',
        re.IGNORECASE,
    )

    # -- rename: "rename X to Y" or "rename X as Y"
    _RENAME_PATTERN = re.compile(
        r'rename\s+["\']?([A-Za-z0-9_\-. ]+?)["\']?\s+(?:to|as)\s+["\']?([A-Za-z0-9_\-. ]+)["\']?',
        re.IGNORECASE,
    )

    # -- move: "move X to Y"
    _MOVE_PATTERN = re.compile(
        r'move\s+["\']?([A-Za-z0-9_\-. ]+?)["\']?\s+to\s+["\']?([A-Za-z0-9_\-/. ]+)["\']?',
        re.IGNORECASE,
    )

    # -- share permissions
    _PERM_MAP = {
        "view": DriveSharePermission.VIEWER,
        "viewer": DriveSharePermission.VIEWER,
        "read": DriveSharePermission.VIEWER,
        "read only": DriveSharePermission.VIEWER,
        "comment": DriveSharePermission.COMMENTER,
        "commenter": DriveSharePermission.COMMENTER,
        "edit": DriveSharePermission.EDITOR,
        "editor": DriveSharePermission.EDITOR,
        "write": DriveSharePermission.EDITOR,
        "writer": DriveSharePermission.EDITOR,
        "full": DriveSharePermission.EDITOR,
    }

    @classmethod
    def parse(cls, raw_utterance: str) -> DriveIntent:
        """
        Entry point: normalize → classify intent → extract parameters.
        Returns a DriveIntent with confidence score.
        """
        normalized = TextNormalizer.normalize(raw_utterance)

        intent = DriveIntent(
            raw_utterance=raw_utterance,
            normalized_utterance=normalized,
        )

        # ---- intent classification (ordered by specificity) ----
        if cls._RENAME_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.RENAME_FILE
            cls._extract_rename(normalized, intent)

        elif cls._CREATE_FOLDER_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.CREATE_FOLDER
            cls._extract_folder_name(normalized, intent)

        elif cls._SHARE_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.SHARE_FILE
            cls._extract_share(normalized, intent)

        elif cls._DELETE_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.DELETE_FILE
            cls._extract_file_name(normalized, intent)

        elif cls._MOVE_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.MOVE_FILE
            cls._extract_move(normalized, intent)

        elif cls._UPLOAD_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.UPLOAD_FILE
            cls._extract_file_name(normalized, intent)
            cls._extract_target_folder(normalized, intent)

        elif cls._DOWNLOAD_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.DOWNLOAD_FILE
            cls._extract_file_name(normalized, intent)

        elif cls._META_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.GET_FILE_METADATA
            cls._extract_file_name(normalized, intent)

        elif cls._LIST_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.LIST_FILES
            cls._extract_target_folder(normalized, intent)

        elif cls._SEARCH_WORDS.search(normalized):
            intent.intent_type = DriveIntentType.SEARCH_FILES
            cls._extract_search_query(normalized, intent)

        else:
            intent.intent_type = DriveIntentType.UNKNOWN
            intent.ambiguous = True
            intent.confidence = 0.0
            return intent

        # ---- score confidence ----
        intent.confidence = cls._score_confidence(intent)
        return intent

    # ---------------------------------------------------------------- extractors

    @classmethod
    def _extract_file_name(cls, text: str, intent: DriveIntent) -> None:
        m = cls._FILENAME_QUOTED.search(text)
        if m:
            intent.file_name = m.group(1)
            return
        m = cls._FILENAME_BARE.search(text)
        if m:
            intent.file_name = m.group(1)

    @classmethod
    def _extract_target_folder(cls, text: str, intent: DriveIntent) -> None:
        m = cls._IN_FOLDER.search(text)
        if m:
            intent.target_folder = m.group(1).strip().rstrip("/")
            return
        m = cls._FOLDER_NAMED.search(text)
        if m:
            intent.target_folder = m.group(1).strip()

    @classmethod
    def _extract_folder_name(cls, text: str, intent: DriveIntent) -> None:
        # "create a folder called Q4 Reports"
        m = re.search(r'(?:called|named|as)\s+["\']?([A-Za-z0-9 _\-]+)["\']?', text, re.IGNORECASE)
        if m:
            intent.target_folder = m.group(1).strip()
            return
        # fallback: everything after "folder"
        m = re.search(r'folder\s+["\']?([A-Za-z0-9 _\-]+)["\']?', text, re.IGNORECASE)
        if m:
            intent.target_folder = m.group(1).strip()

    @classmethod
    def _extract_rename(cls, text: str, intent: DriveIntent) -> None:
        m = cls._RENAME_PATTERN.search(text)
        if m:
            intent.file_name = m.group(1).strip()
            intent.new_name = m.group(2).strip()
        else:
            cls._extract_file_name(text, intent)

    @classmethod
    def _extract_move(cls, text: str, intent: DriveIntent) -> None:
        m = cls._MOVE_PATTERN.search(text)
        if m:
            intent.file_name = m.group(1).strip()
            intent.destination_folder = m.group(2).strip()
        else:
            cls._extract_file_name(text, intent)
            cls._extract_target_folder(text, intent)
            intent.destination_folder = intent.target_folder

    @classmethod
    def _extract_share(cls, text: str, intent: DriveIntent) -> None:
        cls._extract_file_name(text, intent)
        em = cls._EMAIL_RE.search(text)
        if em:
            intent.share_email = em.group(0)
        # detect permission level
        for kw, perm in cls._PERM_MAP.items():
            if re.search(r'\b' + re.escape(kw) + r'\b', text, re.IGNORECASE):
                intent.share_permission = perm
                break

    @classmethod
    def _extract_search_query(cls, text: str, intent: DriveIntent) -> None:
        m = re.search(
            r'(?:search|find|look for|locate|query|where is)\s+(.+?)(?:\s+in\s+drive|\s*$)',
            text, re.IGNORECASE
        )
        if m:
            intent.search_query = m.group(1).strip()
        # detect mime type filter
        if re.search(r'\bpdf\b', text, re.IGNORECASE):
            intent.mime_type_filter = "application/pdf"
        elif re.search(r'\bspreadsheet|xlsx|excel\b', text, re.IGNORECASE):
            intent.mime_type_filter = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        elif re.search(r'\bdoc[x]?\b|word\b', text, re.IGNORECASE):
            intent.mime_type_filter = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    @classmethod
    def _score_confidence(cls, intent: DriveIntent) -> float:
        score = 0.5
        if intent.file_name:
            score += 0.2
        if intent.target_folder or intent.destination_folder or intent.search_query:
            score += 0.1
        if intent.share_email:
            score += 0.15
        if intent.new_name:
            score += 0.1
        return min(score, 1.0)
