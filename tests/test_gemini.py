import pytest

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
    assert (video["uri"], video["processing"]["start_offset"], video["processing"]["end_offset"]) == ("u", 3, 9)
    assert text["text"] == "a\nb"
