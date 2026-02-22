import csv
import os
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record, Phone, Email, Birthday, Tag, Note

class CSVStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.csv"):
        self.filepath = filepath

    def save(self, records: List[Record]) -> None:
        with open(self.filepath, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['name', 'phones', 'emails', 'birthday', 'tags', 'notes'])
            for r in records:
                d = r.to_dict()
                writer.writerow([
                    d['name'],
                    ','.join(d['phones']),
                    ','.join(d['emails']),
                    d['birthday'] if d['birthday'] else '',
                    ','.join(d['tags']),
                    ','.join(d['notes'])
                ])

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []
        records = []
        with open(self.filepath, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    name = row.get('name', '')
                    if not name:
                        continue
                        
                    r = Record(name)
                    
                    phones = row.get('phones', '')
                    if phones:
                        for p in phones.split(','): r.add_phone(Phone(p.strip()))
                            
                    emails = row.get('emails', '')
                    if emails:
                        for e in emails.split(','): r.add_email(Email(e.strip()))
                            
                    birthday = row.get('birthday', '')
                    if birthday: r.set_birthday(Birthday(birthday.strip()))
                        
                    tags = row.get('tags', '')
                    if tags:
                        for t in tags.split(','): r.add_tag(Tag(t.strip()))
                            
                    notes = row.get('notes', '')
                    if notes:
                        for n in notes.split(','): r.add_note(Note(n.strip()))
                        
                    records.append(r)
                except Exception:
                    continue
        return records
