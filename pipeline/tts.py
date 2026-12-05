"""Narration with Kokoro (offline, free): one clip per scene, trimmed, with estimated word timings."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .net import download


@dataclass
class Narration:
    audio: np.ndarray          # mono float32, all scenes back to back
    rate: int
    scenes: list               # per scene: start, duration, words


def trim_silence(audio: np.ndarray, rate: int, silence_db: float, pad: float) -> np.ndarray:
    peak = np.abs(audio).max()
    if peak == 0:
        return audio
    loud = np.where(np.abs(audio) > 10 ** (silence_db / 20) * peak)[0]
    p = int(pad * rate)
    return audio[max(0, loud[0] - p): loud[-1] + 1 + p]


def word_timings(text: str, start: float, duration: float) -> list:
    """Spread the words over the spoken duration, weighted by length (Kokoro gives no timestamps)."""
    words = text.split()
    weights = np.array([len(w) + 2 for w in words], dtype=float)
    edges = np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * duration + start
    return [{"w": w, "t0": round(float(edges[i]), 3), "t1": round(float(edges[i + 1]), 3)}
            for i, w in enumerate(words)]


def _engine(cfg):
    from kokoro_onnx import Kokoro
    voice, models, timeout = cfg["voice"], cfg.path("models"), cfg["assets"]["timeout"]
    model = download(voice["model_url"], models / Path(voice["model_url"]).name, timeout)
    voices = download(voice["voices_url"], models / Path(voice["voices_url"]).name, timeout)
    return Kokoro(str(model), str(voices))


def narrate(cfg, scenes: list, engine=None) -> Narration:
    v = cfg["voice"]
    engine = engine or _engine(cfg)
    clips, out, cursor, rate = [], [], 0.0, None
    for i, scene in enumerate(scenes):
        audio, rate = engine.create(scene["text"], voice=v["voice"], speed=v["speed"], lang=v["lang"])
        audio = trim_silence(np.asarray(audio, dtype=np.float32), rate, v["silence_db"], v["trim_pad"])
        lead = v["lead_in"] if i == 0 else 0.0
        speech = len(audio) / rate
        duration = lead + speech + v["tail"]
        out.append({"start": round(cursor, 3), "duration": round(duration, 3),
                    "words": word_timings(scene["text"], lead, speech)})
        clips.append(np.concatenate([np.zeros(int(lead * rate)), audio, np.zeros(int(v["tail"] * rate))]))
        cursor += duration
    return Narration(np.concatenate(clips).astype(np.float32), rate, out)
