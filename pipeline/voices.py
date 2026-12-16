"""Speech engines behind one interface: speak(text) -> (mono float32 samples, sample rate).

config voice.engine names the engine; voice.engines.<name> holds its own settings. Kokoro (ONNX, CPU)
narrates in CI; Chatterbox (PyTorch, GPU) narrates blender topics on the owner's PC, in its own
Python environment. Each engine imports its own packages only when it is made, so neither
environment needs the other's.

speak(text, take): take 0 is the line's first reading; an engine that reads a line differently each
time (settings "takes" > 1) gives another reading for each further take, so a reading that did not
say the script can be made again (tts.py).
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

    def speak(self, text: str, take: int = 0) -> tuple:
        """Kokoro reads a line the same way every time: one take."""
        s = self.settings
        audio, rate = self.model.create(text, voice=s["voice"], speed=s["speed"], lang=s["lang"])
        return np.asarray(audio, dtype=np.float32), rate

    @staticmethod
    def probe(settings: dict) -> str:
        from importlib.metadata import version
        return f"kokoro-onnx {version('kokoro-onnx')}"


class Chatterbox:
    """Chatterbox's built-in voice. Every take of a line starts from its own seed (seed + take), so a
    line narrated again sounds the same, and a retake reads it differently."""

    def __init__(self, settings: dict, models: Path, timeout: float):
        from chatterbox.tts import ChatterboxTTS
        self.settings, self.model = settings, ChatterboxTTS.from_pretrained(device=settings["device"])

    def speak(self, text: str, take: int = 0) -> tuple:
        import torch
        s = self.settings
        torch.manual_seed(s["seed"] + take)
        wav = self.model.generate(text, exaggeration=s["exaggeration"], cfg_weight=s["cfg_weight"])
        return wav.squeeze(0).cpu().numpy().astype(np.float32), self.model.sr

    @staticmethod
    def probe(settings: dict) -> str:
        """The engine's packages and device, without loading the model; raises when either is missing."""
        import chatterbox
        import torch
        device = settings["device"]
        if device.startswith("cuda") and not torch.cuda.is_available():
            raise RuntimeError(f"torch {torch.__version__} sees no CUDA GPU")
        torch.ones(1, device=device).add_(1)        # fails when this torch build has no kernels for the GPU
        where = torch.cuda.get_device_name(device) if device.startswith("cuda") else device
        return f"chatterbox {chatterbox.__version__}, torch {torch.__version__} on {where}"


ENGINES = {"kokoro": Kokoro, "chatterbox": Chatterbox}


def engine_class(cfg):
    name = cfg["voice"]["engine"]
    if name not in ENGINES:
        raise ValueError(f"unknown voice engine {name!r}; engines are {sorted(ENGINES)}")
    return ENGINES[name]


def engine_settings(cfg) -> dict:
    """The configured engine's settings (config voice.engines.<engine>)."""
    return cfg["voice"]["engines"][cfg["voice"]["engine"]]


def make_engine(cfg):
    """The configured engine, loaded."""
    return engine_class(cfg)(engine_settings(cfg), cfg.path("models"), cfg["assets"]["timeout"])


def probe(cfg) -> str:
    return engine_class(cfg).probe(engine_settings(cfg))
