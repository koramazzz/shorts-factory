"""Speech engines: picked by config, each speaking with its own settings. The engines' packages
are stood in for by fakes, so no model loads here."""
import sys
import types

import numpy as np
import pytest

from pipeline import voices


class FakeKokoroModel:
    def __init__(self, model, voices_file):
        self.calls = []

    def create(self, text, voice, speed, lang):
        self.calls.append((text, voice, speed, lang))
        return [0.0, 0.5], 24000


@pytest.fixture
def fake_packages(monkeypatch):
    kokoro = types.ModuleType("kokoro_onnx")
    kokoro.Kokoro = FakeKokoroModel
    monkeypatch.setitem(sys.modules, "kokoro_onnx", kokoro)
    monkeypatch.setattr("pipeline.net.download", lambda url, dest, timeout: dest)


def with_engine(cfg, name):
    return cfg.merged({"voice": {"engine": name}})


def test_kokoro_speaks_with_its_voice_speed_and_language(cfg, fake_packages):
    engine = voices.make_engine(with_engine(cfg, "kokoro"))
    audio, rate = engine.speak("Hello.")
    k = cfg["voice"]["engines"]["kokoro"]
    assert isinstance(engine, voices.Kokoro) and rate == 24000
    assert engine.model.calls == [("Hello.", k["voice"], k["speed"], k["lang"])]
    assert audio.dtype == np.float32 and audio.tolist() == [0.0, 0.5]


def test_an_unknown_engine_is_named(cfg):
    with pytest.raises(ValueError, match="unknown voice engine 'nope'"):
        voices.make_engine(with_engine(cfg, "nope"))


def test_ci_narrates_with_kokoro(cfg):
    assert voices.engine_class(cfg) is voices.Kokoro
