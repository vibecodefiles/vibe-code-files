import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

import gateway

ASK = {"model": "writer", "messages": [{"role": "user", "content": "Hello"}], "max_tokens": 100}


class Reply:
    def __init__(self, status=200, data=None):
        self.status_code = status
        self.data = data or {"choices": [{"message": {"content": "Hi"}}], "usage": {"prompt_tokens": 10, "completion_tokens": 100}}

    def json(self):
        return json.loads(json.dumps(self.data))


@pytest.fixture
def setup(tmp_path, monkeypatch):
    for name, value in {"PROVIDER_ONE_KEY": "secret-one", "PROVIDER_TWO_KEY": "secret-two", "WEBSITE_APP_KEY": "app-key"}.items():
        monkeypatch.setenv(name, value)
    config = json.loads((Path(__file__).parent / "config.example.json").read_text())
    calls = []

    def make(replies, limit=2.0):
        config["apps"]["website"]["daily_limit"] = limit
        replies = iter(replies)

        def post(url, json, headers, timeout):
            calls.append((url, json["model"], headers["Authorization"]))
            return next(replies)
        app = gateway.create_app(config, str(tmp_path / "test.db"), post)

        def ask(body=ASK, key="app-key"):
            return app.test_client().post("/v1/chat/completions", json=body, headers={"Authorization": f"Bearer {key}"})
        return ask, calls
    return make


def test_a_wrong_app_key_is_refused(setup):
    ask, calls = setup([])
    assert ask(key="wrong").status_code == 401 and not calls


def test_the_app_never_sees_the_provider_key_or_model(setup):
    ask, calls = setup([Reply()])
    res = ask()
    assert calls[0][1:] == ("model-a", "Bearer secret-one")
    assert res.json["model"] == "writer" and "secret-one" not in res.text


def test_a_busy_provider_uses_the_backup(setup):
    ask, calls = setup([Reply(429), Reply()])
    assert ask().status_code == 200 and [c[1] for c in calls] == ["model-a", "model-b"]


def test_a_bad_request_does_not_use_the_backup(setup):
    ask, calls = setup([Reply(400)])
    assert ask().status_code == 502 and len(calls) == 1


def test_an_app_cannot_use_other_models(setup):
    ask, calls = setup([])
    assert ask(ASK | {"model": "expensive"}).status_code == 403 and not calls


def test_the_daily_limit_stops_requests(setup):
    ask, calls = setup([Reply() for _ in range(3)], limit=0.001)
    assert [ask().status_code for _ in range(3)] == [200, 200, 429] and len(calls) == 2


def test_many_requests_at_once_stay_under_the_limit(setup):
    ask, calls = setup([Reply() for _ in range(20)], limit=0.002)
    with ThreadPoolExecutor(10) as pool:
        codes = list(pool.map(lambda _: ask().status_code, range(20)))
    assert set(codes) == {200, 429} and len(calls) * 0.00041 <= 0.002


def test_an_answer_in_the_wrong_format_is_refused(setup):
    ask, _ = setup([Reply(data={"hello": 1})])
    assert ask().status_code == 502
