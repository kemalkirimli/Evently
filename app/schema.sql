CREATE TABLE IF NOT EXISTS users(
user_id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT NOT NULL,
email TEXT NOT NULL UNIQUE,
password_hash TEXT NOT NULL,
role TEXT NOT NULL CHECK(role in ('STUDENT', 'ORGANIZER ')),
created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS events(
event_id INTEGER PRIMARY KEY AUTOINCREMENT,
title TEXT NOT NULL,
description TEXT,
date TEXT NOT NULL,
location TEXT,
organizer_id INT NOT NULL,
capacity INT NOT NULL CHECK(capacity>=1) ,
category TEXT NOT NULL CHECK(category IN ('Academic','Career','Social','Sports','Arts_Culture','Technology')),
status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE','CANCELED','COMPLETED')),    
FOREIGN KEY (organizer_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS registrations(
registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INT NOT NULL,
event_id INT NOT NULL,
registration_time TEXT DEFAULT CURRENT_TIMESTAMP,
UNIQUE(user_id,event_id),
FOREIGN KEY (user_id) REFERENCES users(user_id),
FOREIGN KEY (event_id) REFERENCES events(event_id)
);