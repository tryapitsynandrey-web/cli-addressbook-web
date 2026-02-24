# Address Book Bot Web Console

A local-first contact management web application implemented in Python and Flask with a small Vanilla JavaScript frontend.

<!-- Tech Stack badges: derived from repository files -->
![Python](https://img.shields.io/badge/Python-blue)
![Flask](https://img.shields.io/badge/Flask-3.0.3-green)
![Werkzeug](https://img.shields.io/badge/Werkzeug-3.0.3-yellow)
![SQLite](https://img.shields.io/badge/SQLite-lightgrey)
## 🌟 About the Project

### Context
Modern contact management tools often abstract data ownership away from users, locking information inside proprietary cloud platforms with limited transparency and portability.

### Task
Design and implement a **high-performance, domain-validated, local-first address book** that guarantees full data ownership while maintaining a modern web-based user experience.

### Solution
A layered web application with a **Flask/Python backend** and a **Vanilla JS frontend**.

The system enforces strict domain rules natively:
- validated international phone numbers
- normalized email addresses
- bounded and normalized birth dates

A deliberate **write-everywhere persistence strategy** synchronizes state across **JSON, CSV, Pickle, YAML, and SQLite** in real time.

### Result
A production-grade local web application that:
- guarantees data integrity
- prevents global duplicates
- supports advanced column-level filtering
- enables seamless multi-format import and export

## Description

This repository implements an address book web application with the following verified properties (derived from source files):

- Backend: Flask application entry point at `app.py` (root). The application factory is `src.web.app.create_app()`.
- Domain: strict validation for phones, emails and birthdays implemented in `src/domain/models.py`.
- Persistence: multiple storage backends implemented under `src/persistence/` (JSON, CSV, Pickle, YAML, SQLite).
- Service layer: orchestration and global duplicate checks are implemented in `src/service/address_book_service.py`.

All statements in this README are based on project files. See "Limitations & Assumptions" for items that could not be inferred with certainty.
## Architecture Overview

The repository uses a layered layout mapped directly to the filesystem:

- `app.py` — application bootstrap (calls `create_app()` from `src/web/app.py`).
- `src/web/` — Flask application factory, REST routes, templates (`src/web/templates/`) and static assets (`src/web/static/`).
- `src/service/` — `AddressBookService` coordinates domain model and persistence backends.
- `src/domain/` — domain value objects and aggregates (validation and invariants live here).
- `src/persistence/` — storage backend implementations: `json_storage.py`, `csv_storage.py`, `pkl_storage.py`, `yaml_storage.py`, `sqlite_storage.py` and the `StorageBackend` interface.
- `data/` — runtime persistence outputs (data.json, data.csv, data.pkl, data.yaml, data.sqlite) if created at runtime.

This description maps 1:1 to existing directories and files; no abstract layers are introduced.
## Project Structure

Top-level layout (files and directories present in repository):

```
app.py
requirements.txt
data/                # runtime outputs (may be empty or absent)
src/
   domain/
   persistence/
   service/
   web/
test_addressbook/    # example import files
```

## Installation

### Local

1. Create and activate a Python virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run the application (examples use bash/macOS):

```bash
export FLASK_SECRET_KEY="your-secure-dev-key"
export FLASK_DEBUG=1
export FLASK_PORT=5002   # optional, defaults to 5002
python app.py
```

The app listens by default on `http://127.0.0.1:5002`.

### Docker

No Dockerfile or docker-compose configuration exists in the repository. Docker is not supported by the current sources.
## Usage

### CLI

No CLI entrypoint is provided in the repository. The application is a web service.

### Web

Run the app (see Installation) and open:

`/` — web UI (templates in `src/web/templates/`).

Selected API endpoints implemented in `src/web/app.py`:

- `GET /api/contacts` — list/search contacts. Query params: `q`, `sort`, `desc`.
- `POST /api/contacts` — create a contact (expects JSON body).
- `PUT /api/contacts/<name>` — update contact named `<name>`.
- `DELETE /api/contacts/<name>` — remove contact.
- `POST /api/import` — import from uploaded file (json/csv/pkl/yaml/sqlite).
- `GET /api/export?format=<fmt>` — export stored data (formats: json,csv,pkl,yaml,sqlite).

Behavior notes: add/update/import actions perform domain validation and the service persists the canonical state across all backends.
## Development Notes

- Domain validation and invariants are implemented in `src/domain/models.py` (value objects and aggregates).
- `src/service/address_book_service.py` orchestrates persistence and enforces global uniqueness for phones/emails during writes and imports.
- Persistence implementations use atomic write patterns (e.g., JSON uses temp+replace; SQLite uses transactions).
- No automated tests are present in the repository root; example import files live in `test_addressbook/`.

Follow standard Python development practices (virtual environments, pinned `requirements.txt`).
## Limitations & Assumptions

- Python runtime version is not pinned by source files. The project contains Python 3 code and a `requirements.txt` with libraries compatible with modern Python versions. Because no explicit `python_requires` or runtime config exists, the exact supported Python versions cannot be asserted here.
- No Docker configuration or container manifests are present; Docker support is not available in the repository.
- There are no automated test suites or CI configuration files in the repository root.
- The repository contains example/import files under `test_addressbook/` and a `data/` folder that appears used for runtime outputs; their contents are treated as examples, not authoritative fixtures.

For each uncertainty above, the reason is "not present in repository files".
## License

Not specified

# Address Book Bot Web Console

A robust, local-first contact management web application built with **Python**, **Flask**, and **Vanilla JavaScript**, featuring strict domain validation and real-time multi-format data synchronization.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.0.3-green)
![Vanilla JS](https://img.shields.io/badge/Vanilla_JS-ES6-yellow)

---

## 🌟 About the Project

### Context
Modern contact management tools often abstract data ownership away from users, locking information inside proprietary cloud platforms with limited transparency and portability.

### Task
Design and implement a **high-performance, domain-validated, local-first address book** that guarantees full data ownership while maintaining a modern web-based user experience.

### Solution
A layered web application with a **Flask/Python backend** and a **Vanilla JS frontend**.

The system enforces strict domain rules natively:
- validated international phone numbers
- normalized email addresses
- bounded and normalized birth dates

A deliberate **write-everywhere persistence strategy** synchronizes state across **JSON, CSV, Pickle, YAML, and SQLite** in real time.

### Result
A production-grade local web application that:
- guarantees data integrity
- prevents global duplicates
- supports advanced column-level filtering
- enables seamless multi-format import and export

---

## 🚀 Key Features
# Address Book Bot Web Console

A robust, local-first contact management web application built with **Python**, **Flask**, and **Vanilla JavaScript**, featuring strict domain validation and real-time multi-format data synchronization.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.0.3-green)
![Vanilla JS](https://img.shields.io/badge/Vanilla_JS-ES6-yellow)

---

## 🌟 About the Project

### Context
Modern contact management tools often abstract data ownership away from users, locking information inside proprietary cloud platforms with limited transparency and portability.

### Task
Design and implement a **high-performance, domain-validated, local-first address book** that guarantees full data ownership while maintaining a modern web-based user experience.

### Solution
A layered web application with a **Flask/Python backend** and a **Vanilla JS frontend**.

The system enforces strict domain rules natively:
- validated international phone numbers
- normalized email addresses
- bounded and normalized birth dates

A deliberate **write-everywhere persistence strategy** synchronizes state across **JSON, CSV, Pickle, YAML, and SQLite** in real time.

### Result
A production-grade local web application that:
- guarantees data integrity
- prevents global duplicates
- supports advanced column-level filtering
- enables seamless multi-format import and export

---

## 🚀 Key Features

| Feature | Description | Status |
|------|------------|--------|
| **Multi-Format Sync** | Concurrent persistence across JSON, CSV, PKL, YAML, and SQLite | 🟢 Active |
| **Strict Domain Validation** | Backend-enforced validation for phones, emails, and dates | 🟢 Active |
| **Global Deduplication** | Prevents reuse of identical phones or emails across contacts | 🟢 Active |
| **Advanced Filtering** | Column-level filtering (OR within columns, AND across columns) | 🟢 Active |
| **Theme System** | Dark/Light mode with state stored in `localStorage` | 🟢 Active |
| **Import / Export** | Drag-and-drop import and configurable export | 🟢 Active |

---

## 📂 Architecture Overview

The project follows a **strict layered architecture** with clear separation of concerns.

```text
cli-bot-web/
├── app.py                     # Application bootstrap (Flask runner)
├── requirements.txt           # Minimal runtime dependencies
├── data/                      # Runtime-only persistence outputs
│   └── data.(csv|json|pkl|sqlite|yaml)
├── src/
│   ├── domain/                # Core business logic
│   │   ├── exceptions.py      # Domain-specific validation errors
│   │   └── models.py          # Phone, Email, Birthday, Tag, Record entities
│   ├── persistence/           # Storage and serialization layer
│   │   ├── storage.py         # Abstract storage interface
│   │   ├── json_storage.py
│   │   ├── csv_storage.py
│   │   ├── pkl_storage.py
│   │   ├── yaml_storage.py
│   │   ├── sqlite_storage.py
│   │   └── import_normalizer.py
│   ├── service/               # Orchestration and global rules
│   │   └── address_book_service.py
│   └── web/                   # Web API and frontend
│       ├── app.py             # Flask routes and REST API
│       ├── ux_messages.py     # Centralized UX messaging
│       ├── templates/
│       │   ├── base.html
│       │   └── index.html
│       └── static/
│           ├── css/style.css
│           └── js/app.js
```

## 🛠 Getting Started

### Prerequisites
- Python 3.10 or higher
- `pip`
- `git`

### Installation

1. Clone the repository and enter the project directory:

```bash
git clone https://github.com/tryapitsynandrey-web/cli-addressbook-web.git
cd cli-addressbook-web
```

2. Create a virtual environment, activate it and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS / Linux
# On Windows (PowerShell): .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
```

3. Set environment variables and run the app:

```bash
export FLASK_SECRET_KEY="your-secure-dev-key"
export FLASK_DEBUG=1
python app.py
```

The server starts at:

http://127.0.0.1:5002

## 💻 Usage Example

1. Open the web interface at http://127.0.0.1:5002
2. Click "Add Contact"
3. Enter example values:
   - Name: John Doe
   - Phone: +12345678910
   - Birthday: 1990-05-12
4. What happens:
   - The system validates input at the domain level
   - Dates are normalized to YYYY-MM-DD
   - Data is persisted to all supported storage formats

## 🧠 Developer Notes

### Design Decisions

- **Fat Domain, Thin Controllers**: All validation and invariants are enforced inside `src/domain/models.py`. Web controllers act only as adapters, translating HTTP payloads into domain calls.
- **Redundant Storage Pattern (Intentional)**: Writing to multiple formats on every save is a deliberate design choice to evaluate data portability and exit strategies. For address books under ~10,000 records, synchronous writes remain acceptable.
- **Global Deduplication**: Contact creation performs in-memory safeguards to prevent reuse of identical emails or phone numbers before persistence.