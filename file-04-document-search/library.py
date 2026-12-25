"""Reads documents, keeps the file and page of every passage, and searches them. Nothing leaves this computer."""
import json
import re
import sqlite3
from pathlib import Path

import docx
from pypdf import PdfReader

STOP = set("""a about after an and any are as at be been before by can could do does for from had has have how i if in into is it its many may me
much must my need of on or our should so than that the their them then there these they this to up us was we what when where which who why will with would you your""".split())


def pages(path):
    """Yields (page number, text). Word and text files have no fixed pages, so their page is None."""
    kind = path.suffix.lower()
    if kind == ".pdf":
        for number, page in enumerate(PdfReader(path).pages, 1):
            yield number, page.extract_text() or ""
    elif kind == ".docx":
        yield None, "\n".join(p.text for p in docx.Document(path).paragraphs)
    elif kind in (".txt", ".md"):
        yield None, path.read_text("utf-8", errors="replace")


def passages(text, size=60):
    """Joins whole sentences until a passage has about 60 words."""
    text = re.sub(r"\s+", " ", text).strip()
    part = []
    for sentence in re.split(r"(?<=[.!?]) (?=[A-Z0-9])", text):
        if part and len(" ".join(part + [sentence]).split()) > size:
            yield " ".join(part)
            part = []
        part.append(sentence)
    if part and part[0]:
        yield " ".join(part)


class Library:
    def __init__(self, database=":memory:", same="same-words.json"):
        self.same = json.loads(Path(same).read_text("utf-8")) if same and Path(same).exists() else {}
        self.db = sqlite3.connect(database, check_same_thread=False)
        self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS passages USING fts5(text, file UNINDEXED, page UNINDEXED, tokenize='porter unicode61')")

    def load(self, folder):
        """Reads every file again. Returns the files with no readable text, such as scans."""
        empty = []
        with self.db:
            self.db.execute("DELETE FROM passages")
            for path in sorted(Path(folder).iterdir()):
                rows = [(p, path.name, n) for n, text in pages(path) for p in passages(text)] if path.is_file() else []
                if rows:
                    self.db.executemany("INSERT INTO passages VALUES (?, ?, ?)", rows)
                elif path.is_file():
                    empty.append(path.name)
        return empty

    def words(self, question):
        found = re.findall(r"\w+", question.lower())
        return list(dict.fromkeys(w for w in found if w not in STOP)) or found

    def search(self, question, limit=3, strict=True):
        """strict drops weak matches, so the tool can say that it found nothing."""
        words = self.words(question)
        if not words:
            return []
        forms = {w: " OR ".join(f'"{x}"' for x in [w, *self.same.get(w, [])]) for w in words}
        query = " OR ".join(forms.values())
        rows = self.db.execute("SELECT rowid, text, file, page, bm25(passages), highlight(passages, 0, '\x02', '\x03') FROM passages "
                               "WHERE passages MATCH ? ORDER BY bm25(passages) LIMIT 20", (query,)).fetchall()
        results = []
        for rowid, text, file, page, score, marked in rows:
            hits = sum(bool(self.db.execute("SELECT 1 FROM passages WHERE passages MATCH ? AND rowid = ?", (forms[w], rowid)).fetchone()) for w in words)
            if strict and hits / len(words) < 0.5:
                continue
            results.append({"text": text, "file": file, "page": page, "marked": marked, "hits": hits, "words": len(words)})
        return results[:limit]
