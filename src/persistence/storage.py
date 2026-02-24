import abc
from typing import List
from src.domain.models import Record


class StorageBackend(abc.ABC):
    """
    Abstract base class for data persistence backends.

    Implementations are responsible for:
    - Persisting domain Records to a concrete storage format
    - Loading Records back into domain objects
    - Handling storage-specific errors internally where possible

    Contract guarantees:
    - `load()` MUST return a list (possibly empty), never None
    - Returned records MUST be independent objects (no shared internal state)
    """

    @abc.abstractmethod
    def save(self, records: List[Record]) -> None:
        """
        Persist the given list of records to storage.

        Implementations may:
        - Overwrite existing data
        - Replace records atomically

        Raises:
            Implementation-specific exceptions if persistence fails.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def load(self) -> List[Record]:
        """
        Load records from storage.

        Returns:
            List[Record]: a list of loaded records.
            If storage does not exist or is empty, returns an empty list.

        Implementations SHOULD:
        - Be tolerant to malformed or partial data
        - Skip invalid records rather than failing entirely
        """
        raise NotImplementedError