# Address Book Bot Web Console
A robust, local-first Contact Management application built with Python, Flask, and Vanilla JS, featuring real-time multi-format data synchronization.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.0.3-green)
![Vanilla JS](https://img.shields.io/badge/Vanilla_JS-ES6-yellow)

## 🌟 About the Project

**Context:**  
Modern contact management applications often abstract data control away from users, locking them into proprietary cloud ecosystems with opaque data structures and limited portability.

**Task:**  
Design and implement a high-performance, domain-validated local address book that guarantees full data transparency and portability without sacrificing modern UI/UX standards.

**Solution:**  
A layered web application using a Flask/Python backend and a responsive Vanilla JS frontend.  
The system enforces strict domain validation natively (international phone numbers in an E.164-style subset, normalized emails, and bounded dates) and introduces a deliberate *write-everywhere* persistence layer that synchronizes state across JSON, CSV, Pickle, YAML, and SQLite in real time.

**Result:**  
A production-grade local web application that guarantees data integrity, prevents global duplicates, supports complex column-level filtering, and allows seamless data import/export across multiple storage formats.

## 🚀 Key Features

| Feature | Description | Status |
|------|------------|--------|
| **Multi-Format Sync** | Concurrent persistence across `JSON`, `CSV`, `PKL`, `YAML`, and `SQLite`. | 🟢 Active |
| **Strict Domain Validation** | Backend-enforced validation for dates, emails, and international phone formats. | 🟢 Active |
| **Global Deduplication** | Prevents reuse of identical emails or phone numbers across all contacts. | 🟢 Active |
| **Advanced Filtering** | Column-level filtering (OR within columns, AND across columns) with summary chips. | 🟢 Active |
| **Theme System** | CSS-driven Dark/Light mode with state stored in browser `localStorage`. | 🟢 Active |
| **Import / Export** | Drag-and-drop import and configurable export across all supported formats. | 🟢 Active |

## 📂 Architecture Overview

The project follows a strict layered architecture with clear separation of concerns.
cli-bot-web/
├── app.py                            # Application bootstrap (Flask app factory runner)
├── requirements.txt                  # Minimal runtime dependencies
├── data/                             # Synchronized persistence outputs (runtime-only)
│   └── data.(csv|json|pkl|sqlite|yaml)
├── src/
│   ├── domain/                       # Core business logic
│   │   ├── exceptions.py             # Domain-specific validation errors
│   │   └── models.py                 # Phone, Email, Birthday, Tag, Record entities
│   ├── persistence/                  # Storage and serialization layer
│   │   ├── storage.py                # Abstract Storage interface
│   │   ├── json_storage.py
│   │   ├── csv_storage.py
│   │   ├── pkl_storage.py
│   │   ├── yaml_storage.py
│   │   ├── sqlite_storage.py
│   │   └── import_normalizer.py      # Input sanitation and normalization
│   ├── service/                      # Orchestration and global rules
│   │   └── address_book_service.py   # State management, deduplication, syncing
│   └── web/                          # Web API and frontend
│       ├── app.py                    # Flask routes and REST API
│       ├── ux_messages.py            # Centralized UX messaging
│       ├── templates/
│       │   ├── base.html
│       │   └── index.html
│       └── static/
│           ├── css/style.css
│           └── js/app.js

## 🛠 Getting Started

### Prerequisites
- Python 3.10 or higher
- `pip`

### Installation

1. **Clone the repository**
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate

# Windows
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
export FLASK_SECRET_KEY="your-secure-dev-key"
export FLASK_DEBUG=1
python app.py

The server starts at:
http://127.0.0.1:5002

## 💻 Usage Example
	1.	Open the web interface at http://127.0.0.1:5002
	2.	Click Add Contact
	3.	Enter:
	•	Name: John Doe
	•	Phone: +12345678910
	•	Birthday: 12.05.1990
	4.	The system:
	•	validates input at the domain level
	•	normalizes dates to YYYY-MM-DD
	•	persists data to all 5 storage formats simultaneously

## 🧠 Developer Notes
Design Decisions
	•	Fat Domain, Thin Controllers
All validation and invariants are enforced inside domain/models.py.
Web controllers act only as adapters, translating HTTP payloads into domain calls.
	•	Redundant Storage Pattern (Intentional)
Writing to multiple formats on every save is a deliberate design choice to evaluate data portability and exit strategies.
For address books under ~10,000 records, synchronous writes remain acceptable.
	•	Global Deduplication
Contact creation performs linear safeguards across the in-memory dataset to prevent reuse of identical emails or phone numbers before persistence.