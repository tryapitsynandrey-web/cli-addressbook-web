import pickle
import os
import logging
from typing import List

from src.persistence.storage import StorageBackend
from src.domain.models import Record
from src.domain.exceptions import DomainValidationError
from src.persistence.import_normalizer import normalize_json_contacts

logger = logging.getLogger(__name__)


class PickleStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.pkl"):
        self.filepath = filepath

    def _ensure_parent_dir(self) -> None:
        parent = os.path.dirname(self.filepath)
        if parent:
            os.makedirs(parent, exist_ok=True)

    def save(self, records: List[Record]) -> None:
        """
        WARNING: Pickle is not safe to load from untrusted sources.
        This storage is intended for local, trusted usage only.
        """
        self._ensure_parent_dir()

        data = [r.to_dict() for r in records]

        tmp_path = f"{self.filepath}.tmp"
        with open(tmp_path, "wb") as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)

        os.replace(tmp_path, self.filepath)

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []

        try:
            with open(self.filepath, "rb") as f:
                raw = pickle.load(f)
        except (pickle.UnpicklingError, EOFError, OSError, ValueError) as e:
            logger.warning("PickleStorage.load: failed to unpickle '%s': %s", self.filepath, e)
            return []
        except Exception as e:
            # Keep a final safety net, but log clearly
            logger.warning("PickleStorage.load: unexpected error reading '%s': %s", self.filepath, e)
            return []

        if not raw:
            return []

        # Normalize through the same pipeline as JSON/YAML
        try:
            normalized = normalize_json_contacts(raw)
        except ValueError as e:
            logger.warning("PickleStorage.load: unsupported structure: %s", e)
            return []

        records: List[Record] = []
        for item in normalized:
            try:
                records.append(Record.from_dict(item))
            except DomainValidationError as e:
                logger.warning(
                    "PickleStorage.load: skipping invalid record '%s': %s",
                    (item.get("name") if isinstance(item, dict) else "?"),
                    e
                )
            except (TypeError, KeyError) as e:
                logger.warning("PickleStorage.load: skipping malformed record item: %s", e)
        return records