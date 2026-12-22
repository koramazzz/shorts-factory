import numpy as np
import pytest

from types import SimpleNamespace

from pipeline.align import (WhisperAligner, fill_unheard, make_aligner, match_heard, normalize, plausible,
                            unheard_runs, whole_numbers)
from pipeline.tts import narrate


def assign_times(script, heard, duration):
    return fill_unheard(match_heard(script, heard), script, duration)


def test_normalize():
    assert normalize("Everest,") == "everest" and normalize("Twenty-four") == "twentyfour"


def test_matched_words_take_heard_times():
    script = "Mount Everest is tall.".split()
    heard = [("Mount", 0.1, 0.4), (" Everest", 0.4, 0.9), ("is", 0.95, 1.1), ("tall.", 1.1, 1.5)]
    assert assign_times(script, heard, 2.0) == [(0.1, 0.4), (0.4, 0.9), (0.95, 1.1), (1.1, 1.5)]


def test_unmatched_words_fill_between_neighbours():
    script = "squeezed into twenty-four centimeters".split()
    heard = [("squeezed", 0.0, 0.5), ("into", 0.5, 0.7), ("24", 0.7, 1.3), ("centimeters", 1.3, 2.0)]
    times = assign_times(script, heard, 2.5)
    assert times[2] == pytest.approx((0.7, 1.3))
    assert times[3] == (1.3, 2.0)


def test_unmatched_edges_use_clip_bounds_and_stay_ordered():
    script = "uh hello world again".split()
    heard = [("hello", 1.0, 1.4)]
    times = assign_times(script, heard, 3.0)
    assert times[0][0] == 0.0 and times[0][1] == pytest.approx(1.0)
    assert times[1] == (1.0, 1.4)
    assert times[-1][1] == pytest.approx(3.0)
    starts = [t[0] for t in times]
    assert starts == sorted(starts)


def test_nothing_heard_spreads_over_the_clip():
    times = assign_times(["a", "bb"], [], 1.0)
    assert times[0][0] == 0 and times[-1][1] == pytest.approx(1.0)


def test_plausible_accepts_normal_speech():
    times = [(0.3 * i, 0.3 * i + 0.25) for i in range(24)]          # about 3 words a second
    assert plausible(times, 6)


def test_plausible_rejects_words_squeezed_together():
    times = [(0.25 + 0.002 * i, 0.252 + 0.002 * i) for i in range(23)] + [(0.3, 1.0)]
    assert not plausible(times, 6)


def test_plausible_rejects_no_words_or_no_time():
    assert not plausible([], 6)
    assert not plausible([(1.0, 1.0)], 6)


def test_unheard_runs_mark_consecutive_missing_words():
    t = (0.0, 0.1)
    assert unheard_runs([None, None, t, None, t, None]) == [(0, 2), (3, 4), (5, 6)]
    assert unheard_runs([t, t]) == []


def test_match_heard_leaves_missed_words_empty():
    script = "And it is not empty. All of it is filled with ice.".split()
    heard = [("All", 0.0, 0.3), ("of", 0.3, 0.4), ("it", 0.4, 0.5), ("is", 0.5, 0.6), ("filled", 0.6, 1.2),
             ("with", 1.2, 1.4), ("ice.", 1.4, 3.0)]
    known = match_heard(script, heard)
    assert known[:5] == [None] * 5 and known[5] == (0.0, 0.3)
    assert unheard_runs(known) == [(0, 5)]


def test_plausible_rejects_a_missed_sentence_squeezed_before_the_next():
    # ice-canyon: the recogniser skipped "And it is not empty." and put "All" at the clip start, so
    # those five words got no time while the clip as a whole looked like normal speech.
    script = "And it is not empty. All of it is filled with ice.".split()
    heard = [("All", 0.0, 0.3), ("of", 0.3, 0.4), ("it", 0.4, 0.5), ("is", 0.5, 0.6), ("filled", 0.6, 1.2),
             ("with", 1.2, 1.4), ("ice.", 1.4, 3.0)]
    known = match_heard(script, heard)
    times = fill_unheard(known, script, 3.04)
    assert plausible(times, 6)
    assert not plausible(times, 6, unheard_runs(known))


class HeardModel:
    """Stands in for faster-whisper: hears the given (word, start, end) list."""

    def __init__(self, heard):
        self.heard = heard

    def transcribe(self, audio, **kwargs):
        words = [SimpleNamespace(word=w, start=t0, end=t1) for w, t0, t1 in self.heard]
        return [SimpleNamespace(words=words)], None


def whisper_aligner(cfg, heard):
    aligner = WhisperAligner.__new__(WhisperAligner)
    aligner.cfg, aligner.model = cfg["align"], HeardModel(heard)
    return aligner


def test_whisper_aligner_rejects_a_missed_sentence(cfg):
    script = "And it is not empty. All of it is filled with ice.".split()
    heard = [("All", 0.0, 0.3), ("of", 0.3, 0.4), ("it", 0.4, 0.5), ("is", 0.5, 0.6), ("filled", 0.6, 1.2),
             ("with", 1.2, 1.4), ("ice.", 1.4, 3.0)]
    with pytest.raises(ValueError, match="And it is not empty."):
        aligner = whisper_aligner(cfg, heard)
        aligner.times(aligner.hear(np.zeros(3000, dtype=np.float32), 1000, script), script, 3.0)


def test_whisper_aligner_returns_heard_times(cfg):
    script = "Mount Everest is tall.".split()
    heard = [("Mount", 0.1, 0.4), (" Everest", 0.4, 0.9), ("is", 0.95, 1.1), ("tall.", 1.1, 1.5)]
    aligner = whisper_aligner(cfg, heard)
    times = aligner.times(aligner.hear(np.zeros(2000, dtype=np.float32), 1000, script), script, 2.0)
    assert times == [(0.1, 0.4), (0.4, 0.9), (0.95, 1.1), (1.1, 1.5)]


def test_plausible_accepts_a_misheard_word_with_room():
    script = "squeezed into twenty-four centimeters".split()
    heard = [("squeezed", 0.0, 0.5), ("into", 0.5, 0.7), ("24", 0.7, 1.3), ("centimeters", 1.3, 2.0)]
    known = match_heard(script, heard)
    assert plausible(fill_unheard(known, script, 2.5), 6, unheard_runs(known))


def test_make_aligner_disabled(tmp_path):
    assert make_aligner({"enabled": False}, tmp_path) is None


class Engine:
    def speak(self, text, take=0):
        return np.ones(1000, dtype=np.float32), 1000


def test_narrate_uses_aligner_with_lead_offset(cfg, recogniser):
    heard = [("one", 0.1, 0.4), ("two", 0.5, 0.9)]
    n = narrate(cfg, [{"text": "one two"}], engine=Engine(), aligner=recogniser([heard]))
    lead = cfg["voice"]["lead_in"]
    assert n.scenes[0]["words"][1] == {"w": "two", "t0": round(lead + 0.5, 3), "t1": round(lead + 0.9, 3)}


def test_narrate_falls_back_when_alignment_fails(cfg, recogniser):
    class Implausible(recogniser):
        def times(self, heard, script_words, duration):
            raise ValueError("heard timings exceed 6 words a second")

    n = narrate(cfg, [{"text": "one two"}], engine=Engine(), aligner=Implausible())
    assert [w["w"] for w in n.scenes[0]["words"]] == ["one", "two"]


def test_narrate_estimates_when_listening_fails(cfg, recogniser):
    class Broken(recogniser):
        def hear(self, audio, rate, script_words):
            raise RuntimeError("model crashed")

    n = narrate(cfg, [{"text": "one two"}], engine=Engine(), aligner=Broken())
    assert [w["w"] for w in n.scenes[0]["words"]] == ["one", "two"]


def test_a_number_cut_at_its_point_is_put_back_together():
    heard = [(" a", 0.0, 0.1), (" 122", 0.2, 0.9), (".9", 0.9, 1.6), (" mph", 1.6, 2.0), (" 1", 2.1, 2.2), (",000.", 2.2, 2.9),
             (" .5", 3.0, 3.2)]
    assert whole_numbers(heard) == [(" a", 0.0, 0.1), (" 122.9", 0.2, 1.6), (" mph", 1.6, 2.0), (" 1,000.", 2.1, 2.9),
                                    (" .5", 3.0, 3.2)]
