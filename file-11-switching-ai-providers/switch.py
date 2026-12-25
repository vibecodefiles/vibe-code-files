"""Moves AI requests from an old service to a new one, a few users at a time.

old and new are your own functions. Each takes the messages and returns text.
"""
import hashlib
import json
import random
import threading
import time
from collections import deque
from pathlib import Path


class TemporaryProblem(Exception):
    """Raise this for a timeout, a busy service, or a server error. Nothing else should use it."""


def bucket(user_id):
    """Gives every user the same number from 0 to 99 each time."""
    return int(hashlib.sha256(str(user_id).encode()).hexdigest(), 16) % 100


class Switch:
    def __init__(self, old, new, check, settings="rollout.json", window=50, minimum=20, max_bad=0.05, log=None):
        self.old, self.new, self.check = old, new, check
        self.settings = Path(settings)
        self.recent = deque(maxlen=window)  # True means that the new service failed
        self.minimum, self.max_bad = minimum, max_bad
        self.log = log or (lambda record: print(json.dumps(record)))
        self.lock = threading.Lock()
        self.stopped = False

    def percent(self):
        """Reads the file each time, so a change works without a restart. A broken file means 0."""
        if self.stopped:
            return 0
        try:
            return min(max(int(json.loads(self.settings.read_text("utf-8"))["new_percent"]), 0), 100)
        except (OSError, ValueError, KeyError, TypeError):
            return 0

    def remember(self, failed):
        with self.lock:
            self.recent.append(failed)
            if not self.stopped and len(self.recent) >= self.minimum and sum(self.recent) / len(self.recent) > self.max_bad:
                self.stopped = True
                self.log({"event": "stopped", "reason": "too many problems with the new service"})

    def ask(self, user_id, messages):
        if bucket(user_id) >= self.percent():
            return self.old(messages)
        start, problem = time.perf_counter(), None
        try:
            answer = self.new(messages)
            if not self.check(answer):
                problem = "wrong format"
        except TemporaryProblem:
            problem = "temporary problem"
        except Exception:
            self.remember(True)
            self.log({"event": "error", "service": "new"})
            raise  # a wrong key or a bad request needs a fix, so do not hide it
        self.remember(problem is not None)
        self.log({"event": "request", "service": "new", "problem": problem, "ms": round((time.perf_counter() - start) * 1000)})
        return self.old(messages) if problem else answer

    def compare(self, messages, old_answer, share=0.1, allowed=lambda messages: False):
        """Sends a copy to the new service and logs only the result of the check, never the text."""
        if random.random() >= share or not allowed(messages):
            return None

        def work():
            try:
                record = {"old_ok": self.check(old_answer), "new_ok": self.check(self.new(messages))}
            except Exception as err:
                record = {"old_ok": self.check(old_answer), "new_ok": False, "error": type(err).__name__}
            self.log({"event": "compare"} | record)
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        return thread
