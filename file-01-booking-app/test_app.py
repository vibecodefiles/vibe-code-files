from datetime import date

import pytest

from app import create_app
from rush import one_round

MONDAY = date(2027, 3, 1)
FORM = {"day": "2027-03-02", "time": "10:00", "name": "Sara", "email": "sara@example.com"}


@pytest.fixture
def client(tmp_path):
    return create_app(str(tmp_path / "t.db"), today=lambda: MONDAY).test_client()


def test_a_free_time_can_be_booked(client):
    assert client.post("/book", data=FORM).status_code == 201


def test_the_same_time_cannot_be_booked_twice(client):
    client.post("/book", data=FORM)
    assert client.post("/book", data=FORM | {"name": "Omar"}).status_code == 409


def test_a_cancelled_time_is_free_again(client):
    page = client.post("/book", data=FORM).text
    link = page.split('href="')[1].split('"')[0]
    assert client.post(link).status_code == 200
    assert client.post("/book", data=FORM).status_code == 201


@pytest.mark.parametrize("change", [{"day": "2027-02-26"}, {"day": "2027-03-06"}, {"day": "2030-01-01"}, {"time": "03:00"}, {"email": "nope"}, {"name": " "}])
def test_bad_forms_are_refused(client, change):
    assert client.post("/book", data=FORM | change).status_code == 400


def test_names_cannot_run_as_code(client):
    assert "<script>" not in client.post("/book", data=FORM | {"name": "<script>x</script>"}).text.split("</style>")[1]


def test_the_admin_page_needs_a_password(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "test-only")
    client.post("/book", data=FORM)
    assert "sara@example.com" not in client.get("/admin").text
    assert "not correct" in client.post("/admin", data={"password": "wrong"}).text


def test_a_rush_creates_one_booking():
    codes = one_round(True, 50)
    assert codes[201] == 1 and codes[409] == 49
