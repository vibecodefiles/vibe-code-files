"""Sends many bookings for one slot at the same moment. Use it only on your own test copy."""
import sys
import tempfile
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import requests
from werkzeug.serving import make_server

from app import create_app


def next_workday():
    d = date.today() + timedelta(days=1)
    while d.weekday() > 4:
        d += timedelta(days=1)
    return d.isoformat()


def one_round(safe, people):
    with tempfile.TemporaryDirectory() as folder:
        app = create_app(str(Path(folder) / "rush.db"), safe=safe)
        server = make_server("127.0.0.1", 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url, day, gate = f"http://127.0.0.1:{server.port}/book", next_workday(), threading.Barrier(people)

        def person(n):
            gate.wait()  # everyone clicks together
            form = {"day": day, "time": "10:00", "name": f"Person {n}", "email": f"p{n}@example.com"}
            return requests.post(url, data=form, timeout=30).status_code
        with ThreadPoolExecutor(people) as pool:
            codes = Counter(pool.map(person, range(people)))
        server.shutdown()
        server.server_close()
        return codes


if __name__ == "__main__":
    people = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    for safe in (False, True):
        print("Fixed version" if safe else "First version")
        for n in range(1, 6):
            c = one_round(safe, people)
            other = people - c[201] - c[409]
            print(f"  Round {n}: {c[201]:>2} confirmed, {c[409]:>3} told it is taken, {other} errors")
