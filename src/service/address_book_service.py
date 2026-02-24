from typing import Any, Optional, Dict, List
import logging

from src.domain.models import Record, AddressBook, Phone, Email, Birthday, Tag, Note
from src.domain.exceptions import DomainValidationError
from src.persistence.storage import StorageBackend
from src.persistence.json_storage import JSONStorage
from src.persistence.csv_storage import CSVStorage
from src.persistence.pkl_storage import PickleStorage
from src.persistence.yaml_storage import YAMLStorage
from src.persistence.sqlite_storage import SQLiteStorage

logger = logging.getLogger(__name__)


class AddressBookService:
    """
    Application service coordinating:
    - domain AddressBook
    - persistence backends
    - import/export workflows

    This layer contains NO business rules.
    """

    def __init__(self):
        self.book = AddressBook()

        self.backends: Dict[str, StorageBackend] = {
            "json": JSONStorage("data/data.json"),
            "csv": CSVStorage("data/data.csv"),
            "pkl": PickleStorage("data/data.pkl"),
            "yaml": YAMLStorage("data/data.yaml"),
            "sqlite": SQLiteStorage("data/data.sqlite"),
        }

        self._load_initial_data()

    # ------------------------------------------------------------------
    # Bootstrap & persistence
    # ------------------------------------------------------------------

    def _load_initial_data(self) -> None:
        """
        Load initial state from the first non-empty backend.
        Does NOT persist anything unless data was actually loaded.
        """
        for backend in self.backends.values():
            try:
                records = backend.load()
            except Exception as e:
                logger.warning("Bootstrap: failed loading from backend %s: %s", backend, e)
                continue

            if records:
                self.book.set_records(records)
                logger.info("Bootstrap: loaded %d records from %s", len(records), backend.__class__.__name__)
                self._save_all()
                return

        # No data found anywhere: keep clean slate, do NOT create files
        logger.info("Bootstrap: no existing data found, starting with empty address book.")

    def _save_all(self) -> None:
        """
        Persist current state to all backends.
        Fail-fast: any backend error aborts the operation.
        """
        records = self.book.get_all()
        for backend in self.backends.values():
            backend.save(records)

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def get_all_records(self) -> List[dict]:
        return [r.to_dict() for r in self.book.get_all()]

    def get_record(self, name: str) -> Optional[Dict[str, Any]]:
        record = self.book.find(name)
        return record.to_dict() if record else None

    def search_records(self, query: str, sort_by: str = "", desc: bool = False) -> List[dict]:
        results = self.book.search(query)
        if sort_by:
            temp = AddressBook()
            temp.set_records(results)
            results = temp.sort(sort_by, desc)
        return [r.to_dict() for r in results]

    def sort_records(self, by: str, desc: bool = False) -> List[dict]:
        return [r.to_dict() for r in self.book.sort(by, desc)]

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def _check_duplicates(self, phones: List[str], emails: List[str], exclude_name: Optional[str] = None) -> None:
        parsed_phones = {Phone(p).value for p in phones}
        parsed_emails = {Email(e).value.lower() for e in emails}

        for r in self.book.get_all():
            if exclude_name and r.name.lower() == exclude_name.lower():
                continue

            for p in r.phones:
                if p.value in parsed_phones:
                    raise ValueError(f"Phone {p.value} is already used by '{r.name}'.")

            for e in r.emails:
                if e.value.lower() in parsed_emails:
                    raise ValueError(f"Email {e.value} is already used by '{r.name}'.")

    def add_record(
        self,
        name: str,
        phones: Optional[List[str]] = None,
        emails: Optional[List[str]] = None,
        birthday: str = "",
        tags: Optional[List[str]] = None,
        notes: Optional[List[str]] = None,
    ) -> dict:

        if self.book.find(name):
            raise ValueError(f"Contact '{name}' already exists.")

        phones = phones or []
        emails = emails or []

        self._check_duplicates(phones, emails)

        record = Record(name)

        for p in phones:
            record.add_phone(Phone(p))
        for e in emails:
            record.add_email(Email(e))
        if birthday:
            record.set_birthday(Birthday(birthday))
        for t in tags or []:
            record.add_tag(Tag(t))
        for n in notes or []:
            record.add_note(Note(n))

        self.book.add_record(record)
        self._save_all()
        return record.to_dict()

    def delete_record(self, name: str) -> None:
        self.book.delete_record(name)
        self._save_all()

    def update_record(
        self,
        old_name: str,
        new_name: str,
        phones: List[str],
        emails: List[str],
        birthday: str,
        tags: List[str],
        notes: List[str],
    ) -> None:

        record = self.book.find(old_name)
        if not record:
            raise ValueError(f"Contact '{old_name}' not found.")

        if old_name.lower() != new_name.lower() and self.book.find(new_name):
            raise ValueError(f"Contact '{new_name}' already exists.")

        self._check_duplicates(phones, emails, exclude_name=old_name)

        # Rebuild record safely
        updated = Record(new_name)
        for p in phones:
            updated.add_phone(Phone(p))
        for e in emails:
            updated.add_email(Email(e))
        if birthday:
            updated.set_birthday(Birthday(birthday))
        for t in tags:
            updated.add_tag(Tag(t))
        for n in notes:
            updated.add_note(Note(n))

        self.book.delete_record(old_name)
        self.book.add_record(updated)

        self._save_all()

    # ------------------------------------------------------------------
    # Import / Export
    # ------------------------------------------------------------------

    def _find_match(self, record: Record) -> Optional[Record]:
        existing = self.book.find(record.name)
        if existing:
            return existing

        incoming_emails = {e.value.lower() for e in record.emails}
        incoming_phones = {p.value for p in record.phones}

        for r in self.book.get_all():
            if incoming_emails & {e.value.lower() for e in r.emails}:
                return r
            if incoming_phones & {p.value for p in r.phones}:
                return r

        return None

    def import_data(self, backend: StorageBackend) -> Dict[str, Any]:
        stats = {"imported": 0, "merged": 0, "skipped": 0, "warnings": []}

        imported_records = backend.load()
        if not imported_records:
            return stats

        for incoming in imported_records:
            try:
                valid = Record(incoming.name)

                for p in incoming.phones:
                    try:
                        valid.add_phone(Phone(p.value))
                    except DomainValidationError:
                        stats["warnings"].append(f"Invalid phone '{p.value}' skipped for '{valid.name}'")

                for e in incoming.emails:
                    try:
                        valid.add_email(Email(e.value))
                    except DomainValidationError:
                        stats["warnings"].append(f"Invalid email '{e.value}' skipped for '{valid.name}'")

                if incoming.birthday:
                    valid.set_birthday(Birthday(incoming.birthday.value))

                for t in incoming.tags:
                    valid.add_tag(Tag(t.value))
                for n in incoming.notes:
                    valid.add_note(Note(n.value))

            except DomainValidationError as e:
                stats["warnings"].append(str(e))
                stats["skipped"] += 1
                continue

            existing = self._find_match(valid)
            if existing:
                for p in valid.phones:
                    existing.add_phone(p)
                for e in valid.emails:
                    existing.add_email(e)
                for t in valid.tags:
                    existing.add_tag(t)
                for n in valid.notes:
                    existing.add_note(n)
                if valid.birthday:
                    existing.set_birthday(valid.birthday)

                stats["merged"] += 1
            else:
                self.book.add_record(valid)
                stats["imported"] += 1

        self.book.set_records(self.book.sort("name"))
        self._save_all()

        return stats

    def export_data(self, backend: StorageBackend) -> None:
        self._save_all()
        backend.save(self.book.get_all())