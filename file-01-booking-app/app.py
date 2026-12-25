"""A small booking app. SAFE=0 runs the first version, which can be double-booked."""
import os
import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta
from hmac import compare_digest

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

TIMES = ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00"]
DAYS_AHEAD = 14
SCHEMA = """CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY, day TEXT NOT NULL, time TEXT NOT NULL, name TEXT NOT NULL, email TEXT NOT NULL,
    code TEXT NOT NULL UNIQUE, cancelled INTEGER NOT NULL DEFAULT 0)"""
# The database itself refuses a second active booking for the same slot.
ONE_PER_SLOT = "CREATE UNIQUE INDEX IF NOT EXISTS one_per_slot ON bookings (day, time) WHERE cancelled = 0"


def create_app(database="bookings.db", safe=True, today=date.today):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32), SESSION_COOKIE_SAMESITE="Lax",
                      MAX_CONTENT_LENGTH=16 * 1024)
    with sqlite3.connect(database) as setup:
        setup.execute("PRAGMA journal_mode=WAL")
        setup.execute(SCHEMA)
        if safe:
            setup.execute(ONE_PER_SLOT)
    setup.close()

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(database, timeout=10)
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close(_):
        if "db" in g:
            g.db.close()

    def open_days():
        days = (today() + timedelta(days=n) for n in range(1, DAYS_AHEAD + 1))
        return [d for d in days if d.weekday() < 5]

    def check_form(form):
        name, email = form.get("name", "").strip(), form.get("email", "").strip()
        day, time = form.get("day", ""), form.get("time", "")
        if day not in {d.isoformat() for d in open_days()} or time not in TIMES:
            abort(400, "Please choose a time from the calendar.")
        if not 1 <= len(name) <= 80 or len(email) > 120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            abort(400, "Please enter your name and a valid email address.")
        return day, time, name, email

    @app.get("/")
    def calendar():
        taken = {(r["day"], r["time"]) for r in db().execute("SELECT day, time FROM bookings WHERE cancelled = 0")}
        return render_template("calendar.html", days=open_days()[:5], times=TIMES, taken=taken)

    @app.post("/book")
    def book():
        day, time, name, email = check_form(request.form)
        code = secrets.token_urlsafe(9)
        if not safe:  # first version: look first, then save
            if db().execute("SELECT 1 FROM bookings WHERE day = ? AND time = ? AND cancelled = 0", (day, time)).fetchone():
                return render_template("message.html", title="That time is taken", text="Please choose another time."), 409
        try:
            db().execute("INSERT INTO bookings (day, time, name, email, code) VALUES (?, ?, ?, ?, ?)", (day, time, name, email, code))
            db().commit()
        except sqlite3.IntegrityError:
            return render_template("message.html", title="That time is taken", text="Someone booked it a moment ago. Please choose another time."), 409
        return render_template("done.html", day=datetime.fromisoformat(day), time=time, name=name, code=code), 201

    @app.route("/cancel/<code>", methods=["GET", "POST"])
    def cancel(code):
        row = db().execute("SELECT * FROM bookings WHERE code = ? AND cancelled = 0", (code,)).fetchone()
        if not row:
            abort(404)
        if request.method == "POST":
            db().execute("UPDATE bookings SET cancelled = 1 WHERE id = ?", (row["id"],))
            db().commit()
            return render_template("message.html", title="Your booking is cancelled", text="The time is free again.")
        return render_template("cancel.html", b=row, day=datetime.fromisoformat(row["day"]))

    @app.route("/admin", methods=["GET", "POST"])
    def admin():
        password = os.environ.get("ADMIN_PASSWORD", "")
        if request.method == "POST":
            if password and compare_digest(request.form.get("password", "").encode(), password.encode()):
                session["admin"] = True
                return redirect(url_for("admin"))
            flash("That password is not correct.")
        rows = db().execute("SELECT * FROM bookings WHERE cancelled = 0 ORDER BY day, time, id").fetchall() if session.get("admin") else None
        seen, double = set(), set()
        for r in rows or []:
            (double if (r["day"], r["time"]) in seen else seen).add((r["day"], r["time"]))
        return render_template("admin.html", rows=rows, double=double)

    @app.errorhandler(400)
    @app.errorhandler(404)
    def problem(err):
        text = err.description if err.code == 400 else "We could not find that booking."
        return render_template("message.html", title="Something is not right", text=text), err.code

    return app


if __name__ == "__main__":
    create_app(safe=os.environ.get("SAFE", "1") != "0").run(host="127.0.0.1", port=5000, threaded=True)
