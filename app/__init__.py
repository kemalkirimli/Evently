import os
import secrets
from pathlib import Path

from flask import Flask
from flask_wtf import CSRFProtect

from .config import Config
from .db import Database
from .errors import register_error_handlers


def create_app(config=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config)
    if not app.config.get("DATABASE"):
        app.config["DATABASE"] = os.path.join(app.instance_path, "evently.db")
    os.makedirs(app.instance_path, exist_ok=True)
    if not app.config["SECRET_KEY"]:
        app.config["SECRET_KEY"] = load_secret_key(app.instance_path)
    CSRFProtect(app)

    database = Database(app.config["DATABASE"])
    database.init_schema()
    app.extensions["evently_db"] = database

    register_blueprints(app)
    register_error_handlers(app)
    return app


def load_secret_key(instance_path):
    """Return this installation's own key, creating it on first use."""
    key_file = Path(instance_path) / "secret_key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32), encoding="utf-8")
    return key_file.read_text(encoding="utf-8")


def register_blueprints(app):
    from .routes.auth import bp as auth_bp
    from .routes.events import bp as events_bp
    from .routes.registrations import bp as registrations_bp
    from .routes.dashboard import bp as dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(registrations_bp)
    app.register_blueprint(dashboard_bp)
