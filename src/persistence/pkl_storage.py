import pickle
import os
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record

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
                data = pickle.load(f)
                return [Record.from_dict(item) for item in data]
            except (pickle.UnpicklingError, EOFError):
                return []
