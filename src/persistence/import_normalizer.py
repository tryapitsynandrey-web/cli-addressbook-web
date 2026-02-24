from __future__ import annotations
import re
import logging
from datetime import datetime, date
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Date normalization
# ---------------------------------------------------------------------------
_DATE_INPUT_FORMATS = [
    "%d-%m-%Y",   # 19-11-1952
    "%Y-%m-%d",   # 1952-11-19
    "%d.%m.%Y",   # 19.11.1952
    "%d/%m/%Y",   # 19/11/1952
    "%m/%d/%Y",   # 11/19/1952 (last resort)
]
_DATE_OUTPUT_FORMAT = "%Y-%m-%d"


def normalize_date(value: Any) -> Optional[str]:
    """Return YYYY-MM-DD or None if unparseable/invalid for Birthday."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None

    current_year = date.today().year

    for fmt in _DATE_INPUT_FORMATS:
        try:
            dt = datetime.strptime(value, fmt)
            if dt.year < 1900 or dt.year > current_year:
                return None
            return dt.strftime(_DATE_OUTPUT_FORMAT)
        except ValueError:
            continue

    logger.warning("normalize_date: unrecognised date value '%s', skipping.", value)
    return None


# ---------------------------------------------------------------------------
# Phone normalization
# ---------------------------------------------------------------------------
# Keep in sync with domain Phone validator (recommended: E.164 light)
_VALID_PHONE_RE = re.compile(r"^\+\d{8,15}$")


def normalize_phones(raw: Any) -> List[str]:
    """
    Accept str, list, or None. Returns deduplicated list of valid E.164 phones.
    """
    if not raw:
        return []

    if isinstance(raw, str):
        # Accept comma/semicolon separated variants
        parts = re.split(r"[;,]", raw)
        raw_list = [p.strip() for p in parts if p.strip()]
    elif isinstance(raw, list):
        raw_list = raw
    else:
        return []

    seen: set[str] = set()
    result: List[str] = []

    for phone in raw_list:
        phone = str(phone).strip()
        if not phone:
            continue
        if _VALID_PHONE_RE.fullmatch(phone):
            if phone not in seen:
                seen.add(phone)
                result.append(phone)
        else:
            logger.warning("normalize_phones: invalid phone '%s' skipped.", phone)

    return result


# ---------------------------------------------------------------------------
# Email normalization
# ---------------------------------------------------------------------------
# Keep in sync with domain Email validator (supports subdomains)
_VALID_EMAIL_RE = re.compile(
    r"^[a-zA-Z0-9_.+\-]+@([a-zA-Z0-9\-]+\.)+[a-zA-Z]{2,24}$"
)


def normalize_emails(raw: Any) -> List[str]:
    """Accept str, list, or None. Returns deduplicated list of valid emails."""
    if not raw:
        return []

    if isinstance(raw, str):
        parts = re.split(r"[;,]", raw)
        raw_list = [e.strip() for e in parts if e.strip()]
    elif isinstance(raw, list):
        raw_list = raw
    else:
        return []

    seen: set[str] = set()
    result: List[str] = []

    for email in raw_list:
        email = str(email).strip().lower()
        if not email:
            continue
        if _VALID_EMAIL_RE.fullmatch(email):
            if email not in seen:
                seen.add(email)
                result.append(email)
        else:
            logger.warning("normalize_emails: invalid email '%s' skipped.", email)

    return result


# ---------------------------------------------------------------------------
# List field normalization (notes, tags)
# ---------------------------------------------------------------------------

def normalize_list_field(raw: Any) -> List[str]:
    """Coerce str / list / None into a clean list of non-empty strings."""
    if not raw:
        return []

    if isinstance(raw, str):
        parts = re.split(r"[;,]", raw)
        return [s.strip() for s in parts if s.strip()]

    if isinstance(raw, list):
        return [str(s).strip() for s in raw if str(s).strip()]

    return []


# ---------------------------------------------------------------------------
# JSON root-level normalizer
# ---------------------------------------------------------------------------

def normalize_json_contacts(raw: Any) -> List[Dict[str, Any]]:
    """
    Accept either:
      - list[dict] (internal save format)
      - dict[name -> dict] (CLI export format)
    Return list of normalized dicts for Record.from_dict().
    """
    if isinstance(raw, list):
        return _normalize_contact_list(raw)
    if isinstance(raw, dict):
        return _normalize_contact_dict(raw)
    raise ValueError(f"JSON root must be a list or dict, got {type(raw).__name__}")


def _normalize_contact_list(raw: List[Any]) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            logger.warning("normalize_json_contacts: list item is not a dict, skipping.")
            continue
        result.append(_normalize_single_contact(item))
    return result


def _normalize_contact_dict(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    for name, data in raw.items():
        if not isinstance(data, dict):
            logger.warning("normalize_json_contacts: value for '%s' is not a dict, skipping.", name)
            continue
        contact = dict(data)
        contact["name"] = name
        result.append(_normalize_single_contact(contact))
    return result


def _normalize_single_contact(data: Dict[str, Any]) -> Dict[str, Any]:
    email_raw = data.get("emails") or data.get("email")

    name = str(data.get("name", "")).strip()
    if not name:
        logger.warning("normalize_contact: empty name encountered; downstream may reject this record.")

    return {
        "name": name,
        "phones": normalize_phones(data.get("phones")),
        "emails": normalize_emails(email_raw),
        "birthday": normalize_date(data.get("birthday")),
        "tags": normalize_list_field(data.get("tags")),
        "notes": normalize_list_field(data.get("notes")),
    }