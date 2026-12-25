"""A small AI gateway: one address, one key for each app, daily limits, a backup model, and a usage log.

Prices in config.json are US dollars for one million tokens. Copy them from your providers.
"""
import hmac
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone

import requests
from flask import Flask, g, jsonify, request

MAX_OUTPUT = 2000
TRY_BACKUP = {408, 429, 500, 502, 503, 504, 529}  # a bad request or a wrong key will not fix itself


def create_app(config, database="usage.db", post=requests.post):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 256 * 1024
    lock = threading.Lock()

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(database, timeout=10)
            g.db.execute("CREATE TABLE IF NOT EXISTS usage (day TEXT, app TEXT, alias TEXT, model TEXT, "
                         "input INT, output INT, cost REAL, status TEXT)")
        return g.db

    @app.teardown_appcontext
    def close(_):
        if "db" in g:
            g.db.close()

    def fail(status, message):
        return jsonify(error={"message": message}), status

    def find_app():
        given = request.headers.get("Authorization", "").removeprefix("Bearer ").encode()
        match = None
        for name, settings in config["apps"].items():
            key = os.environ.get(settings["key_env"], "").encode()
            if key and hmac.compare_digest(given, key):
                match = name
        return match

    @app.post("/v1/chat/completions")
    def chat():
        name = find_app()
        if not name:
            return fail(401, "Unknown app key.")
        settings = config["apps"][name]
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("messages"), list) or not body["messages"]:
            return fail(400, "Send a model and a list of messages.")
        alias = body.get("model")
        if alias not in settings["models"]:
            return fail(403, "This app cannot use that model.")
        if body.get("stream"):
            return fail(400, "This gateway does not support streaming yet.")

        try:
            max_tokens = min(max(int(body.get("max_tokens", MAX_OUTPUT)), 1), MAX_OUTPUT)
        except (TypeError, ValueError):
            return fail(400, "max_tokens must be a number.")
        routes = config["models"][alias]
        price = lambda route, tokens_in, tokens_out: (tokens_in * route["input_price"] + tokens_out * route["output_price"]) / 1_000_000
        size = len(json.dumps(body["messages"]).encode())  # a careful guess: no more than one token for each byte
        highest = max(price(r, size, max_tokens) for r in routes)
        day = datetime.now(timezone.utc).date().isoformat()

        with lock:  # reserves the money first, so many requests at once cannot pass the limit
            spent = db().execute("SELECT COALESCE(SUM(cost), 0) FROM usage WHERE day = ? AND app = ?", (day, name)).fetchone()[0]
            if spent + highest > settings["daily_limit"]:
                return fail(429, "This app has reached its daily limit.")
            row = db().execute("INSERT INTO usage VALUES (?, ?, ?, '', 0, 0, ?, 'waiting')", (day, name, alias, highest)).lastrowid
            db().commit()

        def finish(model, tokens_in, tokens_out, cost, status):
            db().execute("UPDATE usage SET model = ?, input = ?, output = ?, cost = ?, status = ? WHERE rowid = ?",
                         (model, tokens_in, tokens_out, cost, status, row))
            db().commit()

        message = {"messages": body["messages"], "max_tokens": max_tokens}
        for route in routes:
            try:
                res = post(route["url"].rstrip("/") + "/chat/completions", json=message | {"model": route["model"]},
                           headers={"Authorization": f"Bearer {os.environ[route['key_env']]}"}, timeout=(5, 60))
            except requests.RequestException:
                continue
            if res.status_code in TRY_BACKUP:
                continue
            if res.status_code != 200:
                finish(route["model"], 0, 0, 0, f"error {res.status_code}")
                return fail(502, "The AI provider refused the request. Check the gateway log.")
            try:
                data = res.json()
                usage = data["usage"]
                tokens = int(usage["prompt_tokens"]), int(usage["completion_tokens"])
                data["choices"][0]["message"]
            except (KeyError, IndexError, TypeError, ValueError):
                finish(route["model"], 0, 0, highest, "bad answer")  # keeps the reserved cost to be safe
                return fail(502, "The AI provider sent an answer in the wrong format.")
            finish(route["model"], *tokens, price(route, *tokens), "ok")
            data["model"] = alias
            return jsonify(data)

        finish("", 0, 0, 0, "all busy")
        return fail(503, "All AI providers are busy. Please try again soon.")

    return app


if __name__ == "__main__":
    with open("config.json", encoding="utf-8") as f:
        settings = json.load(f)
    names = {r["key_env"] for routes in settings["models"].values() for r in routes} | {a["key_env"] for a in settings["apps"].values()}
    missing = sorted(n for n in names if not os.environ.get(n))
    if missing:
        raise SystemExit("Set these environment variables first: " + ", ".join(missing))
    create_app(settings).run(host="127.0.0.1", port=8000)  # only this computer can use it
