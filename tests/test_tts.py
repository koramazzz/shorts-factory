import numpy as np
import pytest

from pipeline.tts import narrate, respell, trim_silence, word_timings


def test_word_timings_cover_the_span_in_order():
    words = word_timings("one two three", 0.5, 3.0)
    assert [w["w"] for w in words] == ["one", "two", "three"]
    assert words[0]["t0"] == pytest.approx(0.5)
    assert words[-1]["t1"] == pytest.approx(3.5)
    for a, b in zip(words, words[1:]):
        assert a["t1"] == pytest.approx(b["t0"])


def test_longer_words_get_more_time():
    short, long_ = word_timings("a extraordinarily", 0, 1)
    assert long_["t1"] - long_["t0"] > short["t1"] - short["t0"]


def test_trim_silence_keeps_speech_and_pad():
    rate = 1000
    audio = np.concatenate([np.zeros(500), np.ones(200), np.zeros(500)]).astype(np.float32)
    out = trim_silence(audio, rate, -40, 0.03)
    assert len(out) == 200 + 2 * 30


def test_trim_silence_on_silence_is_noop():
    audio = np.zeros(100, dtype=np.float32)
    assert len(trim_silence(audio, 1000, -40, 0.03)) == 100


class FakeEngine:
    rate = 1000

    def create(self, text, voice, speed, lang):
        return np.ones(len(text) * 10, dtype=np.float32), self.rate


def test_narrate_lays_scenes_back_to_back(cfg):
    v = cfg["voice"]
    scenes = [{"text": "abcd"}, {"text": "abcdefgh"}]
    n = narrate(cfg, scenes, engine=FakeEngine(), aligner=None)
    first, second = n.scenes
    assert first["start"] == 0
    assert second["start"] == pytest.approx(first["duration"], abs=1e-3)
    assert first["duration"] == pytest.approx(v["lead_in"] + 0.04 + v["tail"], abs=1e-3)
    assert second["words"][0]["t0"] == 0            # lead-in only before the first scene
    assert len(n.audio) / n.rate == pytest.approx(first["duration"] + second["duration"], abs=1e-2)


def test_respell_reads_listed_words_and_keeps_punctuation():
    assert respell("It blew in 1883, twice.", {"1883": "eighteen eighty-three"}) == \
        "It blew in eighteen eighty-three, twice."


def test_respell_leaves_other_words_and_partial_matches():
    assert respell("1883 1,883 18830 (1883)", {"1883": "x"}) == "x 1,883 18830 (x)"


def test_respell_without_a_map_returns_the_text():
    assert respell("In 1883.", {}) == "In 1883."
    assert respell("In 1883.", None) == "In 1883."


class RecordingEngine(FakeEngine):
    def __init__(self):
        self.heard = []

    def create(self, text, voice, speed, lang):
        self.heard.append(text)
        return super().create(text, voice, speed, lang)


def test_narrate_speaks_the_respelling_but_captions_the_script(cfg):
    engine = RecordingEngine()
    n = narrate(cfg, [{"text": "In 1883, it blew."}], engine=engine, aligner=None,
                pronounce={"1883": "eighteen eighty-three"})
    assert engine.heard == ["In eighteen eighty-three, it blew."]
    assert [w["w"] for w in n.scenes[0]["words"]] == ["In", "1883,", "it", "blew."]
