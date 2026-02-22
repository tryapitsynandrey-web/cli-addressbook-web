import pickle
import os
import logging
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record
from src.persistence.import_normalizer import normalize_json_contacts

logger = logging.getLogger(__name__)


class PickleStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.pkl"):
        self.filepath = filepath

    def save(self, records: List[Record]) -> None:
        with open(self.filepath, "wb") as f:
            pickle.dump([r.to_dict() for r in records], f)

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []

        with open(self.filepath, "rb") as f:
            try:
                raw = pickle.load(f)
            except (pickle.UnpicklingError, EOFError, Exception) as e:
                logger.warning(f"PickleStorage.load: failed to unpickle '{self.filepath}': {e}")
                return []

        if not raw:
            return []

        # Normalize through the same pipeline as JSON/YAML
        try:
            normalized = normalize_json_contacts(raw)
        except ValueError as e:
            logger.warning(f"PickleStorage.load: unsupported structure: {e}")
            return []

        records: List[Record] = []
        for item in normalized:
            try:
                records.append(Record.from_dict(item))
            except Exception as e:
                logger.warning(f"PickleStorage.load: skipping malformed record '{item.get('name', '?')}': {e}")
        return records
