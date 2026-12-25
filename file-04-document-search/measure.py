"""Asks the test questions and checks the file and page of the first result."""
import json

from library import Library


def run(strict, same=None, file="questions.json"):
    library = Library(same=same)
    library.load("documents")
    rows = []
    for t in json.load(open(file, encoding="utf-8")):
        found = library.search(t["q"], strict=strict)
        first = (found[0]["file"], found[0]["page"]) if found else None
        rows.append((t["q"], first, first == ((t["file"], t.get("page")) if t["file"] else None), t["file"] is None))
    return rows


def show(title, rows):
    known, unknown = [r for r in rows if not r[3]], [r for r in rows if r[3]]
    print(title)
    print(f"  Answer in the documents:     {sum(r[2] for r in known)} of {len(known)} correct")
    print(f"  Answer not in the documents: {sum(r[2] for r in unknown)} of {len(unknown)} said \"not found\"")
    for q, first, ok, _ in rows:
        if not ok:
            print(f"    Missed: {q} -> {first[0] + (f', page {first[1]}' if first[1] else '') if first else 'not found'}")


if __name__ == "__main__":
    words = "same-words.json"
    show("First version", run(False))
    show("With the weak match rule", run(True))
    show("With the word list", run(True, words))
    show("New questions, never used before", run(True, words, "new-questions.json"))
