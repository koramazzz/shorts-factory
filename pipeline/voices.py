"""Speech engines behind one interface: speak(text) -> (mono float32 samples, sample rate).

config voice.engine names the engine; voice.engines.<name> holds its own settings. Each engine
imports its own packages only when it is made.
"""
from pathlib import Path

import numpy as np


class Kokoro:
    def __init__(self, settings: dict, models: Path, timeout: float):
        from kokoro_onnx import Kokoro as Model
        from .net import download
        model = download(settings["model_url"], models / Path(settings["model_url"]).name, timeout)
        voices = download(settings["voices_url"], models / Path(settings["voices_url"]).name, timeout)
        self.settings, self.model = settings, Model(str(model), str(voices))

    def speak(self, text: str) -> tuple:
        s = self.settings
        audio, rate = self.model.create(text, voice=s["voice"], speed=s["speed"], lang=s["lang"])
        return np.asarray(audio, dtype=np.float32), rate

    @staticmethod
    def probe(settings: dict) -> str:
        from importlib.metadata import version
        return f"kokoro-onnx {version('kokoro-onnx')}"


ENGINES = {"kokoro": Kokoro}


def engine_class(cfg):
    name = cfg["voice"]["engine"]
    if name not in ENGINES:
        raise ValueError(f"unknown voice engine {name!r}; engines are {sorted(ENGINES)}")
    return ENGINES[name]


def make_engine(cfg):
    """The configured engine, loaded."""
    v = cfg["voice"]
    return engine_class(cfg)(v["engines"][v["engine"]], cfg.path("models"), cfg["assets"]["timeout"])


def probe(cfg) -> str:
    return engine_class(cfg).probe(cfg["voice"]["engines"][cfg["voice"]["engine"]])
