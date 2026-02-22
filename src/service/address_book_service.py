from typing import Any, Optional, Dict, List
from src.domain.models import Record, AddressBook, Phone, Email, Birthday, Tag, Note
from src.domain.exceptions import DomainValidationError
from src.persistence.storage import StorageBackend
from src.persistence.json_storage import JSONStorage
from src.persistence.csv_storage import CSVStorage
from src.persistence.pkl_storage import PickleStorage
from src.persistence.yaml_storage import YAMLStorage
from src.persistence.sqlite_storage import SQLiteStorage
import os
import logging

logger = logging.getLogger(__name__)

class AddressBookService:
    def __init__(self):
        self.book = AddressBook()
        
        # Instantiate 5 required format synced backends
        self.backends = {
            "json": JSONStorage("data/data.json"),
            "csv": CSVStorage("data/data.csv"),
            "pkl": PickleStorage("data/data.pkl"),
            "yaml": YAMLStorage("data/data.yaml"),
            "sqlite": SQLiteStorage("data/data.sqlite")
        }
        
        self._load_initial_data()

    def _load_initial_data(self):
        # We use JSON as the primary read source of truth to seed memory, 
        # but all 5 backends will be written to concurrently afterwards.
        # If no JSON exists, we'll try reading sequentially until one works.
        records = []
        for backend in self.backends.values():
            records = backend.load()
            if records:
                break
                
        self.book.set_records(records)
        
        # Immediately sync back to ensure all 5 exist if we booted from just 1
        self._save_all()

    def _save_all(self):
        records = self.book.get_all()
        for backend in self.backends.values():
            backend.save(records)

    def get_all_records(self) -> List[dict]:
        return [r.to_dict() for r in self.book.get_all()]

    def search_records(self, query: str, sort_by: str = "", desc: bool = False) -> List[dict]:
        results = self.book.search(query)
        if sort_by:
            temp_book = AddressBook()
            temp_book.set_records(results)
            results = temp_book.sort(sort_by, desc)
        return [r.to_dict() for r in results]

    def sort_records(self, by: str, desc: bool = False) -> List[dict]:
        return [r.to_dict() for r in self.book.sort(by, desc)]

    def get_record(self, name: str) -> Optional[Dict[str, Any]]:
        record = self.book.find(name)
        return record.to_dict() if record else None

    def add_record(self, name: str) -> dict:
        record = Record(name)
        self.book.add_record(record)
        self._save_all()
        return record.to_dict()

    def delete_record(self, name: str) -> None:
        self.book.delete_record(name)
        self._save_all()

    def update_record(self, old_name: str, new_name: str, phones: List[str], emails: List[str], birthday: str, tags: List[str], notes: List[str]) -> None:
        record = self.book.find(old_name)
        if not record:
            raise ValueError(f"Contact {old_name} not found.")

        # If name changed, we need to ensure it doesn't collide
        if old_name.lower() != new_name.lower() and self.book.find(new_name):
            raise ValueError(f"Contact {new_name} already exists.")

        record.name = new_name
        record.phones = []
        record.emails = []
        record.clear_birthday()
        record.tags = []
        record.notes = []

        for p in phones:
            record.add_phone(Phone(p))
        for e in emails:
            record.add_email(Email(e))
        if birthday:
            record.set_birthday(Birthday(birthday))
        for t in tags:
            record.add_tag(Tag(t))
        for n in notes:
            record.add_note(Note(n))

        self._save_all()

    def import_data(self, backend: StorageBackend) -> Dict[str, int]:
        imported_records = backend.load()
        stats = {"imported": 0, "merged": 0, "skipped": 0}
        
        for pending_record in imported_records:
            # Step 3 - Schema Validation
            # Try to cast everything using Domain layer rules to catch malformed nodes
            try:
                # Force checking the name first. If invalid, the Record __init__ will fail.
                valid_record = Record(pending_record.name)
                
                # Try phones, skip specific bad ones but keep good ones
                for p in pending_record.phones:
                    try:
                        valid_record.add_phone(Phone(p.value))
                    except DomainValidationError:
                        logger.warning(f"Skipped invalid phone '{p.value}' for {valid_record.name}")
                        
                # Try emails
                for e in pending_record.emails:
                    try:
                        valid_record.add_email(Email(e.value))
                    except DomainValidationError:
                        logger.warning(f"Skipped invalid email '{e.value}' for {valid_record.name}")
                        
                # Try birthday. If bad, set to None but don't reject the whole contact.
                if pending_record.birthday:
                    try:
                        valid_record.set_birthday(Birthday(pending_record.birthday.value))
                    except DomainValidationError:
                        logger.warning(f"Skipped invalid birthday '{pending_record.birthday.value}' for {valid_record.name}")
                        
                # Try tags
                for t in pending_record.tags:
                    try:
                        valid_record.add_tag(Tag(t.value))
                    except DomainValidationError:
                        logger.warning(f"Skipped invalid tag '{t.value}' for {valid_record.name}")
                        
                # Notes just carry over
                for n in pending_record.notes:
                    valid_record.add_note(Note(n.value))
                    
            except DomainValidationError as e:
                # Name was entirely missing or corrupt. We reject the contact completely.
                logger.warning(f"Skipped corrupt record entirely: {str(e)}")
                stats["skipped"] += 1
                continue
            except Exception as e:
                # Unforeseen parse error, e.g. .name didn't exist
                logger.warning(f"Skipped malformed record: {str(e)}")
                stats["skipped"] += 1
                continue

            # Step 4 - Merge logic for valid record
            existing = self.book.find(valid_record.name)
            if existing:
                # Merge logic: Add new elements uniquely
                for p in valid_record.phones:
                    existing.add_phone(p)
                for e in valid_record.emails:
                    existing.add_email(e)
                for t in valid_record.tags:
                    existing.add_tag(t)
                for n in valid_record.notes:
                    existing.add_note(n)
                # Overwrite birthday ONLY if the new valid_record actually has one
                if valid_record.birthday:
                    existing.set_birthday(valid_record.birthday)
                
                stats["merged"] += 1
            else:
                self.book.add_record(valid_record)
                stats["imported"] += 1
                
        # Phase 2 constraint: Sort contacts deterministically after merge
        sorted_records = self.book.sort("name")
        self.book.set_records(sorted_records)
        
        # Step 5 - Storage Sync (guarantees all 5 formats)
        self._save_all()
        
        return stats

    def export_data(self, backend: StorageBackend) -> None:
        # Since all 5 backends are live-synced, an 'export' is just 
        # serving the physical file out of the data dir.
        # But this function is kept for parity and future abstraction.
        self._save_all()
        backend.save(self.book.get_all())
