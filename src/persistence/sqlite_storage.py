import sqlite3
import json
import os
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record

class SQLiteStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.sqlite"):
        self.filepath = filepath
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.filepath, timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS records (
                    name TEXT PRIMARY KEY,
                    data JSON NOT NULL
                )
            ''')
            conn.commit()

    def save(self, records: List[Record]) -> None:
        with sqlite3.connect(self.filepath, timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM records')
            
            data_tuples = []
            for r in records:
                # We store the entire payload as JSON inside the row to preserve complex nested structures trivially
                # while still allowing Name to be indexed as the Primary Key.
                d = r.to_dict()
                data_tuples.append((r.name, json.dumps(d)))
                
            cursor.executemany('INSERT INTO records (name, data) VALUES (?, ?)', data_tuples)
            conn.commit()

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []
        
        records = []
        with sqlite3.connect(self.filepath, timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT data FROM records')
            rows = cursor.fetchall()
            for row in rows:
                try:
                    d = json.loads(row[0])
                    records.append(Record.from_dict(d))
                except json.JSONDecodeError:
                    pass
        return records
