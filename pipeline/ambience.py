"""The sounds of a place under the narration: wind, a crowd and its cheer, an engine, a kick. All
synthesized from shaped noise and tones: no licensing questions.

A topic's scene lists them in "sounds": {"kind", "word" or "at", "untilWord" or "until", "gain"}. A sound
starts with its scene and lasts to its end unless told otherwise; "gain" scales the kind's own level
(config "ambience")."""
import numpy as np

from .align import normalize
from .topic import find_phrase


def band_noise(n: int, rate: int, low: float, high: float, seed: int) -> np.ndarray:
    """Noise that lives between two frequencies, falling off smoothly outside them; peak 1."""
    spectrum = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    f = np.maximum(np.fft.rfftfreq(n, 1 / rate), 1e-3)
    out = np.fft.irfft(spectrum / np.sqrt(1 + (low / f) ** 6) / np.sqrt(1 + (f / high) ** 4), n)
    return out / max(1e-9, np.abs(out).max())


def drift(n: int, rate: int, hz: float, depth: float, seed: int) -> np.ndarray:
    """A slow random swell between 1 - depth and 1, changing about hz times a second."""
    points = np.random.default_rng(seed).random(int(n / rate * hz) + 3)
    return 1 - depth * np.interp(np.arange(n) / rate * hz, np.arange(len(points)), points)


def noise_bed(n: int, rate: int, spec: dict) -> np.ndarray:
    """Wind or a crowd: a band of noise that swells and falls."""
    return band_noise(n, rate, *spec["band"], spec["seed"]) * drift(n, rate, spec["swell_hz"], spec["swell"], spec["seed"] + 1)


def cheer(n: int, rate: int, spec: dict) -> np.ndarray:
    """A crowd rising at once and dying away slowly."""
    t = np.arange(n) / rate
    return noise_bed(n, rate, spec) * (1 - np.exp(-t / spec["rise"])) * np.exp(-t / spec["fall"])


def engine(n: int, rate: int, spec: dict) -> np.ndarray:
    """A small engine: its firing beats' harmonics, never quite even, with some rattle."""
    t = np.arange(n) / rate
    phase = 2 * np.pi * np.cumsum(spec["hz"] * (1 + spec["wobble"] * (drift(n, rate, 3.0, 2.0, spec["seed"])))) / rate
    tone = sum(np.sin(k * phase + 1.7 * k) / k ** spec["dull"] for k in range(1, spec["harmonics"] + 1))
    rattle = band_noise(n, rate, *spec["band"], spec["seed"] + 1) * (0.5 + 0.5 * np.sin(phase))
    out = tone / np.abs(tone).max() + spec["rattle"] * rattle
    return out * np.minimum(1, t / spec["rise"]) / np.abs(out).max()


def thump(n: int, rate: int, spec: dict) -> np.ndarray:
    """A ball being kicked: a low knock falling in pitch, with a slap on top."""
    t = np.arange(n) / rate
    knock = np.sin(2 * np.pi * spec["hz"] * (t + 0.03 * (1 - np.exp(-t / 0.03)))) * np.exp(-t / spec["fall"])
    return knock + spec["slap"] * band_noise(n, rate, *spec["band"], spec["seed"]) * np.exp(-t / 0.012)


KINDS = {"wind": noise_bed, "crowd": noise_bed, "cheer": cheer, "engine": engine, "kick": thump}


def window(sound: dict, scene: dict) -> tuple:
    """The seconds of the scene a sound covers."""
    words = [normalize(w["w"]) for w in scene["words"]]

    def moment(word_key, second_key, default):
        if word_key not in sound:
            return sound.get(second_key, default)
        at = find_phrase(words, sound[word_key])
        if at is None:
            raise ValueError(f"{scene['id']}: no word {sound[word_key]!r} for its {sound['kind']}")
        return scene["words"][at]["t0"] + sound.get(second_key, 0.0)

    return moment("word", "at", 0.0), moment("untilWord", "until", scene["duration"])


def track(topic: dict, timeline: dict, cfg: dict, total: int, rate: int) -> np.ndarray:
    """Every scene's sounds laid out over the video's samples. A kind that plays on into the next
    scene keeps running: neighbouring windows of one kind and gain join into one stretch."""
    spans = []
    for scene, timed in zip(topic["scenes"], timeline["scenes"]):
        for sound in scene.get("sounds", []):
            a, b = (timed["start"] + s for s in window(sound, timed))
            key = (sound["kind"], sound.get("gain", 1.0))
            joined = next((s for s in spans if s["key"] == key and abs(s["end"] - a) < 1 / rate), None)
            if joined:
                joined["end"] = b
            else:
                spans.append({"key": key, "start": a, "end": b})
    out = np.zeros(total)
    for s in spans:
        (kind, gain), first = s["key"], int(s["start"] * rate)
        n = min(total, int(s["end"] * rate)) - first
        spec, fade = cfg[kind], min(int(cfg["fade"] * rate), n // 2)
        samples = KINDS[kind](n, rate, spec) * spec["gain"] * gain
        if kind != "kick":
            samples[:fade] *= np.linspace(0, 1, fade)
        samples[n - fade:] *= np.linspace(1, 0, fade)
        out[first:first + n] += samples
    return out
