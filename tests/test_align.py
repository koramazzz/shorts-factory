import numpy as np
import pytest

from pipeline.align import assign_times, make_aligner, normalize, plausible
from pipeline.tts import narrate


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


def test_make_aligner_disabled(tmp_path):
    assert make_aligner({"enabled": False}, tmp_path) is None


class Engine:
    def create(self, text, voice, speed, lang):
        return np.ones(1000, dtype=np.float32), 1000


def test_narrate_uses_aligner_with_lead_offset(cfg):
    calls = []

    def aligner(audio, rate, words):
        calls.append(words)
        return [(0.1 * i, 0.1 * i + 0.05) for i in range(len(words))]

    n = narrate(cfg, [{"text": "one two"}], engine=Engine(), aligner=aligner)
    lead = cfg["voice"]["lead_in"]
    assert calls == [["one", "two"]]
    assert n.scenes[0]["words"][1] == {"w": "two", "t0": round(lead + 0.1, 3), "t1": round(lead + 0.15, 3)}


def test_narrate_falls_back_when_alignment_fails(cfg):
    def broken(audio, rate, words):
        raise RuntimeError("model crashed")

    n = narrate(cfg, [{"text": "one two"}], engine=Engine(), aligner=broken)
    assert [w["w"] for w in n.scenes[0]["words"]] == ["one", "two"]
