import json
import os
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record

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
                data = json.load(f)
                return [Record.from_dict(item) for item in data]
            except json.JSONDecodeError:
                return []
