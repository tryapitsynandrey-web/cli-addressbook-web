import os
import re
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
from src.persistence.import_normalizer import normalize_date

# Configure standard logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_backend(format_str: str, filepath: str):
    if format_str == "csv":
        return CSVStorage(filepath)
    if format_str == "pkl":
        return PickleStorage(filepath)
    if format_str in ("yaml", "yml"):
        return YAMLStorage(filepath)
    if format_str == "sqlite":
        return SQLiteStorage(filepath)
    return JSONStorage(filepath)


def create_app():
    app = Flask(__name__)

    # ✅ Safer secret key default (dev-safe, prod should use env var)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)

    # ✅ Protect from huge uploads (adjust if needed)
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5MB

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
        # ✅ Robust JSON parsing
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()

        try:
            record = service.add_record(name)
            return jsonify({"status": "success", "record": record}), 201
        except (ValueError, DomainValidationError) as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @app.route("/api/contacts/<name>", methods=["PUT"])
    def update_contact(name):
        # ✅ Robust JSON parsing
        data = request.get_json(silent=True) or {}

        raw_bday = (data.get("birthday") or "").strip()
        normalized_bday = normalize_date(raw_bday) if raw_bday else ""

        try:
            service.update_record(
                old_name=name,
                new_name=(data.get("name") or name).strip(),
                phones=data.get("phones", []) or [],
                emails=data.get("emails", []) or [],
                birthday=normalized_bday,
                tags=data.get("tags", []) or [],
                notes=data.get("notes", []) or [],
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
        if "file" not in request.files:
            logger.warning("Import failed: No file parameter in request")
            return jsonify({
                "status": "error",
                "message": "No file uploaded",
                "details": "The 'file' field is missing from the form data"
            }), 400

        file = request.files["file"]
        if not file or file.filename == "":
            logger.warning("Import failed: Empty filename received")
            return jsonify({
                "status": "error",
                "message": "No file selected",
                "details": "The uploaded file has no name"
            }), 400

        ext = file.filename.rsplit(".", 1)[1].lower() if "." in file.filename else ""

        format_map = {
            "json": "json",
            "csv": "csv",
            "pkl": "pkl",
            "yaml": "yaml",
            "yml": "yaml",
            "sqlite": "sqlite",
        }

        if ext not in format_map:
            logger.warning("Import failed: Unsupported extension '%s'", ext)
            return jsonify({
                "status": "error",
                "message": f"Unsupported file format: {ext}",
                "details": f"Allowed extensions: {', '.join(format_map.keys())}"
            }), 400

        fmt = format_map[ext]
        logger.info("Starting import for format '%s' from file '%s'", fmt, file.filename)

        temp_fd, temp_path = tempfile.mkstemp(suffix=f".{ext}")
        os.close(temp_fd)

        try:
            file.save(temp_path)
            backend = get_backend(fmt, temp_path)
            stats = service.import_data(backend)

            logger.info(
                "Import successful: %s imported, %s merged, %s skipped",
                stats.get("imported"), stats.get("merged"), stats.get("skipped")
            )
            return jsonify({
                "status": "success",
                "format": fmt,
                "imported": stats["imported"],
                "merged": stats["merged"],
                "skipped": stats["skipped"],
                "warnings": stats.get("warnings", []),
            }), 200

        except Exception:
            # ✅ Keep client message generic, but log full traceback
            logger.exception("Import process failed")
            return jsonify({
                "status": "error",
                "message": "Failed to parse imported file.",
                "details": "Ensure the file matches the standard Address Book schema and is not corrupted."
            }), 400

        finally:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                    logger.debug("Cleaned up temporary file: %s", temp_path)
                except Exception:
                    logger.exception("Failed to clean up temporary file: %s", temp_path)

    @app.route("/api/export", methods=["GET"])
    def api_export():
        fmt = request.args.get("format", "json").strip().lower()
        user = request.args.get("user", "data")

        export_path_map = {
            "json": "data/data.json",
            "csv": "data/data.csv",
            "pkl": "data/data.pkl",
            "yaml": "data/data.yaml",
            "sqlite": "data/data.sqlite",
        }

        if fmt not in export_path_map:
            return jsonify({"status": "error", "message": "Invalid format requested"}), 400

        filepath = export_path_map[fmt]

        # Intentional: ensure latest sync before exporting
        service._save_all()

        if not os.path.exists(filepath):
            return jsonify({"status": "error", "message": f"Export file not found for {fmt}"}), 404

        safe_user = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(user))[:50]
        filename = f"{safe_user}_addressbook.{fmt}"

        return send_file(
            os.path.abspath(filepath),
            as_attachment=True,
            download_name=filename
        )

    return app