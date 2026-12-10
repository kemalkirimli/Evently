from datetime import date, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

from app.db import Database
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository

DB_PATH = Path(__file__).parent / "instance" / "evently.db"
DEMO_PASSWORD = "demo12345"  # en az 8 karakter (SRS 4.2)

ORGANIZERS = [
    ("Tayfun Keser", "t_keser@ornek.edu.tr"),
    ("Mehmet Aydın", "mehmet_a@ornek.edu.tr"),
]

STUDENTS = [
    ("Ayse Yilmaz", "ayse_y@ornek.edu.tr"),
    ("Can Ozturk", "can_ozturk@ornek.edu.tr"),
    ("Elif Sahin", "elif_sahin@ornek.edu.tr"),
]

EVENTS = [
    ("Python Workshop", "Temel Python egitimi", "ACADEMIC",
     5, "18:00", "Muhendislik A101", 30, 0),
    ("Kariyer Gunu", "Sirketlerle tanisma", "CAREER",
     7, "10:00", "Kongre Merkezi", 100, 0),
    ("Bahar Senligi", "Muzik ve eglence", "SOCIAL",
     10, "17:00", "Ana Kampus Bahcesi", 200, 1),
    ("Futbol Turnuvasi", "Fakülteler arasi turnuva", "SPORTS",
     12, "15:00", "Spor Salonu", 40, 1),
    ("Fotograf Sergisi", "Ogrenci fotograflari", "ARTS_CULTURE",
     14, "11:00", "Sanat Galerisi", 60, 1),
    ("Yapay Zeka Semineri", "Guncel YZ uygulamalari", "TECHNOLOGY",
     16, "14:00", "Konferans Salonu", 80, 0),
    ("Girisimcilik Paneli", "Kurucularla soylesi", "CAREER",
     18, "16:00", "Isletme B12", 50, 0),
    ("Satranc Turnuvasi", "Kucuk kontenjanli turnuva", "SOCIAL",
     20, "13:00", "Ogrenci Kulubu", 2, 1)
]


def reset_database():
    if DB_PATH.exists():
        DB_PATH.unlink()


def seed():
    reset_database()
    db = Database(DB_PATH)
    db.init_schema()
    users = UserRepository(db)
    events = EventRepository(db)

    password_hash = generate_password_hash(DEMO_PASSWORD)

    organızer_ids = []

    for name, email in ORGANIZERS:
        organızer_ids.append(
            users.insert(name, email, password_hash, "ORGANIZER"))

    for name, email in STUDENTS:
        users.insert(name, email, password_hash, "STUDENT")

    for (title, description, category, days,
         hour, location, capacity, organizer_index) in EVENTS:
        day = (date.today() + timedelta(days=days)).isoformat()
        events.insert(title, description, category, f"{day} {hour}",
                      location, capacity, organızer_ids[organizer_index])


if __name__ == "__main__":
    seed()
    print("Seed tamamlandı.")
