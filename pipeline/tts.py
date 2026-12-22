"""Narration: one clip per scene from the configured speech engine (voices.py), trimmed, with word
timings that are aligned by speech recognition when available and estimated otherwise.

The recogniser's hearing also checks every clip against its script (fidelity.py): a take that adds
or drops words is read again (engine setting "takes"), and a scene with no faithful take fails the
narration, so a wrong narration never reaches a video. An engine with "require_check" fails the
narration when nothing can listen.
"""
from dataclasses import dataclass

import logging
import re

import numpy as np

from .align import make_aligner
from .fidelity import judge, score, verdict
from .voices import engine_settings, make_engine

log = logging.getLogger(__name__)


@dataclass
class Narration:
    audio: np.ndarray          # mono float32, all scenes back to back
    rate: int
    scenes: list               # per scene: start, duration, words


class NarrationError(RuntimeError):
    """The voice did not say a scene's script, or nothing could listen to check it."""


@dataclass
class Take:
    audio: np.ndarray          # mono float32, trimmed
    rate: int
    heard: list                # [(word, t0, t1)] the recogniser heard, or None when nothing listened


def trim_silence(audio: np.ndarray, rate: int, silence_db: float, pad: float) -> np.ndarray:
    peak = np.abs(audio).max()
    if peak == 0:
        return audio
    loud = np.where(np.abs(audio) > 10 ** (silence_db / 20) * peak)[0]
    p = int(pad * rate)
    return audio[max(0, loud[0] - p): loud[-1] + 1 + p]


_EDGES = re.compile(r"^(\W*)(.*?)(\W*)$")


def respell(text: str, pronounce: dict) -> str:
    """The words the voice reads: a script word listed in `pronounce` (punctuation aside) is read as
    its entry, e.g. a year the voice would otherwise read as a plain number. Captions and word
    timings keep the script's own words."""
    if not pronounce:
        return text
    out = []
    for word in text.split():
        lead, core, trail = _EDGES.match(word).groups()
        out.append(f"{lead}{pronounce.get(core, core)}{trail}")
    return " ".join(out)


def word_timings(text: str, start: float, duration: float) -> list:
    """Spread the words over the spoken duration, weighted by length (the engines give no timestamps)."""
    words = text.split()
    weights = np.array([len(w) + 2 for w in words], dtype=float)
    edges = np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * duration + start
    return [{"w": w, "t0": round(float(edges[i]), 3), "t1": round(float(edges[i + 1]), 3)}
            for i, w in enumerate(words)]


def listen(aligner, audio: np.ndarray, rate: int, words: list, required: bool):
    """What the recogniser hears in the clip, or None when there is no recogniser or it failed."""
    if not aligner:
        return None
    try:
        return aligner.hear(audio, rate, words)
    except Exception as exc:
        if required:
            raise NarrationError(f"could not listen to the narration of {' '.join(words)[:40]!r}: {exc}") from exc
        log.warning("listening failed for %r, estimating: %s", " ".join(words)[:40], exc)
        return None


def speak_scene(cfg, engine, aligner, text: str, spoken: str, number: int, first_take: int = 0) -> Take:
    """The scene's first take that says its script (text, or the respelled text the voice reads);
    takes are numbered from first_take."""
    v, settings = cfg["voice"], engine_settings(cfg)
    check, required = v["fidelity"], settings["require_check"]
    checking = check["enabled"] and aligner
    if required and not checking:
        raise NarrationError(f"voice {v['engine']!r} must be checked, but the fidelity check or the aligner is off")
    takes, best = settings["takes"] if checking else 1, None
    for take in range(takes):
        audio, rate = engine.speak(spoken, first_take + take)
        audio = trim_silence(np.asarray(audio, dtype=np.float32), rate, v["silence_db"], v["trim_pad"])
        heard = listen(aligner, audio, rate, text.split(), required)
        if not checking or heard is None:
            return Take(audio, rate, heard)
        result = judge([text, spoken], heard, audio, rate, check)
        if verdict(result, check):
            # the script given as a hint can make the recogniser write a line's end twice: listen
            # again without it, and go by the closer of the two
            unhinted = listen(aligner, audio, rate, [], required)
            second = judge([text, spoken], unhinted, audio, rate, check) if unhinted else result
            if score(second, check) > score(result, check):
                heard, result = unhinted, second
        reasons = verdict(result, check)
        log.info("scene %d take %d/%d: %s -> %s", number, take + 1, takes, result.summary(),
                 "; ".join(reasons) or "says the script")
        if not reasons:
            return Take(audio, rate, heard)
        best = max(best or result, result, key=lambda c: score(c, check))
    raise NarrationError(f"scene {number} {text!r}: no take of {takes} says the script; the best: "
                         f"{best.summary()} ({'; '.join(verdict(best, check))})")


def timed_words(text: str, take: Take, lead: float, aligner) -> list:
    words, speech = text.split(), len(take.audio) / take.rate
    if take.heard is not None:
        try:
            times = aligner.times(take.heard, words, speech)
            return [{"w": w, "t0": round(lead + t0, 3), "t1": round(lead + t1, 3)} for w, (t0, t1) in zip(words, times)]
        except ValueError as exc:
            log.warning("alignment failed for %r, estimating: %s", text[:40], exc)
    return word_timings(text, lead, speech)


def narrate(cfg, scenes: list, engine=None, aligner=False, pronounce=None, first_take: int = 0) -> Narration:
    """engine: a speech engine (voices.py), default the configured one.
    aligner: a recogniser (align.WhisperAligner: hear, times), None for estimated timings and no
    check, or False (default) to use the configured one.
    pronounce: script words the voice should read differently (see respell).
    first_take: the engine's first take of every line (a narration made again reads other takes).
    Raises NarrationError when a scene's narration does not say its script."""
    v = cfg["voice"]
    engine = engine or make_engine(cfg)
    if aligner is False:
        aligner = make_aligner(cfg["align"], cfg.path("models"))
    clips, out, cursor, rate = [], [], 0.0, None
    for i, scene in enumerate(scenes):
        take = speak_scene(cfg, engine, aligner, scene["text"], respell(scene["text"], pronounce), i + 1, first_take)
        rate = take.rate
        lead = v["lead_in"] if i == 0 else 0.0
        duration = lead + len(take.audio) / rate + v["tail"]
        out.append({"start": round(cursor, 3), "duration": round(duration, 3),
                    "words": timed_words(scene["text"], take, lead, aligner)})
        clips.append(np.concatenate([np.zeros(int(lead * rate)), take.audio, np.zeros(int(v["tail"] * rate))]))
        cursor += duration
    return Narration(np.concatenate(clips).astype(np.float32), rate, out)
