"""Opens the app in two separate browsers, like a phone and a laptop."""
import os
import threading

import pytest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import clean, create_app

GOOD = {"id": "12345678", "title": "Milk", "cents": 250, "day": "2026-12-20", "deleted": False, "base": 0}


def start(tmp_path, safe=True):
    server = make_server("127.0.0.1", 0, create_app(str(tmp_path / "t.db"), safe), threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        yield b
        b.close()


def device(browser, url):
    page = browser.new_context().new_page()
    page.goto(url)
    page.wait_for_function("navigator.serviceWorker.controller")
    return page


def add(page, title, amount):
    page.fill("#title", title)
    page.fill("#amount", amount)
    page.click("#add button")


def edit(page, title, amount):
    page.locator("li", has_text=title).get_by_text("Edit").click()
    page.fill("#amount", amount)
    page.click("#add button")


def saved(page):
    page.evaluate("sync()")
    page.wait_for_function("document.getElementById('status').textContent === 'All saved'")


@pytest.fixture
def pair(browser, tmp_path):
    server = start(tmp_path)
    url = f"http://127.0.0.1:{server.port}/"
    yield device(browser, url), device(browser, url)
    server.shutdown()


def test_the_page_opens_and_saves_without_internet(pair):
    phone, laptop = pair
    phone.context.set_offline(True)
    phone.reload()
    add(phone, "Bus ticket", "3.50")
    assert "Offline, 1 waiting" in phone.inner_text("#status")
    phone.context.set_offline(False)
    saved(phone)
    saved(laptop)
    assert "Bus ticket" in laptop.inner_text("#list")


def test_two_offline_edits_show_a_choice(pair):
    phone, laptop = pair
    add(phone, "Groceries", "40")
    saved(phone)
    saved(laptop)
    phone.context.set_offline(True)
    laptop.context.set_offline(True)
    edit(phone, "Groceries", "46")
    edit(laptop, "Groceries", "52.30")
    phone.context.set_offline(False)
    saved(phone)
    laptop.context.set_offline(False)
    laptop.evaluate("sync()")
    laptop.wait_for_selector(".clash")
    box = laptop.inner_text(".clash")
    assert "46.00" in box and "52.30" in box
    laptop.click("text=Keep my change")
    saved(laptop)
    saved(phone)
    assert "52.30" in phone.inner_text("#list")


def test_a_lost_reply_does_not_create_a_second_expense(pair):
    phone, _ = pair

    def lose_reply(route):
        route.fetch()  # the server saves it
        route.abort()  # but the phone never hears back
    phone.route("**/sync", lose_reply, times=1)
    add(phone, "Coffee", "4")
    phone.wait_for_function("document.getElementById('status').textContent.startsWith('Offline')")
    saved(phone)
    assert phone.locator("li").count() == 1


def test_an_edit_during_a_slow_sync_is_kept(pair):
    phone, laptop = pair
    phone.evaluate("""() => { const real = fetch; let first = true; window.fetch = async (...a) => { const r = await real(...a); if (first) { first = false; await new Promise(x => setTimeout(x, 600)); } return r; }; }""")
    add(phone, "Lunch", "10")
    edit(phone, "Lunch", "12")
    phone.wait_for_timeout(900)
    saved(phone)
    saved(laptop)
    assert "12.00" in laptop.inner_text("#list")


@pytest.mark.parametrize("change", [{"cents": 0}, {"cents": 1.5}, {"cents": True}, {"title": " "}, {"day": "x"}, {"base": -1}, {"deleted": 0}])
def test_bad_changes_are_refused(change):
    assert clean(GOOD) and clean(GOOD | change) is None
