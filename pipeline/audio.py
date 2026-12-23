"""Music bed, transition effects and the final mix under the narration. All synthesized: no
licensing questions."""
import numpy as np

from . import ambience


def midi_hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def music(samples: int, cfg: dict, rate: int) -> np.ndarray:
    t = np.arange(samples) / rate
    out = np.zeros_like(t)
    step, chords, span = int(cfg["chord_seconds"] * rate), cfg["chords"], cfg["chord_seconds"]
    for k, start in enumerate(range(0, len(t), step)):
        chord = chords[k % len(chords)]
        seg = slice(start, min(len(t), start + step + rate))     # one second overlap between chords
        tt = t[seg] - t[start]
        env = np.minimum(1, tt / 0.6) * np.exp(-np.maximum(0, tt - span) * 3)
        pad = sum(np.sin(2 * np.pi * midi_hz(n) * tt) + 0.3 * np.sin(4 * np.pi * midi_hz(n) * tt + 0.4) for n in chord)
        bass = 0.6 * np.sin(2 * np.pi * midi_hz(chord[0] - 12) * tt)
        pluck = np.zeros_like(tt)
        for b in range(4):
            off = b * span / 4
            m = tt >= off
            pluck[m] += 0.35 * np.exp(-(tt[m] - off) * 8) * np.sin(2 * np.pi * midi_hz(chord[b % 3] + 12) * (tt[m] - off))
        out[seg] += env * (pad / 3 + bass) + pluck
    return out / max(1e-9, np.abs(out).max())


def whoosh(seconds: float, rate: int, rising: bool) -> np.ndarray:
    n = int(seconds * rate)
    noise = np.random.default_rng(3).standard_normal(n)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    cutoff = np.linspace(0.02, 0.35, n) if rising else np.linspace(0.35, 0.02, n)
    out, y = np.zeros(n), 0.0
    for i in range(n):                                            # one-pole low-pass, moving cutoff
        y += cutoff[i] * (noise[i] - y)
        out[i] = y
    return 0.5 * env * out / max(1e-9, np.abs(out).max())


def pop(seconds: float, rate: int) -> np.ndarray:
    t = np.arange(int(seconds * rate)) / rate
    return 0.3 * np.exp(-t * 40) * np.sin(2 * np.pi * (900 - 3000 * t) * t)


def effect(kind: str, fx: dict, rate: int):
    """Returns (samples, seconds to start before the cue)."""
    if kind == "pop":
        return pop(fx["pop_seconds"], rate), 0.0
    if kind in ("whoosh_in", "whoosh_out"):
        return whoosh(fx["whoosh_seconds"], rate, rising=kind == "whoosh_in"), fx["whoosh_lead"]
    raise ValueError(f"unknown effect {kind!r}")


def resample(audio: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst:
        return audio
    n = int(len(audio) * dst / src)
    return np.interp(np.arange(n) / dst, np.arange(len(audio)) / src, audio)


def mix(voice: np.ndarray, voice_rate: int, timeline: dict, cfg, topic: dict = None) -> np.ndarray:
    """The narration over its music, with the scenes' effects and the sounds the topic asks for."""
    rate, m, fx = cfg["video"]["audio_rate"], cfg["music"], cfg["fx"]
    voice = resample(voice, voice_rate, rate)
    voice = voice * cfg["voice"]["peak"] / max(1e-9, np.abs(voice).max())
    total = len(voice)

    speaking = np.convolve(np.abs(voice), np.ones(rate // 10) / (rate // 10), mode="same") > 0.02
    duck = np.convolve(speaking.astype(float), np.ones(rate // 5) / (rate // 5), mode="same")
    out = voice + music(total, m, rate) * (m["gain"] - (m["gain"] - m["ducked"]) * duck)

    for scene in timeline["scenes"]:
        for cue in scene["fx"]:
            samples, lead = effect(cue["type"], fx, rate)
            start = max(0, int((scene["start"] + cue["at"] - lead) * rate))
            end = min(total, start + len(samples))
            out[start:end] += samples[: end - start]

    if topic:
        out += ambience.track(topic, timeline, cfg["ambience"], total, rate)

    fade = int(m["fade_out"] * rate)
    out[-fade:] *= np.linspace(1, 0, fade)
    return (out / max(1.0, np.abs(out).max() / 0.98)).astype(np.float32)
