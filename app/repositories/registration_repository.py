from app.models import Event, Registration
from app.repositories.base import BaseRepository


class RegistrationRepository(BaseRepository):
    model = Registration

    def exists(self, user_id, event_id, conn=None):
        row = self._execute(
            "SELECT 1 FROM registrations WHERE user_id = ? AND event_id = ?",
            (user_id, event_id), conn=conn, fetch="one")
        return row is not None

    def count_by_event(self, event_id, conn=None):
        row = self._execute(
            "SELECT COUNT(*) AS total FROM registrations WHERE event_id = ?",
            (event_id,), conn=conn, fetch="one")
        return row["total"]

    def insert(self, user_id, event_id, ts=None, conn=None):
        if ts is None:
            sql = "INSERT INTO registrations (user_id, event_id) VALUES (?, ?)"
            params = (user_id, event_id)
        else:
            sql = ("INSERT INTO registrations "
                   "(user_id, event_id, registration_time) VALUES (?, ?, ?)")
            params = (user_id, event_id, ts)
        result = self._execute(sql, params, conn=conn, fetch="write")
        return result.lastrowid

    def find_by_id(self, registration_id, conn=None):
        row = self._execute(
            "SELECT * FROM registrations WHERE registration_id = ?",
            (registration_id,), conn=conn, fetch="one")
        return self._row_to_model(row)

    def delete(self, registration_id, conn=None):
        result = self._execute(
            "DELETE FROM registrations WHERE registration_id = ?",
            (registration_id,), conn=conn, fetch="write")
        return result.rowcount > 0

    def find_by_student(self, user_id, conn=None):
        rows = self._execute(
            "SELECT e.*, r.registration_id, "
            "(SELECT COUNT(*) FROM registrations c "
            "WHERE c.event_id = e.event_id) AS registration_count "
            "FROM registrations r JOIN events e ON e.event_id = r.event_id "
            "WHERE r.user_id = ? ORDER BY e.date",
            (user_id,), conn=conn)
        return [Event.from_row(row) for row in rows]

    def find_participants(self, event_id, conn=None):
        rows = self._execute(
            "SELECT u.user_id, u.name, u.email, r.registration_time "
            "FROM registrations r JOIN users u ON u.user_id = r.user_id "
            "WHERE r.event_id = ? ORDER BY r.registration_time",
            (event_id,), conn=conn)
        return [dict(row) for row in rows]
