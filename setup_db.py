"""
setup_db.py
Creates a small SQLite database with fake hotel data:
- rooms (room number, type, price)
- bookings (guest, room, check-in/out dates, status)

Run this once to create hotel.db
"""

import sqlite3
from datetime import date, timedelta

conn = sqlite3.connect("hotel.db")
c = conn.cursor()

# --- Tables ---
c.execute("""
CREATE TABLE IF NOT EXISTS rooms (
    room_number INTEGER PRIMARY KEY,
    room_type TEXT NOT NULL,
    price_per_night REAL NOT NULL
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_name TEXT NOT NULL,
    room_number INTEGER NOT NULL,
    check_in DATE NOT NULL,
    check_out DATE NOT NULL,
    status TEXT NOT NULL,  -- 'confirmed', 'checked_in', 'checked_out', 'cancelled'
    FOREIGN KEY (room_number) REFERENCES rooms (room_number)
)
""")

# --- Seed rooms ---
rooms = [
    (101, "Single", 80),
    (102, "Single", 80),
    (103, "Double", 110),
    (104, "Double", 110),
    (105, "Double", 110),
    (201, "Suite", 180),
    (202, "Suite", 180),
    (203, "Family", 150),
    (204, "Family", 150),
    (301, "Deluxe", 220),
]

c.executemany("INSERT OR IGNORE INTO rooms VALUES (?, ?, ?)", rooms)

# --- Seed bookings (relative to today, so the demo always feels "live") ---
today = date.today()

def d(offset):
    return (today + timedelta(days=offset)).isoformat()

bookings = [
    ("Alice Murphy",  103, d(-1), d(2),  "checked_in"),
    ("Brian O'Connor",201, d(0),  d(3),  "checked_in"),
    ("Chen Wei",      105, d(0),  d(1),  "checked_in"),
    ("Dana Kowalski", 202, d(1),  d(4),  "confirmed"),
    ("Evelyn Smith",  101, d(-3), d(-1), "checked_out"),
    ("Farid Hassan",  301, d(2),  d(5),  "confirmed"),
    ("Grace Liu",     104, d(0),  d(2),  "checked_in"),
    ("Helen Byrne",   203, d(-2), d(0),  "checked_out"),
    ("Ian Walsh",     102, d(3),  d(6),  "confirmed"),
    ("Jana Novak",    204, d(0),  d(1),  "checked_in"),
]

c.executemany("""
INSERT INTO bookings (guest_name, room_number, check_in, check_out, status)
VALUES (?, ?, ?, ?, ?)
""", bookings)

conn.commit()
conn.close()

print("hotel.db created with sample rooms and bookings.")
