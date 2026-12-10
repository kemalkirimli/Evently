from app.models import Event
from app.repositories.base import BaseRepository, to_db
from datetime import date as date_cls


_SELECT = (
    "SELECT e.*, COUNT(r.registration_id) AS registration_count "
    "FROM events e "
    "LEFT JOIN registrations r ON r.event_id = e.event_id "
)
_GROUP = "GROUP BY e.event_id "


class EventRepository(BaseRepository):
    model = Event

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

    def insert(self, title, description, category, date, location,
               capacity, organizer_id, status="ACTIVE", conn=None):
        result = self._execute(
            "INSERT INTO events (title, description, category, date, "
            "location, capacity, status, organizer_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (title, description, to_db(category), date, location,
             capacity, to_db(status), organizer_id),
            conn=conn, fetch="write")
        return result.lastrowid

    def update(self, event_id, title, description, category, date,
               location, capacity, conn=None):
        result = self._execute(
            "UPDATE events SET title = ?, description = ?, category = ?, "
            "date = ?, location = ?, capacity = ? WHERE event_id = ?",
            (title, description, to_db(category), date, location,
             capacity, event_id),
            conn=conn, fetch="write")
        return result.rowcount > 0

    def set_status(self, event_id, status, conn=None):
        result = self._execute(
            "UPDATE events SET status = ? WHERE event_id = ?",
            (to_db(status), event_id), conn=conn, fetch="write")
        return result.rowcount > 0
