# Address Book

A single-page Address Book application built with Python Flask and vanilla JavaScript. Manages contacts with five simultaneously-synced storage formats.

## Quick Start

```bash
# 1. Clone
git clone <repo-url>
cd cli-bot-web

# 2. Virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install
pip install -r requirements.txt

# 4. Run
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Features

| Feature | Details |
|---------|---------|
| **Contact CRUD** | Add, edit, delete contacts with name, phones, emails, birthday, tags, notes |
| **Live Validation** | Real-time input validation on keystroke — phone, email, birthday, Latin-only checks |
| **Import** | Drag-and-drop file import with merge logic (JSON, CSV, PKL, YAML, SQLite) |
| **Export** | Download contacts in any of the 5 supported formats |
| **Birthday Tracker** | Days remaining + age on next birthday displayed per contact |
| **Search & Sort** | Real-time search, sortable columns with ascending/descending toggle |
| **Dark/Light Mode** | Theme toggle persisted in localStorage |

## Data Storage

Every create, update, delete, or import operation writes to **all five** formats simultaneously in `data/`:

| File | Format |
|------|--------|
| `data.json` | JSON (primary read source on startup) |
| `data.csv` | CSV (semicolon-delimited multi-value fields) |
| `data.pkl` | Python Pickle |
| `data.yaml` | YAML |
| `data.sqlite` | SQLite (JSON blobs with name as PK) |

## Import / Export

**Import** — Click "Import", drag a file onto the dropzone (or click to browse). Supported: `.json`, `.csv`, `.pkl`, `.yaml`, `.yml`, `.sqlite`. Contacts are merged using deduplication rules:

- Match by **name** (case-insensitive) OR **email** OR **phone**
- If match found: merge missing fields (phones, emails, tags, notes are appended, never overwritten)
- Structured summary shown: added / merged / skipped counts

**Export** — Click "Export", select format, download.

## Date Format

- **UI display**: `DD.MM.YYYY`
- **Input accepted**: `DD.MM.YYYY`, `DD/MM/YYYY`, `YYYY-MM-DD`
- **Internal storage**: `YYYY-MM-DD`

## Phone Validation

Supported international formats (E.164):
- 🇺🇦 Ukraine: `+380XXXXXXXXX` (12 digits)
- 🇺🇸 US/Canada: `+1XXXXXXXXXX` (11 digits)
- 🇬🇧 UK: `+44XXXXXXXXXX` (12 digits)
- 🇪🇺 European: `+3X...` or `+4X...` (9-15 digits)

## Keyboard Shortcuts

- `Ctrl/Cmd + K` — Focus search bar
- `Escape` — Close any open modal

## Known Limitations

- **Carrier/operator detection**: Not implemented. Requires paid external API; omitted to avoid faking data.
- **DNS MX email validation**: Not implemented. Basic RFC syntax check is used. DNS lookups would add network dependency and latency.
- **Name field**: Latin characters only (A-Z, spaces, hyphens). Non-Latin names are skipped during import with a warning.

## Project Structure

```
cli-bot-web/
├── app.py                          # Entry point
├── data/                           # Auto-generated data files (5 formats)
├── src/
│   ├── domain/
│   │   ├── models.py               # Phone, Email, Birthday, Tag, Note, Record, AddressBook
│   │   └── exceptions.py           # DomainValidationError
│   ├── persistence/
│   │   ├── storage.py              # StorageBackend ABC
│   │   ├── json_storage.py
│   │   ├── csv_storage.py
│   │   ├── pkl_storage.py
│   │   ├── yaml_storage.py
│   │   ├── sqlite_storage.py
│   │   └── import_normalizer.py    # Date/phone/email normalization for imports
│   ├── service/
│   │   └── address_book_service.py # Business logic, import/export, sync
│   └── web/
│       ├── app.py                  # Flask routes
│       ├── ux_messages.py          # Rotating UX messages
│       ├── templates/
│       │   ├── base.html
│       │   └── index.html
│       └── static/
│           ├── css/style.css
│           └── js/app.js
├── test_addressbook/               # Sample import test files
└── requirements.txt
```
