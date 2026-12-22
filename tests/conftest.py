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

    def __init__(self, takes=(), unhinted=()):
        """unhinted: what it hears, in turn, when it listens again without the script (default: the same)."""
        self.takes, self.unhinted, self.last = list(takes), list(unhinted), []

    def hear(self, audio, rate, script_words):
        if not script_words:
            return self.unhinted.pop(0) if self.unhinted else self.last
        if self.takes:
            self.last = self.takes.pop(0)
            return self.last
        step = len(audio) / rate / len(script_words)
        return [(w, i * step, (i + 1) * step) for i, w in enumerate(script_words)]

    def times(self, heard, script_words, duration):
        from pipeline.align import fill_unheard, match_heard
        return fill_unheard(match_heard(script_words, heard), script_words, duration)


@pytest.fixture
def recogniser():
    return FakeRecogniser
