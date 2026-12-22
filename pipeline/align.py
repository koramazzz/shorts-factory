"""Word timestamps for generated narration.

The speech engines give no timings, so a speech recogniser (faster-whisper) listens to each clip
and the words it hears are matched back to the script. Script words it heard differently
("twenty-four" heard as "24") are placed between their matched neighbours, so every script word
gets a time and cuts and captions land on the spoken word. When words do not fit between their
neighbours at a speakable rate, the recogniser missed them, its times around them are wrong, and
the clip falls back to estimated timings.
"""
import logging
import re
from difflib import SequenceMatcher
from itertools import groupby

import numpy as np

log = logging.getLogger(__name__)

SPLIT_NUMBER = re.compile(r"[.,]\d")


def normalize(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def whole_numbers(heard: list) -> list:
    """The heard words with numbers the recogniser cut at their point or comma ("122", ".9") put back
    together, so they match the script's and take their whole time."""
    out = []
    for word, t0, t1 in heard:
        if out and SPLIT_NUMBER.match(word.strip()) and out[-1][0].rstrip()[-1:].isdigit():
            head, start, _ = out[-1]
            out[-1] = (head.rstrip() + word.strip(), start, t1)
        else:
            out.append((word, t0, t1))
    return out


def match_heard(script_words: list, heard: list) -> list:
    """heard: [(word, t0, t1)] from the recogniser. Returns per script word its heard (t0, t1), or
    None where the recogniser did not hear that word."""
    a = [normalize(w) for w in script_words]
    b = [normalize(h[0]) for h in heard]
    times = [None] * len(a)
    for block in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(block.size):
            _, t0, t1 = heard[block.b + k]
            times[block.a + k] = (float(t0), float(t1))
    return times


def unheard_runs(times: list) -> list:
    """[(first, end)] index ranges of consecutive words without a heard time."""
    runs, i = [], 0
    for unheard, group in groupby(times, key=lambda t: t is None):
        n = len(list(group))
        if unheard:
            runs.append((i, i + n))
        i += n
    return runs


def fill_unheard(times: list, words: list, duration: float) -> list:
    """Give unheard words times between their heard neighbours, weighted by word length."""
    out = list(times)
    for i, j in unheard_runs(times):
        left = out[i - 1][1] if i > 0 else 0.0
        right = max(out[j][0] if j < len(out) else duration, left)
        weights = np.array([len(w) + 2 for w in words[i:j]], dtype=float)
        edges = left + np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * (right - left)
        for k in range(i, j):
            out[k] = (float(edges[k - i]), float(edges[k - i + 1]))
    return out


def plausible(times: list, max_words_per_second: float, stretches: list = ()) -> bool:
    """False when the timings squeeze words faster than anyone speaks (a recogniser misfire), over
    the whole clip or within any of the stretches ([(first, end)] word index ranges)."""
    def fits(i, j):
        return j - i <= max_words_per_second * (times[j - 1][1] - times[i][0])
    return bool(times) and all(fits(i, j) for i, j in [(0, len(times)), *stretches])


class WhisperAligner:
    """hear() lists the words the recogniser hears in a clip; times() places the script's words on
    them. The narration hears each clip once and uses what it heard for both the timings and the
    fidelity check (fidelity.py)."""

    def __init__(self, cfg: dict, models_dir):
        from faster_whisper import WhisperModel
        self.cfg = cfg
        self.model = WhisperModel(cfg["model"], device="cpu", compute_type=cfg["compute_type"],
                                  download_root=str(models_dir / "whisper"))

    def hear(self, audio: np.ndarray, rate: int, script_words: list) -> list:
        """[(word, t0, t1)] in seconds from the clip start; script_words are a hint for the spelling
        of what is said (none: it writes what it hears)."""
        target = self.cfg["rate"]
        n = int(len(audio) * target / rate)
        mono16k = np.interp(np.arange(n) / target, np.arange(len(audio)) / rate, audio).astype(np.float32)
        segments, _ = self.model.transcribe(mono16k, language=self.cfg["language"], word_timestamps=True,
                                            beam_size=self.cfg["beam_size"], vad_filter=False,
                                            initial_prompt=" ".join(script_words) or None)
        return whole_numbers([(w.word, w.start, w.end) for s in segments for w in (s.words or [])])

    def times(self, heard: list, script_words: list, duration: float) -> list:
        """[(t0, t1)] per script word; raises ValueError when the heard timings are implausible."""
        known = match_heard(script_words, heard)
        times = fill_unheard(known, script_words, duration)
        unheard = unheard_runs(known)
        limit = self.cfg["max_words_per_second"]
        if not plausible(times, limit, unheard):
            missed = [" ".join(script_words[i:j]) for i, j in unheard]
            raise ValueError(f"heard timings exceed {limit} words a second (not heard: {missed})")
        return times


def make_aligner(cfg, models_dir):
    """The configured aligner, or None (estimated timings) when it is off or cannot load."""
    if not cfg["enabled"]:
        return None
    try:
        return WhisperAligner(cfg, models_dir)
    except Exception as exc:  # missing package or model download failure: fall back to estimates
        log.warning("word alignment unavailable, estimating word timings: %s", exc)
        return None
