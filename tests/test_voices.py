"""Speech engines: picked by config, each speaking with its own settings. The engines' packages
(kokoro_onnx, chatterbox + torch) are stood in for by fakes, so no model loads here."""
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


class FakeTensor:
    def __init__(self, values):
        self.values = np.asarray(values, dtype=np.float64)

    def squeeze(self, axis):
        return FakeTensor(np.squeeze(self.values, axis))

    def cpu(self):
        return self

    def numpy(self):
        return self.values


class FakeTorch(types.ModuleType):
    def __init__(self):
        super().__init__("torch")
        self.seeds = []

    def manual_seed(self, seed):
        self.seeds.append(seed)


class FakeChatterbox:
    sr = 24000
    device = None

    def __init__(self, seeds):
        self.seeds, self.calls = seeds, []

    def generate(self, text, exaggeration, cfg_weight):
        self.calls.append((text, exaggeration, cfg_weight, len(self.seeds)))
        return FakeTensor([[0.1, -0.2, 0.3]])


@pytest.fixture
def fake_packages(monkeypatch):
    torch = FakeTorch()
    tts = types.ModuleType("chatterbox.tts")

    class ChatterboxTTS:
        @staticmethod
        def from_pretrained(device):
            FakeChatterbox.device = device
            return FakeChatterbox(torch.seeds)

    tts.ChatterboxTTS = ChatterboxTTS
    kokoro = types.ModuleType("kokoro_onnx")
    kokoro.Kokoro = FakeKokoroModel
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "chatterbox", types.ModuleType("chatterbox"))
    monkeypatch.setitem(sys.modules, "chatterbox.tts", tts)
    monkeypatch.setitem(sys.modules, "kokoro_onnx", kokoro)
    monkeypatch.setattr("pipeline.net.download", lambda url, dest, timeout: dest)
    return torch


def with_engine(cfg, name):
    return cfg.merged({"voice": {"engine": name}})


def test_kokoro_speaks_with_its_voice_speed_and_language(cfg, fake_packages):
    engine = voices.make_engine(with_engine(cfg, "kokoro"))
    audio, rate = engine.speak("Hello.")
    k = cfg["voice"]["engines"]["kokoro"]
    assert isinstance(engine, voices.Kokoro) and rate == 24000
    assert engine.model.calls == [("Hello.", k["voice"], k["speed"], k["lang"])]
    assert audio.dtype == np.float32 and audio.tolist() == [0.0, 0.5]


def test_chatterbox_speaks_every_line_from_the_seed_with_its_settings(cfg, fake_packages):
    engine = voices.make_engine(with_engine(cfg, "chatterbox"))
    c = cfg["voice"]["engines"]["chatterbox"]
    first, rate = engine.speak("One.")
    engine.speak("Two.")
    assert FakeChatterbox.device == c["device"] and rate == FakeChatterbox.sr
    assert fake_packages.seeds == [c["seed"], c["seed"]]           # seeded before each line
    assert engine.model.calls == [("One.", c["exaggeration"], c["cfg_weight"], 1),
                                  ("Two.", c["exaggeration"], c["cfg_weight"], 2)]
    assert first.dtype == np.float32 and first.ndim == 1 and first.tolist() == pytest.approx([0.1, -0.2, 0.3])


def test_an_unknown_engine_is_named(cfg):
    with pytest.raises(ValueError, match="unknown voice engine 'nope'"):
        voices.make_engine(with_engine(cfg, "nope"))


def test_ci_narrates_with_kokoro(cfg):
    assert voices.engine_class(cfg) is voices.Kokoro
