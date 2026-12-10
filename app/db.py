import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Database:
    def __init__(self, path="instance/evently.db"):
        self.path = path
        klasor = os.path.dirname(path)
        if klasor:
            os.makedirs(klasor, exist_ok=True)

    def get_connection(self):
        conn = sqlite3.connect(self.path, isolation_level=None)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def transaction(self):
        conn = self.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def init_schema(self):
        schema_yolu = Path(__file__).parent / "schema.sql"
        sql = schema_yolu.read_text(encoding="utf-8")
        conn = self.get_connection()
        try:
            conn.executescript(sql)
        finally:
            conn.close()

    def close(self):
        pass
