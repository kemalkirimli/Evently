from datetime import date as date_cls, datetime

from app.models import Event
from app.repositories.base import BaseRepository, to_db


_SELECT = (
    "SELECT e.*, COUNT(r.registration_id) AS registration_count, "
    "u.name AS organizer_name "
    "FROM events e "
    "JOIN users u ON u.user_id = e.organizer_id "
    "LEFT JOIN registrations r ON r.event_id = e.event_id "
)
_GROUP = "GROUP BY e.event_id "


class EventRepository(BaseRepository):
    model = Event

    def complete_past_events(self, conn=None):
        """Persist ACTIVE events whose scheduled date and time have passed."""
        now = datetime.now()
        today = now.date().isoformat()
        timestamp = now.isoformat(sep=" ", timespec="seconds")
        result = self._execute(
            "UPDATE events SET status = 'COMPLETED' "
            "WHERE status = 'ACTIVE' AND ("
            "(length(date) = 10 AND date <= ?) OR "
            "(length(date) > 10 AND date < ?))",
            (today, timestamp),
            conn=conn,
            fetch="write",
        )
        return result.rowcount

    def find_by_id(self, event_id, conn=None):
        row = self._execute(
            _SELECT + "WHERE e.event_id = ? " + _GROUP,
            (event_id,), conn=conn, fetch="one")
        return self._row_to_model(row)

    def search(self, keyword=None, category=None, date=None, conn=None):
        # SQL'e sadece sabit parçalar eklenir, kullanıcı girdisi
        # her zaman ? ile parametre olarak geçer.
        conditions = ["e.status = 'ACTIVE'", "e.date>=?"]
        params = [date_cls.today().isoformat()]
        if keyword:
            conditions.append("(e.title LIKE ? OR e.description LIKE ?)")
            like = "%" + keyword + "%"
            params.extend([like, like])
        if category:
            conditions.append("e.category = ?")
            params.append(to_db(category))
        if date:
            conditions.append("substr(e.date, 1, 10) = ?")
            params.append(date)
        sql = (_SELECT + "WHERE " + " AND ".join(conditions) + " "
               + _GROUP + "ORDER BY e.date")
        rows = self._execute(sql, tuple(params), conn=conn)
        return [self._row_to_model(row) for row in rows]

    def find_by_organizer(self, organizer_id, conn=None):
        rows = self._execute(
            _SELECT + "WHERE e.organizer_id = ? " + _GROUP
            + "ORDER BY e.date",
            (organizer_id,), conn=conn)
        return [self._row_to_model(row) for row in rows]

    def insert(self, event, conn=None):
        result = self._execute(
            "INSERT INTO events (title, description, category, date, "
            "location, capacity, status, organizer_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (event.title, event.description, to_db(event.category),
             event.date, event.location,
             event.capacity, to_db(event.status), event.organizer_id),
            conn=conn, fetch="write")
        return result.lastrowid

    def update(self, event, conn=None):
        result = self._execute(
            "UPDATE events SET title = ?, description = ?, category = ?, "
            "date = ?, location = ?, capacity = ? WHERE event_id = ?",
            (event.title, event.description, to_db(event.category),
             event.date, event.location, event.capacity, event.event_id),
            conn=conn, fetch="write")
        return result.rowcount > 0

    def set_status(self, event_id, status, conn=None):
        result = self._execute(
            "UPDATE events SET status = ? WHERE event_id = ?",
            (to_db(status), event_id), conn=conn, fetch="write")
        return result.rowcount > 0
