from collections import namedtuple
from enum import Enum

WriteResult = namedtuple("WriteResult", "lastrowid rowcount")


def to_db(value):
    """Enum ise değerini (metin) döndürür, değilse olduğu gibi bırakır."""
    return value.value if isinstance(value, Enum) else value


class BaseRepository:
    model = None

    def __init__(self, db):
        self.db = db

    def _execute(self, sql, params=(), conn=None, fetch="all"):
        # conn verilirse (servisin transaction'ı) onu kullanır.
        if conn is not None:
            return self._run(conn, sql, params, fetch)
        if fetch == "write":
            with self.db.transaction() as tx_conn:
                return self._run(tx_conn, sql, params, fetch)
        own_conn = self.db.get_connection()
        try:
            return self._run(own_conn, sql, params, fetch)
        finally:
            own_conn.close()

    @staticmethod
    def _run(conn, sql, params, fetch):
        cur = conn.execute(sql, params)
        if fetch == "all":
            return cur.fetchall()
        if fetch == "one":
            return cur.fetchone()
        return WriteResult(cur.lastrowid, cur.rowcount)

    def _row_to_model(self, row):
        if row is None:
            return None
        return self.model.from_row(row)
