from PIL import Image

from app import create_app
from library import Library, passages


def test_the_source_page_is_correct():
    library = Library()
    library.load("documents")
    first = library.search("What does error E7 mean?")[0]
    assert (first["file"], first["page"]) == ("oven-manual.pdf", 3)


def test_unknown_questions_return_nothing():
    library = Library()
    library.load("documents")
    assert library.search("What is the parking fee for staff?") == []


def test_a_scan_is_reported(tmp_path):
    Image.new("RGB", (400, 400), "white").save(tmp_path / "scan.pdf")
    assert Library().load(tmp_path) == ["scan.pdf"]


def test_sentences_stay_whole():
    text = "One short sentence here. " * 40
    assert all(p.endswith(".") for p in passages(text))


def test_symbols_do_not_break_the_search():
    library = Library()
    library.load("documents")
    for q in ('"', "***", "a OR NOT (", "?!", "' ; --"):
        library.search(q)


def test_document_text_cannot_run_as_code(tmp_path):
    (tmp_path / "a.txt").write_text("Mixer <script>alert(1)</script> guide")
    page = create_app(str(tmp_path)).test_client().get("/?q=mixer").text
    assert "<script>" not in page and "<mark>Mixer</mark>" in page
