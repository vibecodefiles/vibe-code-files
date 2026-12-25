"""The quick version. It works, but it takes several common shortcuts. Never put this one online."""
import hashlib
import sqlite3

from flask import Flask, g, redirect, render_template_string, request, session

from pages import PAGE


def create_app(database="first.db"):
    app = Flask(__name__)
    app.secret_key = "secret"
    with sqlite3.connect(database) as s:
        s.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT UNIQUE, password TEXT)")
        s.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, user_id INT, text TEXT)")

    def db():
        g.db = g.get("db") or sqlite3.connect(database)
        return g.db

    def page(**values):
        return render_template_string(PAGE.replace("{{ n[1] }}", "{{ n[1]|safe }}"), token="", **values)

    @app.route("/signup", methods=["GET", "POST"])
    def signup():
        if request.method == "POST":
            hashed = hashlib.md5(request.form["password"].encode()).hexdigest()
            try:
                session["user"] = db().execute("INSERT INTO users (email, password) VALUES (?, ?)", (request.form["email"], hashed)).lastrowid
                db().commit()
            except sqlite3.IntegrityError:
                return page(form="signup", error="This email already has an account."), 400
            return redirect("/")
        return page(form="signup")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            row = db().execute("SELECT id, password FROM users WHERE email = ?", (request.form["email"],)).fetchone()
            if not row:
                return page(form="login", error="No account uses this email."), 401
            if row[1] != hashlib.md5(request.form["password"].encode()).hexdigest():
                return page(form="login", error="Wrong password."), 401
            session["user"] = row[0]
            return redirect("/")
        return page(form="login")

    @app.route("/", methods=["GET", "POST"])
    def home():
        if "user" not in session:
            return redirect("/login")
        if request.method == "POST":
            db().execute("INSERT INTO notes (user_id, text) VALUES (?, ?)", (session["user"], request.form["text"]))
            db().commit()
        return page(notes=db().execute("SELECT id, text FROM notes WHERE user_id = ?", (session["user"],)).fetchall())

    @app.get("/notes/<int:number>")
    def note(number):
        if "user" not in session:
            return redirect("/login")
        row = db().execute("SELECT id, text FROM notes WHERE id = ?", (number,)).fetchone()
        return page(notes=[row], one=True) if row else ("Not found", 404)

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect("/login")
    return app
