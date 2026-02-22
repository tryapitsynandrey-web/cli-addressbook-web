# Address Book

A clean, minimal, and professional Address Book application designed for personal use.

## Overview
This application allows you to manage your personal contacts effectively. It provides a clean, single-page browser-based interface to add, view, edit, and delete contacts. Each contact can maintain multiple phone numbers, email addresses, a birthday, tags, and notes.

## Installation

### Prerequisites
- Python 3.8 or higher
- Git (optional, for cloning the repository)

### Steps
1. Clone the repository or download the source code:
   ```bash
   git clone https://github.com/yourusername/address-book.git
   cd address-book
   ```

2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## How to Run
The application is run as a lightweight local web server. The browser is the only user interface.

To start the application, run:
```bash
python app.py
```

Once running, the application will provide a URL (usually `http://127.0.0.1:5000/`). Open this URL in any modern web browser to access your Address Book.

## Data Storage
The application persists your contact data locally in the `data/` directory. By default, it stores all data in a plain-text file named `data.json`.

Because the storage layer is decoupled, the application also natively supports loading and saving your data in CSV (`data.csv`) and Python Pickle (`data.pkl`) formats when using the Import and Export capabilities.

## Import and Export
You can seamlessly backup and restore your contacts using the Import and Export buttons on the interface.

- **Export**: Downloads a file in JSON, CSV, or Pickle format directly to your computer.
- **Import**: Reads from a `data/data.json`, `data/data.csv`, or `data/data.pkl` file in the project folder and merges any new contacts into your current Address Book incrementally.

## Known Limitations
- **Single-User Local App**: This application is designed to be run locally by a single user. It does not contain user authentication or robust concurrency protections for multiple simultaneous users.
- **No Cloud Sync**: Data is stored strictly on your local disk. If you wish to back up your data, you must manually export your contacts to a secure location.
