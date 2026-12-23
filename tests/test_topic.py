from pathlib import Path

import pytest

from pipeline.config import load_config
from pipeline.topic import TopicError, check_blender_scene, check_profile, load_topic, validate

ROOT = Path(__file__).resolve().parent.parent


def test_valid_topic_passes(topic):
    assert validate(topic) is topic


@pytest.mark.parametrize("key", ["id", "title", "description", "overlay", "scenes", "sources"])
def test_missing_topic_key(topic, key):
    del topic[key]
    with pytest.raises(TopicError):
        validate(topic)


@pytest.mark.parametrize("ending", ["loop", "follow"])
def test_known_ending_passes(topic, ending):
    topic["ending"] = ending
    assert validate(topic) is topic


def test_unknown_ending(topic):
    topic["ending"] = "Loop"
    with pytest.raises(TopicError, match="ending"):
        validate(topic)


def test_pronounce_map_passes(topic):
    topic["pronounce"] = {"1883": "eighteen eighty-three"}
    assert validate(topic) is topic


@pytest.mark.parametrize("pronounce", [["1883"], {"1883": ""}, {"1883": 1883}])
def test_bad_pronounce_map(topic, pronounce):
    topic["pronounce"] = pronounce
    with pytest.raises(TopicError, match="pronounce"):
        validate(topic)


def test_generated_broll_is_a_known_provider(topic):
    topic["scenes"][1]["broll"] = {"provider": "generated", "kind": "video", "query": "a prompt",
                                   "id": "t/b.mp4"}
    assert validate(topic) is topic


def test_no_scenes(topic):
    topic["scenes"] = []
    with pytest.raises(TopicError):
        validate(topic)


def test_duplicate_scene_id(topic):
    topic["scenes"][1]["id"] = "a"
    with pytest.raises(TopicError, match="duplicate"):
        validate(topic)


def test_scene_missing_text(topic):
    del topic["scenes"][0]["text"]
    with pytest.raises(TopicError):
        validate(topic)


@pytest.mark.parametrize("field,value", [("provider", "youtube"), ("kind", "gif"), ("query", "")])
def test_bad_broll(topic, field, value):
    topic["scenes"][1]["broll"][field] = value
    with pytest.raises(TopicError):
        validate(topic)


@pytest.mark.parametrize("window", [[-1, 2], [2, 2], [3, 1]])
def test_bad_broll_window(topic, window):
    topic["scenes"][1]["broll"]["window"] = window
    with pytest.raises(TopicError):
        validate(topic)


def test_open_ended_window_is_valid(topic):
    topic["scenes"][1]["broll"]["window"] = [1.0, None]
    validate(topic)


def queued_and_done_topics() -> list:
    """Drafts are work in progress (a fresh claim may hold only an id), so only these must be whole."""
    cfg = load_config()
    return [p for stage in ("queue", "done") for p in cfg.path(stage).glob("*/topic.json")]


def test_every_queued_and_done_topic_is_valid():
    topics = queued_and_done_topics()
    assert topics
    for path in topics:
        load_topic(path.parent)


def test_every_topic_has_an_overlay_module():
    for path in queued_and_done_topics():
        overlay = load_topic(path.parent)["overlay"]
        assert (ROOT / "renderer" / "scenes" / f"{overlay}.js").exists(), overlay


def blender_topic(topic):
    del topic["scenes"][1]["broll"]
    return {**topic, "format": "blender"}


def test_blender_topic_without_footage_passes(topic):
    t = blender_topic(topic)
    assert validate(t) is t


def test_blender_topic_takes_no_footage(topic):
    with pytest.raises(TopicError, match="no footage"):
        validate({**topic, "format": "blender"})


def test_blender_topic_needs_its_scene_module(topic, tmp_path):
    t = blender_topic(topic)
    with pytest.raises(TopicError, match="scene module"):
        check_blender_scene(t, tmp_path)
    (tmp_path / "t.py").write_text("def build(timing): pass\n")
    check_blender_scene(t, tmp_path)
    check_blender_scene(topic, tmp_path / "missing")          # other formats need none


# ---- profiles ----

def test_a_topic_takes_its_profile_and_then_its_own_overrides():
    base = load_config()
    long = base.for_topic({"profile": "long", "overrides": {"video": {"crf": 1}}})
    assert (long["video"]["width"], long["video"]["height"]) == (1920, 1080)
    assert long["video"]["crf"] == 1 and long["video"]["fps"] == base["video"]["fps"]
    assert base.for_topic({}).data == base.data


def test_an_unknown_profile_is_refused():
    with pytest.raises(TopicError, match="unknown profile"):
        check_profile({"profile": "square"}, {"long": {}})
    check_profile({"profile": "long"}, {"long": {}})
    check_profile({}, {"long": {}})
