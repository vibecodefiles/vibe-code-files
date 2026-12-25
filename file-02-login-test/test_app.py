from checks import fixed, fixed_app, join, run, see, send


def test_all_safety_checks_pass():
    assert all(ok for _, ok in run(fixed_app, fixed))


def test_a_person_can_join_write_and_come_back(tmp_path):
    app = fixed_app(str(tmp_path / "t.db"))
    sara = join(app, "sara@example.com")
    send(sara, "/", text="Hello")
    again = app.test_client()
    assert send(again, "/login", email="SARA@example.com", password="correct horse battery").status_code == 302
    assert "Hello" in see(again, "/").text


def test_the_wait_ends_after_15_minutes(tmp_path):
    now = [0]
    app = fixed.create_app(str(tmp_path / "t.db"), secret="random-for-this-test", clock=lambda: now[0])
    join(app, "sara@example.com")
    c = app.test_client()
    for _ in range(6):
        send(c, "/login", email="sara@example.com", password="wrong")
    assert send(c, "/login", email="sara@example.com", password="correct horse battery").status_code == 429
    now[0] = 16 * 60
    assert send(c, "/login", email="sara@example.com", password="correct horse battery").status_code == 302


def test_short_passwords_are_refused(tmp_path):
    c = fixed_app(str(tmp_path / "t.db")).test_client()
    assert send(c, "/signup", email="a@example.com", password="short").status_code == 400
