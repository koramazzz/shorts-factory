import numpy as np
import pytest

from pipeline import ambience
from pipeline.config import load_config

RATE = 8000
CFG = load_config()["ambience"]


def scene(sounds, start=0.0):
    words = [{"w": "He", "t0": 0.2, "t1": 0.4}, {"w": "kicks.", "t0": 1.0, "t1": 1.4}, {"w": "Good.", "t0": 1.5, "t1": 1.9}]
    return {"id": "s", "sounds": sounds}, {"id": "s", "start": start, "duration": 2.0, "words": words}


def lay(*scenes):
    topic, timed = zip(*scenes)
    return ambience.track({"scenes": topic}, {"scenes": timed}, CFG, 2 * RATE * len(scenes), RATE)


@pytest.mark.parametrize("kind", ambience.KINDS)
def test_every_kind_sounds_and_stays_within_its_level(kind):
    out = lay(scene([{"kind": kind}]))
    assert 0.2 * CFG[kind]["gain"] < np.abs(out).max() <= 1.6 * CFG[kind]["gain"]


def test_a_sound_covers_its_words_only():
    out = lay(scene([{"kind": "wind", "word": "kicks", "untilWord": "good"}]))
    assert not out[:int(1.0 * RATE)].any() and not out[int(1.5 * RATE):].any() and out[int(1.25 * RATE) - 40:int(1.25 * RATE) + 40].any()


def test_a_word_that_is_not_spoken_is_an_error():
    with pytest.raises(ValueError, match="no word"):
        lay(scene([{"kind": "wind", "word": "tractor"}]))


def test_a_sound_that_plays_on_does_not_dip_at_the_scene_change():
    out = lay(scene([{"kind": "crowd"}]), scene([{"kind": "crowd"}], start=2.0))
    level = lambda a, b: np.sqrt(np.mean(out[int(a * RATE):int(b * RATE)] ** 2))
    assert level(1.9, 2.1) > 0.4 * level(1.0, 1.5)
