import pytest

from pipeline.assets import Asset
from pipeline.timeline import broll_window, build, resolve_fx, shot_windows

TIMING = [{"start": 0, "duration": 3.0, "words": []}, {"start": 3.0, "duration": 4.0, "words": []}]
ASSET = Asset("image", "/x.jpg", "X", "https://x", "nasa")
CLIP = Asset("video", "/c.mp4", "C", "https://c", "pixabay")


def words(text, step=0.5):
    return [{"w": w, "t0": i * step, "t1": i * step + step} for i, w in enumerate(text.split())]


def test_broll_window_open_end_and_clamp():
    assert broll_window({"window": [1, None]}, 4) == [1, 4]
    assert broll_window({"window": [0, 9]}, 4) == [0, 4]
    assert broll_window({}, 4) == [0, 4]


def test_resolve_fx_broll_end():
    assert resolve_fx([{"type": "pop", "at": "broll_end"}], 1.5) == [{"type": "pop", "at": 1.5}]
    assert resolve_fx([{"type": "pop", "at": "broll_end"}], None) == []
    assert resolve_fx([{"type": "pop", "at": 0.2}], None) == [{"type": "pop", "at": 0.2}]


def test_single_broll_scene(topic):
    tl = build(topic, TIMING, [[], [ASSET]])
    a, b = tl["scenes"]
    assert a["shots"] == [] and a["fx"] == []                      # first scene: no default pop
    assert b["shots"] == [{"kind": "image", "path": "/x.jpg", "window": [0, 1.5], "start": None}]
    assert b["fx"] == [{"type": "whoosh_in", "at": 1.5}]
    assert tl["total"] == pytest.approx(7.0) and a["highlight"] == ["world."]


def test_transition_dropped_when_footage_missing(topic):
    tl = build(topic, TIMING, [[], [None]])
    assert tl["scenes"][1]["shots"] == [] and tl["scenes"][1]["fx"] == []


def test_default_fx_after_first_scene(topic):
    del topic["scenes"][1]["fx"]
    assert build(topic, TIMING, [[], [None]])["scenes"][1]["fx"] == [{"type": "pop", "at": 0}]


SHOT_SCENE = {"id": "s", "text": "Mount Everest is now tiny on the ball.", "highlight": [], "shots": [
    {"broll": {"provider": "pixabay", "kind": "video", "query": "everest"}},
    {"word": "tiny", "broll": {"provider": "pixabay", "kind": "video", "query": "pebble", "start": 3},
     "graphics": [{"kind": "stat", "value": 1, "at": 0.2}], "fx": "whoosh_in"},
    {"word": "the ball", "broll": {"provider": "pixabay", "kind": "video", "query": "ball"},
     "graphics": [{"kind": "tag", "text": "x", "until": 0.3}]},
]}


def test_shot_windows_start_on_their_words_with_lead():
    w = words(SHOT_SCENE["text"])                                   # "tiny" at 2.0, "the" at 3.0
    assert shot_windows(SHOT_SCENE, w, 5.0, 0.1) == [[0.0, 1.9], [1.9, 2.9], [2.9, 5.0]]


def test_shot_windows_never_go_backwards():
    w = words(SHOT_SCENE["text"], step=0.01)
    wins = shot_windows(SHOT_SCENE, w, 1.0, 0.5)
    assert [s for s, _ in wins] == sorted(s for s, _ in wins) and wins[0][0] == 0


def test_shot_scene_timeline(topic):
    topic["scenes"] = [SHOT_SCENE]
    timing = [{"start": 0, "duration": 5.0, "words": words(SHOT_SCENE["text"])}]
    tl = build(topic, timing, [[CLIP, None, CLIP]], cut_lead=0.1)
    s = tl["scenes"][0]
    assert [x["window"] for x in s["shots"]] == [[0.0, 1.9], [2.9, 5.0]]        # missing middle shot skipped
    assert s["graphics"] == [{"kind": "stat", "value": 1, "at": 2.1, "until": 2.9},
                             {"kind": "tag", "text": "x", "at": 2.9, "until": 3.2}]
    assert s["fx"] == [{"type": "whoosh_in", "at": 1.9}]


def test_shot_start_offset_carried(topic):
    topic["scenes"] = [SHOT_SCENE]
    timing = [{"start": 0, "duration": 5.0, "words": words(SHOT_SCENE["text"])}]
    s = build(topic, timing, [[None, CLIP, None]])["scenes"][0]
    assert s["shots"][0]["start"] == 3


def test_graphics_pass_through(topic):
    topic["scenes"][0]["graphics"] = [{"kind": "tag", "text": "Hi"}]
    tl = build(topic, TIMING, [[], [None]])
    assert tl["scenes"][0]["graphics"] == [{"kind": "tag", "text": "Hi"}]
    assert tl["scenes"][1]["graphics"] == []
