import pytest

from app import create_app
from app.config import TestConfig


@pytest.fixture
def app(tmp_path):
    class Cfg(TestConfig):
        DATABASE = str(tmp_path / "test.db")

    return create_app(Cfg)


@pytest.fixture
def client(app):
    return app.test_client()
