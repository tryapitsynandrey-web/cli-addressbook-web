import abc
from typing import List
from src.domain.models import Record


class StorageBackend(abc.ABC):
    """Abstract base class for data persistence."""
    
    @abc.abstractmethod
    def save(self, records: List[Record]) -> None:
        """Save a list of records to storage."""
        pass
        
    @abc.abstractmethod
    def load(self) -> List[Record]:
        """Load a list of records from storage."""
        pass
