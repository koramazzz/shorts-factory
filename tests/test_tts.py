import numpy as np
import pytest

from pipeline.tts import NarrationError, narrate, respell, trim_silence, word_timings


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

    def speak(self, text, take=0):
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

    def speak(self, text, take=0):
        self.heard.append(text)
        return super().speak(text, take)


def test_narrate_speaks_the_respelling_but_captions_the_script(cfg):
    engine = RecordingEngine()
    n = narrate(cfg, [{"text": "In 1883, it blew."}], engine=engine, aligner=None,
                pronounce={"1883": "eighteen eighty-three"})
    assert engine.heard == ["In eighteen eighty-three, it blew."]
    assert [w["w"] for w in n.scenes[0]["words"]] == ["In", "1883,", "it", "blew."]


# ---- fidelity: retakes until a take says the script ----

class TakesEngine:
    """Speaks 0.3 seconds of sound per word, and notes each take."""

    def __init__(self):
        self.takes = []

    def speak(self, text, take=0):
        self.takes.append(take)
        return np.ones(300 * (len(text.split()) + 1), dtype=np.float32), 1000


def with_engine(cfg, name):
    cfg.data["voice"]["engine"] = name
    return cfg


def heard(text):
    return [(w, 0.3 * i, 0.3 * (i + 1)) for i, w in enumerate(text.split())]


SCRIPT = "Watch the pitch. It breaks late."
WITH_AND = heard("Watch the pitch, and it breaks late")


def test_a_take_with_extra_words_is_read_again(cfg, recogniser, caplog):
    engine, listener = TakesEngine(), recogniser([WITH_AND, heard(SCRIPT)])
    with caplog.at_level("INFO"):
        narrate(with_engine(cfg, "chatterbox"), [{"text": SCRIPT}], engine=engine, aligner=listener)
    assert engine.takes == [0, 1]
    takes = cfg["voice"]["engines"]["chatterbox"]["takes"]
    assert f"scene 1 take 1/{takes}: heard 6/6 words; extra: and -> extra words: and" in caplog.text
    assert f"scene 1 take 2/{takes}: heard 6/6 words -> says the script" in caplog.text


def test_an_echo_of_the_hint_is_not_extra_speech(cfg, recogniser):
    engine, listener = TakesEngine(), recogniser([WITH_AND], unhinted=[heard(SCRIPT)])
    narrate(with_engine(cfg, "chatterbox"), [{"text": SCRIPT}], engine=engine, aligner=listener)
    assert engine.takes == [0]


def test_no_faithful_take_fails_the_narration(cfg, recogniser):
    engine, takes = TakesEngine(), cfg["voice"]["engines"]["chatterbox"]["takes"]
    with pytest.raises(NarrationError, match=rf"scene 1 .*no take of {takes} says the script.*extra: and"):
        narrate(with_engine(cfg, "chatterbox"), [{"text": SCRIPT}], engine=engine, aligner=recogniser([WITH_AND] * takes))
    assert engine.takes == list(range(takes))


def test_a_one_take_engine_is_checked_once(cfg, recogniser):
    engine = TakesEngine()
    with pytest.raises(NarrationError):
        narrate(with_engine(cfg, "kokoro"), [{"text": SCRIPT}], engine=engine, aligner=recogniser([WITH_AND]))
    assert engine.takes == [0]


def test_a_checked_voice_needs_a_listener(cfg):
    with pytest.raises(NarrationError, match="must be checked"):
        narrate(with_engine(cfg, "chatterbox"), [{"text": SCRIPT}], engine=TakesEngine(), aligner=None)


def test_a_checked_voice_fails_when_listening_fails(cfg, recogniser):
    class Broken(recogniser):
        def hear(self, audio, rate, script_words):
            raise RuntimeError("model crashed")

    with pytest.raises(NarrationError, match="could not listen"):
        narrate(with_engine(cfg, "chatterbox"), [{"text": SCRIPT}], engine=TakesEngine(), aligner=Broken())


def test_the_check_can_be_turned_off(cfg, recogniser):
    cfg.data["voice"]["fidelity"]["enabled"] = False
    engine = TakesEngine()
    narrate(with_engine(cfg, "kokoro"), [{"text": SCRIPT}], engine=engine, aligner=recogniser([WITH_AND]))
    assert engine.takes == [0]


def test_a_respelled_word_heard_as_respelled_passes(cfg, recogniser):
    listener = recogniser([heard("Bazzle jet built it.")])
    n = narrate(with_engine(cfg, "chatterbox"), [{"text": "Bazalgette built it."}], engine=TakesEngine(),
                aligner=listener, pronounce={"Bazalgette": "Bazzle-jet"})
    assert [w["w"] for w in n.scenes[0]["words"]] == ["Bazalgette", "built", "it."]
