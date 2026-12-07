CREATE TABLE IF NOT EXISTS User(
user_id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT NOT NULL,
email TEXT NOT NULL UNIQUE,
password_hash TEXT NOT NULL,
role TEXT NOT NULL CHECK(role in ('student', 'organizer'))
);

CREATE TABLE IF NOT EXISTS Event(
event_id INTEGER PRIMARY KEY AUTOINCREMENT,
title TEXT NOT NULL,
description TEXT,
date TEXT NOT NULL,
location TEXT,
organizer_id INT NOT NULL,
capacity INT NOT NULL CHECK(capacity>=1) ,
category TEXT NOT NULL CHECK(category IN ('Academic','Career','Social','Sports','Arts_Culture','Technology')),
status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','cancelled')),    
FOREIGN KEY (organizer_id) REFERENCES User(user_id)
);

CREATE TABLE IF NOT EXISTS Registration(
registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INT NOT NULL,
event_id INT NOT NULL,
registration_time TEXT DEFAULT CURRENT_TIMESTAMP,
UNIQUE(user_id,event_id),
FOREIGN KEY (user_id) REFERENCES User(user_id),
FOREIGN KEY (event_id) REFERENCES Event(event_id)
);