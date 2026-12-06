import os

from flask import Flask

from .config import Config


def create_app(config=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config)
    if not app.config.get("DATABASE"):
        app.config["DATABASE"] = os.path.join(app.instance_path, "evently.db")
    os.makedirs(app.instance_path, exist_ok=True)

    register_blueprints(app)
    register_error_handlers(app)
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


def register_error_handlers(app):
    # Yunus: errors.py hazir olunca EventlyError handler buraya baglanir.
    pass
