from pipeline.call import request_body

LINES = [{"text": "Goes long!", "style": "alert"}, {"text": "GOAL!", "style": "screaming"}]


def test_request_gives_every_line_its_own_style_and_one_voice():
    body = request_body(LINES, "Fenrir", "some-model")
    content = body["input"][0]["content"]
    assert body["model"] == "some-model"
    assert [c["text"] for c in content] == ["Goes long!", "GOAL!"]
    assert [c["annotations"][0]["style"] for c in content] == ["alert", "screaming"]
    assert body["generation_config"]["speech_config"] == [{"voice": "Fenrir"}]
