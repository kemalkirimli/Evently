from app.models import User
from app.repositories.base import BaseRepository, to_db


class UserRepository(BaseRepository):
    model = User

    def find_by_id(self, user_id, conn=None):
        row = self._execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,), conn=conn, fetch="one")
        return self._row_to_model(row)

    def find_by_email(self, email, conn=None):
        row = self._execute(
            "SELECT * FROM users WHERE email = ?",
            (email,), conn=conn, fetch="one")
        return self._row_to_model(row)

    def insert(self, name, email, password_hash, role, conn=None):
        result = self._execute(
            "INSERT INTO users (name, email, password_hash, role) "
            "VALUES (?, ?, ?, ?)",
            (name, email, password_hash, to_db(role)),
            conn=conn, fetch="write")
        return result.lastrowid
