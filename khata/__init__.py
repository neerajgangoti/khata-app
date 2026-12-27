"""Application factory: builds and configures the Flask app."""
import logging
import os
import secrets
from pathlib import Path

from flask import Flask, render_template

from .database import Database
from .formatting import inr, inr_short

ROOT = Path(__file__).resolve().parent.parent


def load_secret_key(folder: Path) -> str:
    """Use SECRET_KEY if it is set; otherwise create one and remember it."""
    if key := os.environ.get("SECRET_KEY"):
        return key
    key_file = folder / "secret.key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32), encoding="utf-8")
        key_file.chmod(0o600)
    return key_file.read_text(encoding="utf-8")


def create_app(overrides: dict | None = None) -> Flask:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    data_folder = Path(os.environ.get("KHATA_DATA", ROOT / "data"))
    data_folder.mkdir(parents=True, exist_ok=True)

    app = Flask(__name__)
    app.config.update(
        DATABASE=data_folder / "khata.db",
        TIMEZONE="Asia/Kolkata",
        MAX_CONTENT_LENGTH=1024 * 1024,  # uploads up to 1 MB
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("KHATA_HTTPS") == "1",
    )
    app.config.update(overrides or {})
    app.secret_key = app.config.get("SECRET_KEY") or load_secret_key(data_folder)

    database = Database(app.config["DATABASE"])
    database.create_tables()
    app.extensions["database"] = database

    app.jinja_env.filters["inr"] = inr
    app.jinja_env.filters["inr_short"] = inr_short

    from . import auth, routes

    app.register_blueprint(auth.bp)
    app.register_blueprint(routes.bp)

    @app.after_request
    def add_security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    messages = {
        400: ("That form has expired", "Go back, reload the page and send it again."),
        404: ("This page isn't in the book", "The entry may have been deleted, or the address is wrong."),
        413: ("That file is too large", "Upload a CSV smaller than 1 MB."),
        500: ("Something broke on our side", "Your saved entries are safe. Try again in a minute."),
    }

    def show_error(error):
        code = getattr(error, "code", 500)
        title, advice = messages.get(code, messages[500])
        return render_template("error.html", title=title, advice=advice), code

    for code in messages:
        app.register_error_handler(code, show_error)

    return app
