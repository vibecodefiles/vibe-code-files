import json

import pytest

from switch import Switch, TemporaryProblem, bucket

ASK = [{"role": "user", "content": "Hello"}]


def is_json(text):
    try:
        return isinstance(json.loads(text), dict)
    except ValueError:
        return False


@pytest.fixture
def make(tmp_path):
    def build(new, percent, **options):
        file, logs = tmp_path / "rollout.json", []
        file.write_text(json.dumps({"new_percent": percent}))
        switch = Switch(lambda _: '{"from": "old"}', new, is_json, file, log=logs.append, **options)
        return switch, file, logs
    return build


def good(_):
    return '{"from": "new"}'


def test_a_user_always_gets_the_same_service():
    assert all(bucket("user-7") == bucket("user-7") for _ in range(100))


def test_the_split_is_close_to_the_setting():
    share = sum(bucket(f"user-{n}") < 10 for n in range(20_000)) / 20_000
    assert 0.09 < share < 0.11


def test_users_stay_on_the_new_service_when_the_share_grows():
    at = lambda p: {n for n in range(2_000) if bucket(n) < p}
    assert at(5) < at(25) < at(100)


def test_zero_and_one_hundred(make):
    switch, file, _ = make(good, 0)
    assert "old" in switch.ask("a", ASK)
    file.write_text('{"new_percent": 100}')
    assert "new" in switch.ask("a", ASK)


def test_a_broken_settings_file_means_the_old_service(make):
    switch, file, _ = make(good, 100)
    file.write_text("oops")
    assert "old" in switch.ask("a", ASK)


def test_a_wrong_format_uses_the_old_service(make):
    switch, _, _ = make(lambda _: "```json {} ```", 100)
    assert "old" in switch.ask("a", ASK)


def test_a_temporary_problem_uses_the_old_service(make):
    def busy(_):
        raise TemporaryProblem
    assert "old" in make(busy, 100)[0].ask("a", ASK)


def test_a_wrong_key_is_not_hidden(make):
    def denied(_):
        raise PermissionError
    with pytest.raises(PermissionError):
        make(denied, 100)[0].ask("a", ASK)


def test_too_many_problems_stop_the_rollout(make):
    switch, _, logs = make(lambda _: "bad", 100)
    for n in range(20):
        switch.ask(n, ASK)
    assert switch.percent() == 0 and sum(r["event"] == "stopped" for r in logs) == 1


def test_compare_needs_permission_and_logs_no_text(make):
    switch, _, logs = make(good, 0)
    assert switch.compare(ASK, '{"a": 1}', share=1) is None
    switch.compare(ASK, '{"a": 1}', share=1, allowed=lambda _: True).join()
    assert logs == [{"event": "compare", "old_ok": True, "new_ok": True}]
