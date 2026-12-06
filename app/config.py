import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-change-me")
    DATABASE = None  # create_app sets this to instance/evently.db
    TESTING = False


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test"
