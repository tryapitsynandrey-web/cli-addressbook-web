import csv
import os
import logging
from typing import List
from src.persistence.storage import StorageBackend
from src.domain.models import Record, Phone, Email, Birthday, Tag, Note
from src.persistence.import_normalizer import normalize_date

logger = logging.getLogger(__name__)


class CSVStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.csv"):
        self.filepath = filepath

    def save(self, records: List[Record]) -> None:
        with open(self.filepath, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, delimiter=',', quoting=csv.QUOTE_MINIMAL)
            writer.writerow(['name', 'phones', 'emails', 'birthday', 'tags', 'notes'])
            for r in records:
                d = r.to_dict()
                writer.writerow([
                    d['name'],
                    ';'.join(d['phones']),
                    ';'.join(d['emails']),
                    d['birthday'] if d['birthday'] else '',
                    ';'.join(d['tags']),
                    ';'.join(d['notes'])
                ])

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []

        records: List[Record] = []
        with open(self.filepath, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                try:
                    name = (row.get('name') or '').strip()
                    if not name:
                        logger.warning(f"CSVStorage.load: row {row_num} has no name, skipping.")
                        continue

                    r = Record(name)

                    # Phones: try semicolon first, then comma
                    phones_raw = (row.get('phones') or '').strip()
                    if phones_raw:
                        delim = ';' if ';' in phones_raw else ','
                        for p in phones_raw.split(delim):
                            p = p.strip()
                            if p:
                                try:
                                    r.add_phone(Phone(p))
                                except Exception as e:
                                    logger.warning(f"CSVStorage.load: row {row_num} skipping phone '{p}': {e}")

                    # Emails: support both 'emails' and 'email' header
                    emails_raw = (row.get('emails') or row.get('email') or '').strip()
                    if emails_raw:
                        delim = ';' if ';' in emails_raw else ','
                        for e in emails_raw.split(delim):
                            e = e.strip()
                            if e:
                                try:
                                    r.add_email(Email(e))
                                except Exception as ex:
                                    logger.warning(f"CSVStorage.load: row {row_num} skipping email '{e}': {ex}")

                    # Birthday: normalize through import_normalizer
                    birthday_raw = (row.get('birthday') or '').strip()
                    if birthday_raw:
                        normalized = normalize_date(birthday_raw)
                        if normalized:
                            try:
                                r.set_birthday(Birthday(normalized))
                            except Exception as e:
                                logger.warning(f"CSVStorage.load: row {row_num} skipping birthday '{birthday_raw}': {e}")
                        else:
                            logger.warning(f"CSVStorage.load: row {row_num} unparseable birthday '{birthday_raw}'")

                    # Tags
                    tags_raw = (row.get('tags') or '').strip()
                    if tags_raw:
                        delim = ';' if ';' in tags_raw else ','
                        for t in tags_raw.split(delim):
                            t = t.strip()
                            if t:
                                try:
                                    r.add_tag(Tag(t))
                                except Exception as e:
                                    logger.warning(f"CSVStorage.load: row {row_num} skipping tag '{t}': {e}")

                    # Notes
                    notes_raw = (row.get('notes') or '').strip()
                    if notes_raw:
                        delim = ';' if ';' in notes_raw else ','
                        for n in notes_raw.split(delim):
                            n = n.strip()
                            if n:
                                r.add_note(Note(n))

                    records.append(r)

                except Exception as e:
                    logger.warning(f"CSVStorage.load: row {row_num} skipped entirely: {e}")
                    continue

        return records
