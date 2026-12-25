"""Eight safety checks for a login app. They run on a temporary copy on your own computer."""
import re
import sqlite3
import tempfile
from pathlib import Path

import app as fixed
import first_version

GOOD = "correct horse battery"


def join(app, email):
    c = app.test_client()
    c.post("/signup", base_url="https://localhost", data={"email": email, "password": GOOD, "token": token(c, "/signup")})
    return c


def token(c, path):
    found = re.search(r'name="token" value="([^"]*)"', c.get(path, base_url="https://localhost").text)
    return found.group(1) if found else ""


def send(c, path, **data):
    return c.post(path, base_url="https://localhost", data=data | {"token": token(c, path)})


def see(c, path):
    return c.get(path, base_url="https://localhost")


def run(build, module):
    with tempfile.TemporaryDirectory() as folder:
        file = str(Path(folder) / "t.db")
        app = build(file)
        sara, omar = join(app, "sara@example.com"), join(app, "omar@example.com")
        send(sara, "/", text="My private plan")
        send(sara, "/", text="<b id=mark>bold</b>")
        assert "My private plan" in see(sara, "/notes/1").text  # the app itself must work
        yield "Another user cannot open my note", "My private plan" not in see(omar, "/notes/1").text
        yield "Text in a note stays text", "<b id=mark>" not in see(sara, "/").text
        outside = sara.post("/", base_url="https://localhost", data={"text": "Sent from another website"})
        yield "Another website cannot post for me", "Sent from another website" not in see(sara, "/").text and outside.status_code == 400
        guest = app.test_client()
        codes = [send(guest, "/login", email="omar@example.com", password=f"guess {n}").status_code for n in range(20)]
        yield "Guessing stops after a few tries", codes.count(401) <= 5 and codes[-1] == 429
        a = send(app.test_client(), "/login", email="nobody@example.com", password="x").text
        b = send(app.test_client(), "/login", email="sara@example.com", password="x").text
        yield "The login page keeps emails private", re.findall('class="e">([^<]*)', a) == re.findall('class="e">([^<]*)', b)
        stored = sqlite3.connect(file).execute("SELECT password FROM users").fetchone()[0]
        yield "Passwords use a slow hash", stored.startswith(("scrypt:", "pbkdf2:"))
        c = app.test_client()
        cookie = send(c, "/login", email="sara@example.com", password=GOOD).headers.get("Set-Cookie", "")
        yield "The cookie is protected", all(x in cookie for x in ("Secure", "HttpOnly", "SameSite=Lax"))
        yield "The secret key is not in the code", app.secret_key not in Path(module.__file__).read_text()


def fixed_app(file):
    return fixed.create_app(file, secret="random-for-this-test")


if __name__ == "__main__":
    for title, build, module in (("First version", first_version.create_app, first_version), ("Fixed version", fixed_app, fixed)):
        results = list(run(build, module))
        print(title)
        for name, ok in results:
            print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        print(f"  {sum(ok for _, ok in results)} of {len(results)} passed\n")
