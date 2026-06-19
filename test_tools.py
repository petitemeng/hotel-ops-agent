"""
test_tools.py
Quick sanity checks for the hotel database tools — no OpenAI key needed.
Run after setup_db.py to verify everything works:

    python setup_db.py
    python test_tools.py
"""

from tools import (
    get_occupancy,
    get_free_rooms,
    get_todays_arrivals_departures,
    calculate_revenue,
)
from datetime import date, timedelta


def main():
    today = date.today().isoformat()
    in_3_days = (date.today() + timedelta(days=3)).isoformat()

    print("=== Occupancy today ===")
    print(get_occupancy())

    print("\n=== Free rooms today ===")
    for room in get_free_rooms():
        print(room)

    print("\n=== Arrivals & departures today ===")
    print(get_todays_arrivals_departures())

    print("\n=== Revenue (today -> +3 days) ===")
    print(calculate_revenue(today, in_3_days))


if __name__ == "__main__":
    main()
