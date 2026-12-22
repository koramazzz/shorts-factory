import pytest

from pipeline import gemini
from pipeline.gemini import output
from pipeline.watch import request_body


def test_output_finds_the_part_the_model_put_out():
    reply = {"steps": [{"type": "thought", "content": [{"type": "audio", "data": "x"}]},
                       {"type": "model_output", "content": [{"type": "text", "text": "."}, {"type": "audio", "data": "y"}]}]}
    assert output(reply, "audio")["data"] == "y"
    assert output(reply, "text")["text"] == "."


def test_output_refuses_a_reply_without_the_kind():
    with pytest.raises(ValueError, match="failed"):
        output({"status": "failed", "steps": []}, "audio")


def test_watch_asks_about_the_named_seconds_after_the_video():
    video, text = request_body({"video": "u", "start": 3, "end": 9, "fps": 4, "ask": ["a", "b"]}, "m")["input"]
    assert (video["uri"], video["processing"]["start_offset"], video["processing"]["end_offset"]) == ("u", "3s", "9s")
    assert text["text"] == "a\nb"


class _Reply:
    def __init__(self, status):
        self.status_code, self.ok, self.text = status, status == 200, "words"

    def json(self):
        return {"steps": []}


SETTINGS = {"url": "u", "key_env": "TEST_KEY", "timeout": 1, "error_chars": 9, "busy_codes": [503], "attempts": 3, "wait": 5}


def _answers(monkeypatch, statuses):
    waits, left = [], iter(statuses)
    monkeypatch.setenv("TEST_KEY", "k")
    monkeypatch.setattr(gemini.requests, "post", lambda *a, **kw: _Reply(next(left)))
    monkeypatch.setattr(gemini.time, "sleep", waits.append)
    return waits


def test_ask_waits_longer_each_time_while_the_model_is_busy(monkeypatch):
    waits = _answers(monkeypatch, [503, 503, 200])
    assert gemini.ask({}, SETTINGS) == {"steps": []}
    assert waits == [5, 10]


def test_ask_gives_up_after_the_last_attempt_and_at_once_on_other_errors(monkeypatch):
    _answers(monkeypatch, [503, 503, 503])
    with pytest.raises(ValueError, match="HTTP 503"):
        gemini.ask({}, SETTINGS)
    waits = _answers(monkeypatch, [400])
    with pytest.raises(ValueError, match="HTTP 400"):
        gemini.ask({}, SETTINGS)
    assert waits == []
