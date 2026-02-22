import os
import tempfile
import logging
from flask import Flask, render_template, request, jsonify, send_file
from src.persistence.json_storage import JSONStorage
from src.persistence.csv_storage import CSVStorage
from src.persistence.pkl_storage import PickleStorage
from src.persistence.yaml_storage import YAMLStorage
from src.persistence.sqlite_storage import SQLiteStorage
from src.service.address_book_service import AddressBookService
from src.domain.exceptions import DomainValidationError

# Configure standard logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_backend(format_str: str, filepath: str):
    if format_str == "csv":
        return CSVStorage(filepath)
    elif format_str == "pkl":
        return PickleStorage(filepath)
    elif format_str == "yaml" or format_str == "yml":
        return YAMLStorage(filepath)
    elif format_str == "sqlite":
        return SQLiteStorage(filepath)
    else:
        return JSONStorage(filepath)

def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "super-secret-default-key")
    
    # Ensure data directory exists
    os.makedirs("data", exist_ok=True)
    
    service = AddressBookService()

    import src.web.ux_messages as ux

    @app.route("/")
    def index():
        messages = {
            "email": ux.EMAIL_ERRORS,
            "phone": ux.PHONE_ERRORS,
            "birthday": ux.BIRTHDAY_ERRORS,
            "language": ux.LANGUAGE_ERRORS,
            "success": ux.GENERAL_SUCCESS,
            "error": ux.GENERAL_ERROR,
        }
        return render_template("index.html", ux_messages=messages)

    @app.route("/api/contacts", methods=["GET"])
    def get_contacts():
        q = request.args.get("q", "").strip()
        sort_by = request.args.get("sort", "").strip()
        desc = request.args.get("desc", "false").lower() == "true"
        
        if q:
            records = service.search_records(q, sort_by, desc)
        elif sort_by:
            records = service.sort_records(sort_by, desc)
        else:
            records = service.get_all_records()
            
        return jsonify(records)

    @app.route("/api/contacts", methods=["POST"])
    def add_contact():
        data = request.json
        name = data.get("name", "")
        try:
            record = service.add_record(name)
            return jsonify({"status": "success", "record": record}), 201
        except (ValueError, DomainValidationError) as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @app.route("/api/contacts/<name>", methods=["PUT"])
    def update_contact(name):
        data = request.json
        try:
            service.update_record(
                old_name=name,
                new_name=data.get("name", name),
                phones=data.get("phones", []),
                emails=data.get("emails", []),
                birthday=data.get("birthday", ""),
                tags=data.get("tags", []),
                notes=data.get("notes", [])
            )
            return jsonify({"status": "success"}), 200
        except (ValueError, DomainValidationError) as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @app.route("/api/contacts/<name>", methods=["DELETE"])
    def delete_contact(name):
        try:
            service.delete_record(name)
            return jsonify({"status": "success"}), 200
        except (ValueError, DomainValidationError) as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @app.route("/api/import", methods=["POST"])
    def api_import():
        if 'file' not in request.files:
            logger.warning("Import failed: No file parameter in request")
            return jsonify({"status": "error", "message": "No file uploaded", "details": "The 'file' field is missing from the form data"}), 400
            
        file = request.files['file']
        if not file or file.filename == '':
            logger.warning("Import failed: Empty filename received")
            return jsonify({"status": "error", "message": "No file selected", "details": "The uploaded file has no name"}), 400
            
        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        # Needs to match parser types strictly
        format_map = {
            'json': 'json',
            'csv': 'csv',
            'pkl': 'pkl',
            'yaml': 'yaml',
            'yml': 'yaml',
            'sqlite': 'sqlite'
        }
        
        if ext not in format_map:
            logger.warning(f"Import failed: Unsupported extension '{ext}'")
            return jsonify({"status": "error", "message": f"Unsupported file format: {ext}", "details": f"Allowed extensions: {', '.join(format_map.keys())}"}), 400
            
        fmt = format_map[ext]
        logger.info(f"Starting import for format '{fmt}' from file '{file.filename}'")
        
        # Save the file to a secure temporary location using tempfile
        temp_fd, temp_path = tempfile.mkstemp(suffix=f".{ext}")
        os.close(temp_fd) # Close the file descriptor so we can open it safely elsewhere
        
        try:
            file.save(temp_path)
            backend = get_backend(fmt, temp_path)
            stats = service.import_data(backend)
            
            logger.info(f"Import successful: {stats['imported']} imported, {stats['merged']} merged, {stats['skipped']} skipped")
            return jsonify({
                "status": "success",
                "format": fmt,
                "imported": stats["imported"],
                "merged": stats["merged"],
                "skipped": stats["skipped"],
                "warnings": stats.get("warnings", []),
            }), 200
            
        except Exception as e:
            # We hit a backend parsing error or unhandled bug
            logger.error(f"Import process failed: {str(e)}")
            return jsonify({
                "status": "error", 
                "message": "Failed to parse imported file.", 
                "details": "Ensure the file matches the standard Address Book schema and is not corrupted."
            }), 400
            
        finally:
            # Guaranteed cleanup
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                    logger.debug(f"Cleaned up temporary file: {temp_path}")
                except Exception as cleanup_err:
                    logger.error(f"Failed to clean up temporary file {temp_path}: {str(cleanup_err)}")

    @app.route("/api/export", methods=["GET"])
    def api_export():
        fmt = request.args.get("format", "json")
        
        # Export always comes directly from the master tracked live instances in /data
        export_path_map = {
            "json": "data/data.json",
            "csv": "data/data.csv",
            "pkl": "data/data.pkl",
            "yaml": "data/data.yaml",
            "sqlite": "data/data.sqlite"
        }
        
        if fmt not in export_path_map:
            return jsonify({"status": "error", "message": "Invalid format requested"}), 400
            
        filepath = export_path_map[fmt]
        
        # Phase 2 Guarantee: Ensure file exists before browser transport
        service._save_all()
        
        if os.path.exists(filepath):
            as_attachment = True
            return send_file(os.path.abspath(filepath), as_attachment=as_attachment)
        else:
            return jsonify({"status": "error", "message": f"Export file not found for {fmt}"}), 404

    return app
