import base64

import pytest

from pipeline.call import request_body, spoken

LINES = [{"text": "Goes long!", "style": "alert"}, {"text": "GOAL!", "style": "screaming"}]


def test_request_gives_every_line_its_own_style_and_one_voice():
    body = request_body(LINES, "Fenrir", "some-model")
    content = body["input"][0]["content"]
    assert body["model"] == "some-model"
    assert [c["text"] for c in content] == ["Goes long!", "GOAL!"]
    assert [c["annotations"][0]["style"] for c in content] == ["alert", "screaming"]
    assert body["generation_config"]["speech_config"] == [{"voice": "Fenrir"}]


def test_spoken_finds_the_audio_of_the_model_output():
    reply = {"steps": [{"type": "thought", "content": [{"type": "audio", "data": "x"}]},
                       {"type": "model_output", "content": [{"type": "text", "text": "."},
                                                            {"type": "audio", "data": base64.b64encode(b"RIFF").decode()}]}]}
    assert spoken(reply) == b"RIFF"


def test_spoken_refuses_a_reply_without_audio():
    with pytest.raises(ValueError, match="failed"):
        spoken({"status": "failed", "steps": []})
