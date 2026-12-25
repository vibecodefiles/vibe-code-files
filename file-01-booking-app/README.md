# Booking app
A small booking app that cannot be double-booked.

    python -m venv .venv        # then activate it
    pip install -r requirements.txt
    python app.py               # open http://127.0.0.1:5000
    python rush.py              # 100 bookings at once, first and fixed version
    pytest

Set ADMIN_PASSWORD before you start the app to use the /admin page. Set SAFE=0 (with a new database file) to run the first version, which can be double-booked. This is a learning project.
