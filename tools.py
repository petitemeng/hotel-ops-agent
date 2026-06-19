"""
tools.py
The "tools" the AI agent can call. Each function talks to hotel.db
and returns clean, structured results — this is the agent's
connection to "real systems" (here, a mock PMS database).
"""

import sqlite3
from datetime import date


def _connect():
    return sqlite3.connect("hotel.db")


def get_occupancy(target_date: str | None = None) -> dict:
    """
    Returns occupancy stats for a given date (defaults to today).
    Occupied = any booking with status in (checked_in, confirmed)
    that covers this date.
    """
    target_date = target_date or date.today().isoformat()

    conn = _connect()
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM rooms")
    total_rooms = c.fetchone()[0]

    c.execute("""
        SELECT COUNT(DISTINCT room_number) FROM bookings
        WHERE status IN ('checked_in', 'confirmed')
        AND check_in <= ? AND check_out > ?
    """, (target_date, target_date))
    occupied = c.fetchone()[0]

    conn.close()

    return {
        "date": target_date,
        "total_rooms": total_rooms,
        "occupied_rooms": occupied,
        "free_rooms": total_rooms - occupied,
        "occupancy_rate": round(occupied / total_rooms * 100, 1),
    }


def get_free_rooms(target_date: str | None = None) -> list[dict]:
    """Returns a list of rooms that are free on a given date."""
    target_date = target_date or date.today().isoformat()

    conn = _connect()
    c = conn.cursor()

    c.execute("""
        SELECT room_number, room_type, price_per_night FROM rooms
        WHERE room_number NOT IN (
            SELECT room_number FROM bookings
            WHERE status IN ('checked_in', 'confirmed')
            AND check_in <= ? AND check_out > ?
        )
        ORDER BY room_number
    """, (target_date, target_date))

    rows = c.fetchall()
    conn.close()

    return [
        {"room_number": r[0], "room_type": r[1], "price_per_night": r[2]}
        for r in rows
    ]


def get_todays_arrivals_departures(target_date: str | None = None) -> dict:
    """Returns guests arriving and departing on a given date."""
    target_date = target_date or date.today().isoformat()

    conn = _connect()
    c = conn.cursor()

    c.execute("""
        SELECT guest_name, room_number, check_in, check_out, status
        FROM bookings WHERE check_in = ?
    """, (target_date,))
    arrivals = c.fetchall()

    c.execute("""
        SELECT guest_name, room_number, check_in, check_out, status
        FROM bookings WHERE check_out = ?
    """, (target_date,))
    departures = c.fetchall()

    conn.close()

    cols = ["guest_name", "room_number", "check_in", "check_out", "status"]
    return {
        "date": target_date,
        "arrivals": [dict(zip(cols, r)) for r in arrivals],
        "departures": [dict(zip(cols, r)) for r in departures],
    }


def calculate_revenue(start_date: str, end_date: str) -> dict:
    """
    Estimates revenue from bookings that overlap the given date range.
    Very simplified: counts nights * price per booking within range.
    """
    conn = _connect()
    c = conn.cursor()

    c.execute("""
        SELECT b.check_in, b.check_out, r.price_per_night, r.room_number
        FROM bookings b
        JOIN rooms r ON b.room_number = r.room_number
        WHERE b.status IN ('checked_in', 'checked_out', 'confirmed')
        AND b.check_in <= ? AND b.check_out >= ?
    """, (end_date, start_date))

    rows = c.fetchall()
    conn.close()

    total = 0.0
    breakdown = []

    for check_in, check_out, price, room_number in rows:
        ci = max(check_in, start_date)
        co = min(check_out, end_date)
        nights = (date.fromisoformat(co) - date.fromisoformat(ci)).days
        nights = max(nights, 0)
        amount = nights * price
        total += amount
        if nights > 0:
            breakdown.append({
                "room_number": room_number,
                "nights": nights,
                "price_per_night": price,
                "subtotal": amount,
            })

    return {
        "start_date": start_date,
        "end_date": end_date,
        "total_revenue": round(total, 2),
        "breakdown": breakdown,
    }


# Tool registry: maps tool names -> functions + JSON schema for the LLM
TOOLS = {
    "get_occupancy": {
        "function": get_occupancy,
        "description": "Get occupancy stats (free/occupied rooms, occupancy rate) for a given date. Defaults to today if no date given.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_date": {"type": "string", "description": "Date in YYYY-MM-DD format. Optional."}
            },
        },
    },
    "get_free_rooms": {
        "function": get_free_rooms,
        "description": "List all rooms that are free (not booked) on a given date. Defaults to today.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_date": {"type": "string", "description": "Date in YYYY-MM-DD format. Optional."}
            },
        },
    },
    "get_todays_arrivals_departures": {
        "function": get_todays_arrivals_departures,
        "description": "Get the list of guests arriving and departing on a given date. Defaults to today.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_date": {"type": "string", "description": "Date in YYYY-MM-DD format. Optional."}
            },
        },
    },
    "calculate_revenue": {
        "function": calculate_revenue,
        "description": "Calculate estimated revenue from bookings between a start and end date.",
        "parameters": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
            },
            "required": ["start_date", "end_date"],
        },
    },
}
