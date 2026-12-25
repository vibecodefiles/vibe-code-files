"""Keeps the shared copy of the expenses. For one household on a home computer: there is no login."""
import json
import os
import sqlite3
from datetime import date

from flask import Flask, g, jsonify, request, send_from_directory


def clean(d):
    """Returns the expense, or None if a value is not valid. Money is stored in cents."""
    if not isinstance(d, dict):
        return None
    try:
        date.fromisoformat(d["day"])
        cents, base = d["cents"], d["base"]
        ok = (isinstance(d["id"], str) and 8 <= len(d["id"]) <= 64 and type(cents) is int and 0 < cents < 100_000_000
              and isinstance(d["title"], str) and 0 < len(d["title"].strip()) <= 80 and type(base) is int and base >= 0
              and type(d["deleted"]) is bool)
    except (KeyError, TypeError, ValueError):
        return None
    return {"id": d["id"], "title": d["title"].strip(), "cents": cents, "day": d["day"], "deleted": d["deleted"], "base": base} if ok else None


def create_app(database="expenses.db", safe=True):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 512 * 1024
    with sqlite3.connect(database) as s:
        s.execute("CREATE TABLE IF NOT EXISTS expenses (id TEXT PRIMARY KEY, version INT NOT NULL, data TEXT NOT NULL)")

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(database, timeout=10, isolation_level=None)
        return g.db

    @app.teardown_appcontext
    def close(_):
        if "db" in g:
            g.db.close()

    @app.get("/")
    def home():
        return send_from_directory("static", "index.html")

    @app.get("/sw.js")
    def worker():
        return send_from_directory("static", "sw.js")

    @app.post("/sync")
    def sync():
        """Takes the changes from one device and returns the shared list."""
        changes = [clean(c) for c in (request.get_json(silent=True) or {}).get("changes", [])]
        if len(changes) > 500 or None in changes:
            return jsonify(error="A change is not valid."), 400
        saved, conflicts = [], []
        db().execute("BEGIN IMMEDIATE")
        for c in changes:
            base, new = c.pop("base"), json.dumps(c, sort_keys=True)
            row = db().execute("SELECT version, data FROM expenses WHERE id = ?", (c["id"],)).fetchone()
            version = row[0] if row else 0
            if row and row[1] == new:
                saved.append(c["id"])  # a repeated message changes nothing
            elif safe and version != base:
                conflicts.append({"mine": c, "theirs": json.loads(row[1]) | {"version": version}} if row else {"mine": c, "theirs": None})
            else:
                db().execute("INSERT OR REPLACE INTO expenses VALUES (?, ?, ?)", (c["id"], version + 1, new))
                saved.append(c["id"])
        db().execute("COMMIT")
        items = [json.loads(d) | {"version": v} for v, d in db().execute("SELECT version, data FROM expenses")]
        return jsonify(saved=saved, conflicts=conflicts, items=items)

    return app


if __name__ == "__main__":
    create_app(safe=os.environ.get("SAFE", "1") != "0").run(host="127.0.0.1", port=5000)
