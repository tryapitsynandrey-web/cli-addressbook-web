import json
import os
import logging
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record
from src.persistence.import_normalizer import normalize_json_contacts

logger = logging.getLogger(__name__)


class JSONStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.json"):
        self.filepath = filepath

    def save(self, records: List[Record]) -> None:
        data = [r.to_dict() for r in records]
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []

        with open(self.filepath, "r", encoding="utf-8") as f:
            try:
                raw = json.load(f)
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(f"JSONStorage.load: failed to parse '{self.filepath}': {e}")
                return []

        if not raw:
            return []

        try:
            normalized = normalize_json_contacts(raw)
        except ValueError as e:
            logger.warning(f"JSONStorage.load: unsupported structure in '{self.filepath}': {e}")
            return []

        records: List[Record] = []
        for item in normalized:
            try:
                records.append(Record.from_dict(item))
            except Exception as e:
                logger.warning(f"JSONStorage.load: skipping malformed record '{item.get('name', '?')}': {e}")
        return records
