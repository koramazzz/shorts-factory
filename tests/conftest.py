import copy

import pytest

from pipeline.config import Config, load_config


@pytest.fixture
def cfg(tmp_path):
    real = load_config()
    return Config(copy.deepcopy(real.data), tmp_path)


@pytest.fixture
def topic():
    return {
        "id": "t", "title": "T", "description": "D", "overlay": "t",
        "sources": [{"claim": "c", "source": "s", "url": "https://example.org"}],
        "scenes": [
            {"id": "a", "text": "Hello there world.", "highlight": ["world."]},
            {"id": "b", "text": "Second line.", "highlight": [],
             "broll": {"provider": "nasa", "kind": "image", "query": "earth", "window": [0, 1.5]},
             "fx": [{"type": "whoosh_in", "at": "broll_end"}]},
        ],
    }


class FakeRecogniser:
    """Stands in for align.WhisperAligner. Hears each take's words from `takes` in turn ([(word, t0,
    t1)] lists), then the script itself spread over the clip; times the script words on what it heard."""

    def __init__(self, takes=()):
        self.takes = list(takes)

    def hear(self, audio, rate, script_words):
        if self.takes:
            return self.takes.pop(0)
        step = len(audio) / rate / len(script_words)
        return [(w, i * step, (i + 1) * step) for i, w in enumerate(script_words)]

    def times(self, heard, script_words, duration):
        from pipeline.align import fill_unheard, match_heard
        return fill_unheard(match_heard(script_words, heard), script_words, duration)


@pytest.fixture
def recogniser():
    return FakeRecogniser
