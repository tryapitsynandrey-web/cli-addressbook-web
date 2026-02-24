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