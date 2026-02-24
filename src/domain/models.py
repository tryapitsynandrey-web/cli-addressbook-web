import re
from datetime import datetime, date
from typing import List, Optional
from src.domain.exceptions import DomainValidationError


# =========================
# VALUE OBJECTS
# =========================

class Phone:
    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, v: str):
        v = v.strip()
        # E.164 light: + followed by 8–15 digits
        if not re.fullmatch(r"\+\d{8,15}", v):
            raise DomainValidationError(
                "Phone must be in international E.164 format (e.g. +123456789)."
            )
        self._value = v

    def __repr__(self):
        return f"Phone('{self.value}')"


class Email:
    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, v: str):
        v = v.strip()
        if not re.fullmatch(
            r"[a-zA-Z0-9_.+-]+@([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,24}", v
        ):
            raise DomainValidationError("Invalid email address format.")
        self._value = v

    def __repr__(self):
        return f"Email('{self.value}')"


class Birthday:
    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        return self._date_obj.strftime("%Y-%m-%d")

    @value.setter
    def value(self, v: str):
        v = v.strip()
        try:
            self._date_obj = datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise DomainValidationError("Birthday must be in YYYY-MM-DD format.")

        if self._date_obj.year < 1900:
            raise DomainValidationError("Birthday year must be >= 1900.")
        if self._date_obj.date() > date.today():
            raise DomainValidationError("Birthday cannot be in the future.")

    def _next_birthday_date(self) -> date:
        today = date.today()
        dob = self._date_obj.date()
        try:
            next_bd = dob.replace(year=today.year)
        except ValueError:  # Feb 29 on non-leap year
            next_bd = dob.replace(year=today.year, day=28)

        if next_bd < today:
            try:
                next_bd = dob.replace(year=today.year + 1)
            except ValueError:
                next_bd = dob.replace(year=today.year + 1, day=28)

        return next_bd

    def days_to_birthday(self) -> int:
        return (self._next_birthday_date() - date.today()).days

    def age_next_birthday(self) -> int:
        return self._next_birthday_date().year - self._date_obj.year

    def __repr__(self):
        return f"Birthday('{self.value}')"


class Tag:
    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, v: str):
        v = v.strip().lower()
        if not v or len(v) > 50:
            raise DomainValidationError("Tag cannot be empty or exceed 50 characters.")
        if not re.fullmatch(r"[a-z0-9\s\-]+", v):
            raise DomainValidationError(
                "Tag must contain Latin letters, numbers, spaces or hyphens only."
            )
        self._value = v

    def __repr__(self):
        return f"Tag('{self.value}')"


class Note:
    MAX_LENGTH = 1000

    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, v: str):
        v = v.strip()
        if len(v) > self.MAX_LENGTH:
            raise DomainValidationError(
                f"Note cannot exceed {self.MAX_LENGTH} characters."
            )
        self._value = v

    def __repr__(self):
        return f"Note('{self.value}')"


# =========================
# RECORD
# =========================

class Record:
    def __init__(self, name: str):
        name = name.strip()
        if not name:
            raise DomainValidationError("Name cannot be empty.")
        if not re.fullmatch(r"[A-Za-z\s\-]+", name):
            raise DomainValidationError("Name must contain Latin characters only.")

        self.name = name
        self.phones: List[Phone] = []
        self.emails: List[Email] = []
        self.birthday: Optional[Birthday] = None
        self.tags: List[Tag] = []
        self.notes: List[Note] = []

    def get_days_to_birthday(self) -> Optional[int]:
        return self.birthday.days_to_birthday() if self.birthday else None

    def get_age_next_birthday(self) -> Optional[int]:
        return self.birthday.age_next_birthday() if self.birthday else None

    def add_phone(self, phone: Phone):
        if phone.value not in {p.value for p in self.phones}:
            self.phones.append(phone)

    def remove_phone(self, phone_str: str):
        self.phones = [p for p in self.phones if p.value != phone_str]

    def add_email(self, email: Email):
        if email.value not in {e.value for e in self.emails}:
            self.emails.append(email)

    def remove_email(self, email_str: str):
        self.emails = [e for e in self.emails if e.value != email_str]

    def set_birthday(self, birthday: Birthday):
        self.birthday = birthday

    def clear_birthday(self):
        self.birthday = None

    def add_tag(self, tag: Tag):
        if tag.value not in {t.value for t in self.tags}:
            self.tags.append(tag)

    def remove_tag(self, tag_str: str):
        self.tags = [t for t in self.tags if t.value != tag_str]

    def add_note(self, note: Note):
        self.notes.append(note)

    def remove_note(self, note_str: str):
        self.notes = [n for n in self.notes if n.value != note_str]

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "phones": [p.value for p in self.phones],
            "emails": [e.value for e in self.emails],
            "birthday": self.birthday.value if self.birthday else None,
            "tags": [t.value for t in self.tags],
            "notes": [n.value for n in self.notes],
            "days_to_birthday": self.get_days_to_birthday(),
            "age_next": self.get_age_next_birthday(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Record":
        record = cls(data["name"])
        for p in data.get("phones", []):
            record.add_phone(Phone(p))
        for e in data.get("emails", []):
            record.add_email(Email(e))
        if data.get("birthday"):
            record.set_birthday(Birthday(data["birthday"]))
        for t in data.get("tags", []):
            record.add_tag(Tag(t))
        for n in data.get("notes", []):
            record.add_note(Note(n))
        return record

    def __repr__(self):
        return (
            f"Record(name='{self.name}', phones={len(self.phones)}, "
            f"emails={len(self.emails)})"
        )


# =========================
# ADDRESS BOOK
# =========================

class AddressBook:
    def __init__(self):
        self._records: List[Record] = []

    def get_all(self) -> List[Record]:
        return list(self._records)

    def add_record(self, record: Record) -> None:
        if self.find(record.name):
            raise DomainValidationError(f"Contact '{record.name}' already exists.")
        self._records.append(record)

    def delete_record(self, name: str) -> None:
        name = name.strip().lower()
        for r in self._records:
            if r.name.lower() == name:
                self._records.remove(r)
                return
        raise DomainValidationError(f"Contact '{name}' not found.")

    def find(self, name: str) -> Optional[Record]:
        name = name.strip().lower()
        return next((r for r in self._records if r.name.lower() == name), None)

    def search(self, query: str) -> List[Record]:
        query = query.strip().lower()
        if not query:
            return self.get_all()

        results = []
        for r in self._records:
            if query in r.name.lower():
                results.append(r)
                continue
            if any(query in p.value for p in r.phones):
                results.append(r)
                continue
            if any(query in e.value.lower() for e in r.emails):
                results.append(r)
                continue
            if any(query in t.value for t in r.tags):
                results.append(r)
                continue
            if any(query in n.value.lower() for n in r.notes):
                results.append(r)
                continue
        return results

    def sort(self, by: str = "name", desc: bool = False) -> List[Record]:
        by = by.strip().lower()

        if by == "name":
            key = lambda r: r.name.lower()
        elif by == "phone":
            def key(r):
                if not r.phones:
                    return 0
                digits = re.sub(r"\D", "", r.phones[0].value)
                return int(digits) if digits else 0
        elif by == "email":
            key = lambda r: r.emails[0].value.lower() if r.emails else ""
        elif by == "birthday":
            key = lambda r: r.get_days_to_birthday() if r.get_days_to_birthday() is not None else 9999
        elif by == "tag":
            key = lambda r: r.tags[0].value if r.tags else ""
        else:
            return self.get_all()

        return sorted(self._records, key=key, reverse=desc)

    def set_records(self, records: List[Record]) -> None:
        if not all(isinstance(r, Record) for r in records):
            raise DomainValidationError("set_records expects a list of Record objects.")
        self._records = list(records)