import shutil
from pathlib import Path

import pytest

import alt_helper as tool

SITE = Path(__file__).parent / "sample-site"
GOOD = {"role": "informative", "alt": "Hand trowel with a wooden handle", "note": ""}


@pytest.fixture
def site(tmp_path):
    return Path(shutil.copytree(SITE, tmp_path / "site"))


def test_finds_missing_text_and_file_names(site):
    rows = tool.scan(site, lambda *_: GOOD)
    assert [r["problem"] for r in rows] == ["missing", "file name", "missing", "missing"]


def test_leaves_correct_empty_alt_alone(site):
    assert not any("leaf-line" in r["src"] for r in tool.scan(site, lambda *_: GOOD))


def test_tells_the_ai_about_the_link(site):
    seen = []
    tool.scan(site, lambda _, context: seen.append(context) or GOOD)
    assert seen[-1]["link"] == "/search" and seen[0]["page_title"] == "Green Street Garden Shop"


def test_decorative_images_get_an_empty_alt():
    assert tool.check({"role": "decorative", "alt": "A green line"})[1] == ""


def test_removes_image_of():
    assert tool.check({"role": "informative", "alt": "An image of a red pot"})[1] == "A red pot"


def test_long_text_is_flagged_and_not_cut():
    alt = "A long description " * 12
    _, text, note = tool.check({"role": "informative", "alt": alt})
    assert text == alt.strip() and "shorter" in note


def test_a_failed_request_is_left_for_a_person(site):
    def fail(*_):
        raise RuntimeError("AI service error 429")
    assert all("yourself" in r["note"] for r in tool.scan(site, fail))


def test_only_approved_rows_change_the_page(site):
    rows = tool.scan(site, lambda *_: GOOD)
    rows[1]["approved"] = "Yes"
    assert tool.apply(site, rows) == 1
    page = (site / "index.html").read_text("utf-8")
    assert page.count(GOOD["alt"]) == 1 and (site / "index.html.bak").exists()


def test_text_is_escaped(site):
    rows = tool.scan(site, lambda *_: {**GOOD, "alt": '5" pot"><script>x</script>'})
    rows[1]["approved"] = "yes"
    tool.apply(site, rows)
    assert "<script>" not in (site / "index.html").read_text("utf-8")


def test_files_outside_the_site_are_ignored(site):
    assert tool.local_file(site, site / "index.html", "../../secret.png") is None
