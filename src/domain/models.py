import re
from datetime import datetime
from typing import List, Optional
from src.domain.exceptions import DomainValidationError


class Phone:
    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, v: str):
        v = v.strip()
        if not re.match(r"^\+(380\d{9}|1\d{10}|44\d{10}|[34]\d{8,14})$", v):
            raise DomainValidationError("Phone must be in a supported international format: +380, +1, +44, or European +3x/+4x.")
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
        if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-]{2,24}$", v):
            raise DomainValidationError("Invalid email address format.")
        self._value = v

    def __repr__(self):
        return f"Email('{self.value}')"


class Birthday:
    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        # Returning string format for simplicity in JSON serialization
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
        if self._date_obj.date() > datetime.now().date():
            raise DomainValidationError("Birthday cannot be in the future.")

    def days_to_birthday(self) -> Optional[int]:
        today = datetime.now().date()
        date_obj = self._date_obj.date()
        next_birthday = date_obj.replace(year=today.year)
        if next_birthday < today:
            next_birthday = next_birthday.replace(year=today.year + 1)
        return (next_birthday - today).days

    def age_next_birthday(self) -> int:
        """Return the age the contact will turn on their NEXT birthday."""
        today = datetime.now().date()
        date_obj = self._date_obj.date()
        next_birthday = date_obj.replace(year=today.year)
        if next_birthday < today:
            next_birthday = next_birthday.replace(year=today.year + 1)
        return next_birthday.year - date_obj.year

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
        if not re.match(r"^[a-z0-9\s\-]+$", v):
            raise DomainValidationError("Tag must contain Latin characters and numbers only.")
        self._value = v

    def __repr__(self):
        return f"Tag('{self.value}')"


class Note:
    def __init__(self, value: str):
        self.value = value

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, v: str):
        self._value = v.strip()

    def __repr__(self):
        return f"Note('{self.value}')"


class Record:
    def __init__(self, name: str):
        name = name.strip()
        if not name:
            raise DomainValidationError("Name cannot be empty.")
        if not re.match(r"^[A-Za-z\s\-]+$", name):
            raise DomainValidationError("Name must contain Latin characters only.")
        self.name = name
        self.phones: List[Phone] = []
        self.emails: List[Email] = []
        self.birthday: Optional[Birthday] = None
        self.tags: List[Tag] = []
        self.notes: List[Note] = []

    def get_days_to_birthday(self) -> Optional[int]:
        if self.birthday:
            return self.birthday.days_to_birthday()
        return None

    def get_age_next_birthday(self) -> Optional[int]:
        """Return the age the contact will turn on their next birthday, or None."""
        if self.birthday:
            return self.birthday.age_next_birthday()
        return None

    def add_phone(self, phone: Phone):
        if phone.value not in [p.value for p in self.phones]:
            self.phones.append(phone)

    def remove_phone(self, phone_str: str):
        self.phones = [p for p in self.phones if p.value != phone_str]

    def add_email(self, email: Email):
        if email.value not in [e.value for e in self.emails]:
            self.emails.append(email)

    def remove_email(self, email_str: str):
        self.emails = [e for e in self.emails if e.value != email_str]

    def set_birthday(self, birthday: Birthday):
        self.birthday = birthday

    def clear_birthday(self):
        self.birthday = None

    def add_tag(self, tag: Tag):
        if tag.value not in [t.value for t in self.tags]:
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
    def from_dict(cls, data: dict) -> 'Record':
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
        return f"Record(name='{self.name}', phones={len(self.phones)}, emails={len(self.emails)})"


class AddressBook:
    def __init__(self):
        self.records: List[Record] = []

    def get_all(self) -> List[Record]:
        return self.records

    def add_record(self, record: Record) -> None:
        if self.find(record.name):
            raise DomainValidationError(f"Contact '{record.name}' already exists.")
        self.records.append(record)

    def delete_record(self, name: str) -> None:
        for r in self.records:
            if r.name.lower() == name.strip().lower():
                self.records.remove(r)
                return
        raise DomainValidationError(f"Contact '{name}' not found.")

    def find(self, name: str) -> Optional[Record]:
        for r in self.records:
            if r.name.lower() == name.strip().lower():
                return r
        return None

    def search(self, query: str) -> List[Record]:
        query = query.strip().lower()
        if not query:
            return self.records
        
        results = []
        for r in self.records:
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
        return results

    def sort(self, by: str = "name", desc: bool = False) -> List[Record]:
        by = by.strip().lower()
        if by == "name":
            return sorted(self.records, key=lambda r: r.name.lower(), reverse=desc)
        elif by == "phone":
            def get_phone_num(r):
                if not r.phones: return 0
                return int(re.sub(r'\D', '', r.phones[0].value))
            return sorted(self.records, key=get_phone_num, reverse=desc)
        elif by == "email":
            return sorted(self.records, key=lambda r: r.emails[0].value.lower() if r.emails else "", reverse=desc)
        elif by == "birthday":
            def get_upcoming(r):
                d = r.get_days_to_birthday()
                return d if d is not None else 9999
            return sorted(self.records, key=get_upcoming, reverse=desc)
        elif by == "tag":
            return sorted(self.records, key=lambda r: r.tags[0].value if r.tags else "", reverse=desc)
        else:
            return self.records

    def set_records(self, records: List[Record]):
        self.records = records

