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
