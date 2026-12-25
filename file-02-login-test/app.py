"""The version after the security review."""
import os
import secrets
import sqlite3
import time
from hmac import compare_digest

from flask import Flask, abort, g, redirect, render_template_string, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from pages import PAGE

LIMIT, WINDOW = 5, 15 * 60
FAKE = generate_password_hash(secrets.token_hex(16))


def create_app(database="notes.db", secret=None, https=True, clock=time.time):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secret or os.environ["SECRET_KEY"], MAX_CONTENT_LENGTH=32 * 1024, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=https)
    with sqlite3.connect(database) as s:
        s.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)")
        s.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, user_id INT NOT NULL REFERENCES users, text TEXT NOT NULL)")
        s.execute("CREATE TABLE IF NOT EXISTS tries (who TEXT, at REAL)")

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(database, timeout=10)
        return g.db

    @app.teardown_appcontext
    def close(_):
        if "db" in g:
            g.db.close()

    def page(**values):
        session.setdefault("token", secrets.token_urlsafe(32))
        return render_template_string(PAGE, token=session["token"], **values)

    @app.before_request
    def check_token():
        if request.method == "POST" and not compare_digest(request.form.get("token", "").encode(), session.get("token", " ").encode()):
            abort(400, "Please open the form again.")

    @app.after_request
    def headers(res):
        res.headers.update({"Content-Security-Policy": "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'",
                            "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
        return res

    def blocked(keys):
        db().execute("DELETE FROM tries WHERE at < ?", (clock() - WINDOW,))
        return any(db().execute("SELECT COUNT(*) FROM tries WHERE who = ?", (k,)).fetchone()[0] >= limit for k, limit in keys)

    def start(user):
        session.clear()  # a new session after every sign-in
        session["user"] = user

    @app.route("/signup", methods=["GET", "POST"])
    def signup():
        if request.method == "POST":
            email, password = request.form.get("email", "").strip().lower(), request.form.get("password", "")
            if "@" not in email or len(email) > 200 or not 12 <= len(password) <= 200:
                return page(form="signup", error="Use a valid email and a password with at least 12 characters."), 400
            try:
                user = db().execute("INSERT INTO users (email, password) VALUES (?, ?)", (email, generate_password_hash(password))).lastrowid
                db().commit()
            except sqlite3.IntegrityError:
                return page(form="signup", error="We could not create this account. Try to sign in."), 400
            start(user)
            return redirect("/")
        return page(form="signup")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email, password = request.form.get("email", "").strip().lower(), request.form.get("password", "")[:200]
            keys = ((f"user:{email}", LIMIT), (f"ip:{request.remote_addr}", LIMIT * 10))
            if blocked(keys):
                return page(form="login", error="Too many tries. Please wait 15 minutes."), 429
            row = db().execute("SELECT id, password FROM users WHERE email = ?", (email,)).fetchone()
            if not check_password_hash(row[1] if row else FAKE, password) or not row:
                db().executemany("INSERT INTO tries VALUES (?, ?)", [(k, clock()) for k, _ in keys])
                db().commit()
                return page(form="login", error="The email or password is not correct."), 401
            db().execute("DELETE FROM tries WHERE who = ?", (keys[0][0],))
            db().commit()
            start(row[0])
            return redirect("/")
        return page(form="login")

    @app.route("/", methods=["GET", "POST"])
    def home():
        if "user" not in session:
            return redirect("/login")
        if request.method == "POST":
            text = request.form.get("text", "").strip()[:2000]
            if text:
                db().execute("INSERT INTO notes (user_id, text) VALUES (?, ?)", (session["user"], text))
                db().commit()
            return redirect("/")
        return page(notes=db().execute("SELECT id, text FROM notes WHERE user_id = ?", (session["user"],)).fetchall())

    @app.get("/notes/<int:number>")
    def note(number):
        if "user" not in session:
            return redirect("/login")
        row = db().execute("SELECT id, text FROM notes WHERE id = ? AND user_id = ?", (number, session["user"])).fetchone()
        return page(notes=[row], one=True) if row else ("Not found", 404)

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect("/login")
    return app


if __name__ == "__main__":
    create_app(https=False).run(host="127.0.0.1", port=5000)
