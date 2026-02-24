import csv
import os
import logging
from typing import List, Iterable

from src.persistence.storage import StorageBackend
from src.domain.models import Record, Phone, Email, Birthday, Tag, Note
from src.domain.exceptions import DomainValidationError
from src.persistence.import_normalizer import normalize_date

logger = logging.getLogger(__name__)


class CSVStorage(StorageBackend):
    def __init__(self, filepath: str = "data/data.csv"):
        self.filepath = filepath

    def _ensure_parent_dir(self) -> None:
        parent = os.path.dirname(self.filepath)
        if parent:
            os.makedirs(parent, exist_ok=True)

    @staticmethod
    def _split_multi(raw: str) -> Iterable[str]:
        """
        Split multi-value CSV fields. Supports ';' first, then ',' for backward compatibility.
        """
        raw = (raw or "").strip()
        if not raw:
            return []
        delim = ';' if ';' in raw else ','
        return (part.strip() for part in raw.split(delim) if part.strip())

    def save(self, records: List[Record]) -> None:
        self._ensure_parent_dir()

        with open(self.filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(
                f,
                delimiter=",",
                quoting=csv.QUOTE_MINIMAL,
                lineterminator="\n",
            )
            writer.writerow(["name", "phones", "emails", "birthday", "tags", "notes"])

            for r in records:
                d = r.to_dict()
                writer.writerow([
                    d["name"],
                    ";".join(d["phones"]),
                    ";".join(d["emails"]),
                    d["birthday"] or "",
                    ";".join(d["tags"]),
                    ";".join(d["notes"]),
                ])

    def load(self) -> List[Record]:
        if not os.path.exists(self.filepath):
            return []

        records: List[Record] = []

        with open(self.filepath, mode="r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)

            for row_num, row in enumerate(reader, start=2):
                name = (row.get("name") or "").strip()
                if not name:
                    logger.warning("CSVStorage.load: row %s has no name, skipping.", row_num)
                    continue

                try:
                    r = Record(name)
                except DomainValidationError as e:
                    logger.warning("CSVStorage.load: row %s invalid name '%s': %s", row_num, name, e)
                    continue
                except Exception as e:
                    logger.warning("CSVStorage.load: row %s unexpected error creating Record: %s", row_num, e)
                    continue

                # Phones
                for p in self._split_multi(row.get("phones")):
                    try:
                        r.add_phone(Phone(p))
                    except DomainValidationError as e:
                        logger.warning("CSVStorage.load: row %s skipping phone '%s': %s", row_num, p, e)

                # Emails (support both headers)
                emails_cell = (row.get("emails") or row.get("email") or "")
                for e in self._split_multi(emails_cell):
                    try:
                        r.add_email(Email(e))
                    except DomainValidationError as ex:
                        logger.warning("CSVStorage.load: row %s skipping email '%s': %s", row_num, e, ex)

                # Birthday
                birthday_raw = (row.get("birthday") or "").strip()
                if birthday_raw:
                    normalized = normalize_date(birthday_raw)
                    if not normalized:
                        logger.warning("CSVStorage.load: row %s unparseable birthday '%s'", row_num, birthday_raw)
                    else:
                        try:
                            r.set_birthday(Birthday(normalized))
                        except DomainValidationError as e:
                            logger.warning(
                                "CSVStorage.load: row %s skipping birthday '%s' (normalized '%s'): %s",
                                row_num, birthday_raw, normalized, e
                            )

                # Tags
                for t in self._split_multi(row.get("tags")):
                    try:
                        r.add_tag(Tag(t))
                    except DomainValidationError as e:
                        logger.warning("CSVStorage.load: row %s skipping tag '%s': %s", row_num, t, e)

                # Notes
                # NOTE: This preserves your current "multiple notes in one cell separated by ; or ,".
                # If notes can contain ';' or ',', consider switching to JSON-in-cell later.
                for n in self._split_multi(row.get("notes")):
                    try:
                        r.add_note(Note(n))
                    except DomainValidationError as e:
                        logger.warning("CSVStorage.load: row %s skipping note (len=%s): %s", row_num, len(n), e)

                records.append(r)
        return records
