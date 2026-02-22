import yaml
import os
import logging
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record
from src.persistence.import_normalizer import normalize_json_contacts

logger = logging.getLogger(__name__)


class YAMLStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.yaml"):
        self.filepath = filepath

    def save(self, records: List[Record]) -> None:
        data = [r.to_dict() for r in records]
        with open(self.filepath, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False)

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []

        with open(self.filepath, "r", encoding="utf-8") as f:
            try:
                raw = yaml.safe_load(f)
            except yaml.YAMLError as e:
                logger.warning(f"YAMLStorage.load: failed to parse '{self.filepath}': {e}")
                return []

        if not raw:
            return []

        try:
            normalized = normalize_json_contacts(raw)
        except ValueError as e:
            logger.warning(f"YAMLStorage.load: unsupported structure: {e}")
            return []

        records: List[Record] = []
        for item in normalized:
            try:
                records.append(Record.from_dict(item))
            except Exception as e:
                logger.warning(f"YAMLStorage.load: skipping malformed record '{item.get('name', '?')}': {e}")
        return records
