import pytest

from pipeline.assets import Asset
from pipeline.timeline import broll_window, build, resolve_fx

TIMING = [{"start": 0, "duration": 3.0, "words": []}, {"start": 3.0, "duration": 4.0, "words": []}]
ASSET = Asset("image", "/x.jpg", "X", "https://x", "nasa")


def test_broll_window_open_end_and_clamp():
    assert broll_window({"window": [1, None]}, 4) == [1, 4]
    assert broll_window({"window": [0, 9]}, 4) == [0, 4]
    assert broll_window({}, 4) == [0, 4]


def test_resolve_fx_broll_end():
    assert resolve_fx([{"type": "pop", "at": "broll_end"}], [0, 1.5]) == [{"type": "pop", "at": 1.5}]
    assert resolve_fx([{"type": "pop", "at": "broll_end"}], None) == []
    assert resolve_fx([{"type": "pop", "at": 0.2}], None) == [{"type": "pop", "at": 0.2}]


def test_build_with_and_without_footage(topic):
    tl = build(topic, TIMING, [None, ASSET])
    a, b = tl["scenes"]
    assert a["broll"] is None and a["fx"] == []                  # first scene: no default pop
    assert b["broll"] == {"kind": "image", "path": "/x.jpg", "window": [0, 1.5], "start": None}
    assert b["fx"] == [{"type": "whoosh_in", "at": 1.5}]
    assert tl["total"] == pytest.approx(7.0)
    assert a["highlight"] == ["world."]


def test_build_drops_transition_when_footage_missing(topic):
    tl = build(topic, TIMING, [None, None])
    assert tl["scenes"][1]["broll"] is None
    assert tl["scenes"][1]["fx"] == []


def test_default_fx_after_first_scene(topic):
    del topic["scenes"][1]["fx"]
    tl = build(topic, TIMING, [None, None])
    assert tl["scenes"][1]["fx"] == [{"type": "pop", "at": 0}]


def test_graphics_pass_through(topic):
    topic["scenes"][0]["graphics"] = [{"kind": "tag", "text": "Hi"}]
    tl = build(topic, TIMING, [None, None])
    assert tl["scenes"][0]["graphics"] == [{"kind": "tag", "text": "Hi"}]
    assert tl["scenes"][1]["graphics"] == []
