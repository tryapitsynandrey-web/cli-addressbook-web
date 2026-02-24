import sqlite3
import json
import os
import logging
from typing import List

from src.persistence.storage import StorageBackend
from src.domain.models import Record
from src.domain.exceptions import DomainValidationError

logger = logging.getLogger(__name__)


class SQLiteStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.sqlite"):
        self.filepath = filepath
        self._ensure_parent_dir()
        self._init_db()

    def _ensure_parent_dir(self) -> None:
        parent = os.path.dirname(self.filepath)
        if parent:
            os.makedirs(parent, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        # Keep timeouts consistent, and enable safe defaults
        conn = sqlite3.connect(self.filepath, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _json_valid_supported(self, conn: sqlite3.Connection) -> bool:
        """
        Check whether SQLite JSON1 functions are available (json_valid).
        If not available, we avoid CHECK constraints using json_valid.
        """
        try:
            conn.execute("SELECT json_valid('{}');").fetchone()
            return True
        except sqlite3.OperationalError:
            return False

    def _init_db(self) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()

            if self._json_valid_supported(conn):
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS records (
                        name TEXT PRIMARY KEY,
                        data TEXT NOT NULL CHECK (json_valid(data))
                    )
                    """
                )
            else:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS records (
                        name TEXT PRIMARY KEY,
                        data TEXT NOT NULL
                    )
                    """
                )

            conn.commit()

    def save(self, records: List[Record]) -> None:
        # Store each record as JSON; name remains indexed/unique
        data_tuples = []
        for r in records:
            d = r.to_dict()
            data_tuples.append((r.name, json.dumps(d, ensure_ascii=False)))

        with self._connect() as conn:
            cursor = conn.cursor()
            # One transaction: replace rows atomically without DELETE-all
            cursor.executemany(
                "INSERT OR REPLACE INTO records (name, data) VALUES (?, ?)",
                data_tuples,
            )
            conn.commit()

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []

        records: List[Record] = []

        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name, data FROM records")
            rows = cursor.fetchall()

            for name, payload in rows:
                try:
                    d = json.loads(payload)
                    records.append(Record.from_dict(d))
                except json.JSONDecodeError as e:
                    logger.warning(
                        "SQLiteStorage.load: invalid JSON for record '%s': %s",
                        name, e
                    )
                except DomainValidationError as e:
                    logger.warning(
                        "SQLiteStorage.load: invalid domain data for record '%s': %s",
                        name, e
                    )
                except (TypeError, KeyError) as e:
                    logger.warning(
                        "SQLiteStorage.load: malformed data for record '%s': %s",
                        name, e
                    )

        return records