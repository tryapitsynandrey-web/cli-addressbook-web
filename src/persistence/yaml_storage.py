import yaml
import os
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record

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
                data = yaml.safe_load(f)
                if not data:
                    return []
                return [Record.from_dict(item) for item in data]
            except yaml.YAMLError:
                return []
