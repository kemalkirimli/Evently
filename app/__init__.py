import os

from flask import Flask

from .config import Config
from .db import Database
from .errors import register_error_handlers


def create_app(config=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config)
    if not app.config.get("DATABASE"):
        app.config["DATABASE"] = os.path.join(app.instance_path, "evently.db")
    os.makedirs(app.instance_path, exist_ok=True)

    database = Database(app.config["DATABASE"])
    database.init_schema()
    app.extensions["evently_db"] = database

    register_blueprints(app)
    register_error_handlers(app)
    # Henuz yazilmamis route'lar menude hata vermesin diye
    app.jinja_env.globals["has_endpoint"] = (
        lambda name: name in app.view_functions
    )
    return app


def register_blueprints(app):
    from .routes.auth import bp as auth_bp
    from .routes.events import bp as events_bp
    from .routes.registrations import bp as registrations_bp
    from .routes.dashboard import bp as dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(registrations_bp)
    app.register_blueprint(dashboard_bp)
