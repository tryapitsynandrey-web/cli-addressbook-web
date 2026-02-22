"""
import_normalizer.py

Pre-processing helpers that transform raw imported data (from any external
source format) into clean, validated dicts that Record.from_dict() can safely
consume.

This module does NOT modify the domain models or persistence layer.
All normalization happens at the boundary: raw file bytes → structured dict.
"""
from __future__ import annotations

import re
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Date normalization
# ---------------------------------------------------------------------------
_DATE_INPUT_FORMATS = [
    "%d-%m-%Y",   # 19-11-1952  (the exported CLI bot format)
    "%Y-%m-%d",   # 1952-11-19  (ISO / our internal Birthday model format)
    "%d.%m.%Y",   # 19.11.1952  (European dot notation)
    "%d/%m/%Y",   # 19/11/1952  (slash variant)
    "%m/%d/%Y",   # 11/19/1952  (US format, last resort)
]

# The Birthday domain model stores and validates dates in YYYY-MM-DD format
_DATE_OUTPUT_FORMAT = "%Y-%m-%d"


def normalize_date(value: Any) -> Optional[str]:
    """
    Accept any common date string and return YYYY-MM-DD (what Birthday expects).
    Returns None if the value cannot be parsed.
    """
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None

    for fmt in _DATE_INPUT_FORMATS:
        try:
            dt = datetime.strptime(value, fmt)
            # Sanity guard: refuse obviously wrong years
            if dt.year < 1900 or dt.year > datetime.now().year:
                return None
            return dt.strftime(_DATE_OUTPUT_FORMAT)
        except ValueError:
            continue

    logger.warning(f"normalize_date: unrecognised date value '{value}', skipping.")
    return None


# ---------------------------------------------------------------------------
# Phone normalization
# ---------------------------------------------------------------------------
# Supported international prefixes as per the domain Phone validator
_VALID_PHONE_RE = re.compile(
    r"^\+(380\d{9}|1\d{10}|44\d{10}|[34]\d{8,14})$"
)


def normalize_phones(raw: Any) -> List[str]:
    """
    Accept str, list[str], or None. Returns a deduplicated list of valid
    phone strings (stripped, validated against the domain regex).
    """
    if not raw:
        return []

    if isinstance(raw, str):
        # Could be comma-separated
        raw = [p.strip() for p in raw.split(",") if p.strip()]
    elif not isinstance(raw, list):
        return []

    seen: set = set()
    result: List[str] = []
    for phone in raw:
        phone = str(phone).strip()
        if not phone:
            continue
        if _VALID_PHONE_RE.match(phone):
            if phone not in seen:
                seen.add(phone)
                result.append(phone)
        else:
            logger.warning(f"normalize_phones: invalid phone '{phone}' skipped.")
    return result


# ---------------------------------------------------------------------------
# Email normalization
# ---------------------------------------------------------------------------
_VALID_EMAIL_RE = re.compile(
    r"^[a-zA-Z0-9_.+\-]+@[a-zA-Z0-9\-]+\.[a-zA-Z0-9\-]{2,24}$"
)


def normalize_emails(raw: Any) -> List[str]:
    """
    Accept str, list[str], or None. Returns a deduplicated list of valid
    lowercase email strings.
    """
    if not raw:
        return []

    if isinstance(raw, str):
        raw = [e.strip() for e in raw.split(",") if e.strip()]
    elif not isinstance(raw, list):
        return []

    seen: set = set()
    result: List[str] = []
    for email in raw:
        email = str(email).strip().lower()
        if not email:
            continue
        if _VALID_EMAIL_RE.match(email):
            if email not in seen:
                seen.add(email)
                result.append(email)
        else:
            logger.warning(f"normalize_emails: invalid email '{email}' skipped.")
    return result


# ---------------------------------------------------------------------------
# List field normalization (notes, tags)
# ---------------------------------------------------------------------------

def normalize_list_field(raw: Any) -> List[str]:
    """Coerce str / list[str] / None into a clean list of non-empty strings."""
    if not raw:
        return []
    if isinstance(raw, str):
        return [s.strip() for s in raw.split(",") if s.strip()]
    if isinstance(raw, list):
        return [str(s).strip() for s in raw if str(s).strip()]
    return []


# ---------------------------------------------------------------------------
# JSON root-level normalizer  (the critical fix)
# ---------------------------------------------------------------------------

def normalize_json_contacts(raw: Any) -> List[Dict[str, Any]]:
    """
    Accept either:
      - A list of contact dicts  (our internal save format)
      - A dict of  {name: contact_data}  (CLI bot export format)

    Returns a list of normalized dicts ready for Record.from_dict().
    Raises ValueError if root type is neither list nor dict.
    """
    if isinstance(raw, list):
        return _normalize_contact_list(raw)

    if isinstance(raw, dict):
        return _normalize_contact_dict(raw)

    raise ValueError(
        f"JSON root must be a list or dict, got {type(raw).__name__}"
    )


def _normalize_contact_list(raw: List[Any]) -> List[Dict[str, Any]]:
    result = []
    for item in raw:
        if not isinstance(item, dict):
            logger.warning("normalize_json_contacts: list item is not a dict, skipping.")
            continue
        result.append(_normalize_single_contact(item))
    return result


def _normalize_contact_dict(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Convert  { "Victor Hill": { "phones": [...], "email": "...", ... } }
    into a normalized list.
    """
    result = []
    for name, data in raw.items():
        if not isinstance(data, dict):
            logger.warning(f"normalize_json_contacts: value for '{name}' is not a dict, skipping.")
            continue
        # Inject the name key so _normalize_single_contact can find it
        contact = dict(data)
        contact["name"] = name
        result.append(_normalize_single_contact(contact))
    return result


def _normalize_single_contact(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Produce a clean dict with all expected keys, validated and type-safe.
    Compatible with Record.from_dict().
    """
    # Handle both 'email' (str/list) and 'emails' field names
    email_raw = data.get("emails") or data.get("email")

    return {
        "name":    str(data.get("name", "")).strip(),
        "phones":  normalize_phones(data.get("phones")),
        "emails":  normalize_emails(email_raw),
        "birthday": normalize_date(data.get("birthday")),
        "tags":    normalize_list_field(data.get("tags")),
        "notes":   normalize_list_field(data.get("notes")),
    }
