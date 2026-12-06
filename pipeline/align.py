"""Word timestamps for generated narration.

Kokoro gives no timings, so a speech recogniser (faster-whisper) listens to each clip and the words
it hears are matched back to the script. Script words it heard differently ("twenty-four" heard as
"24") are placed between their matched neighbours, so every script word gets a time and cuts and
captions land on the spoken word.
"""
import logging
import re
from difflib import SequenceMatcher

import numpy as np

log = logging.getLogger(__name__)


def normalize(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def _fill(times: list, words: list, duration: float) -> list:
    """Give unmatched words times between their matched neighbours, weighted by word length."""
    out, i, n = list(times), 0, len(times)
    while i < n:
        if out[i] is not None:
            i += 1
            continue
        j = i
        while j < n and out[j] is None:
            j += 1
        left = out[i - 1][1] if i > 0 else 0.0
        right = out[j][0] if j < n else duration
        right = max(right, left)
        weights = np.array([len(w) + 2 for w in words[i:j]], dtype=float)
        edges = left + np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * (right - left)
        for k in range(i, j):
            out[k] = (float(edges[k - i]), float(edges[k - i + 1]))
        i = j
    return out


def plausible(times: list, max_words_per_second: float) -> bool:
    """False when the timings squeeze the words faster than anyone speaks (a recogniser misfire)."""
    span = times[-1][1] - times[0][0] if times else 0.0
    return bool(times) and len(times) <= max_words_per_second * span


def assign_times(script_words: list, heard: list, duration: float) -> list:
    """heard: [(word, t0, t1)] from the recogniser. Returns one (t0, t1) per script word, in order."""
    a = [normalize(w) for w in script_words]
    b = [normalize(h[0]) for h in heard]
    times = [None] * len(a)
    for block in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(block.size):
            _, t0, t1 = heard[block.b + k]
            times[block.a + k] = (float(t0), float(t1))
    return _fill(times, script_words, duration)


class WhisperAligner:
    """Callable: (audio, rate, script_words) -> [(t0, t1)] relative to the clip start."""

    def __init__(self, cfg: dict, models_dir):
        from faster_whisper import WhisperModel
        self.cfg = cfg
        self.model = WhisperModel(cfg["model"], device="cpu", compute_type=cfg["compute_type"],
                                  download_root=str(models_dir / "whisper"))

    def __call__(self, audio: np.ndarray, rate: int, script_words: list) -> list:
        target = self.cfg["rate"]
        n = int(len(audio) * target / rate)
        mono16k = np.interp(np.arange(n) / target, np.arange(len(audio)) / rate, audio).astype(np.float32)
        segments, _ = self.model.transcribe(mono16k, language=self.cfg["language"], word_timestamps=True,
                                            beam_size=self.cfg["beam_size"], vad_filter=False,
                                            initial_prompt=" ".join(script_words))
        heard = [(w.word, w.start, w.end) for s in segments for w in (s.words or [])]
        times = assign_times(script_words, heard, len(audio) / rate)
        if not plausible(times, self.cfg["max_words_per_second"]):
            raise ValueError(f"heard timings put {len(times)} words in {times[-1][1] - times[0][0]:.2f}s")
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
