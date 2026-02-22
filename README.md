# Address Book App

A clean, modern, single-page Address Book application designed for personal productivity and professional portfolios. 

## Overview
This application allows you to manage personal contacts seamlessly. It features a complete Vanilla HTML/CSS/JS frontend (no heavyweight frameworks) communicating with a hardened Python Flask API backend. 

Key architectural components:
- **Clean Architecture**: Domain models, Service coordination, and Persistence logic are perfectly abstracted. 
- **Real-Time Input Validation**: Every keystroke validates against RFC-standard rules for International Phone numbers, Emails, and valid Birthdays before hitting the backend.
- **Micro-Interactions & UX**: A beautiful Slate/Indigo styling palette with slide-in Toast notifications and zero-blocking error alerts.

## Installation

### Prerequisites
- Python 3.8+
- Git

### Quickstart
1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/address-book.git
   cd address-book
   ```

2. Create and activate a Virtual Environment (Recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: `.venv\Scripts\activate`
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the project from the root directory:
   ```bash
   python app.py
   ```

5. Open your browser to `http://127.0.0.1:5000/`.

## Data Storage & Parity
The application guarantees your data persists flawlessly by simultaneously streaming all actions (Create, Read, Update, Delete) to **five** synced formats locally inside an auto-generated `data/` directory:

1. `data.json`
2. `data.csv`
3. `data.pkl` (Pickle)
4. `data.yaml`
5. `data.sqlite`

## Reliable Import / Export
- **Export**: Instantly download your current Address Book state as a generated JSON, CSV, PKL, YAML, or raw SQLite database file directly from your interface.
- **Import via Drag-and-Drop**: Safely drop an existing data file directly onto the interface. Contacts are organically merged, automatically appended, and instantly re-synced to all 5 backend storage instances with absolute data safety.

## Keyboard Shortcuts
- `Ctrl + K`: Automatically jump to the real-time search bar.
- `Escape`: Quickly close out of active Edit or Import Modals safely.
