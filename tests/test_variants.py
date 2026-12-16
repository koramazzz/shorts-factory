import json

import pytest

from pipeline.config import Config
from pipeline.merge import deep_merge
from pipeline.topic import TopicError, apply_scene_overrides, load_topic


def test_deep_merge_nested_and_replace():
    base = {"a": {"x": 1, "y": 2}, "l": [1, 2], "k": 1}
    out = deep_merge(base, {"a": {"y": 3}, "l": [9], "n": None})
    assert out == {"a": {"x": 1, "y": 3}, "l": [9], "k": 1, "n": None}
    assert base["a"]["y"] == 2                                  # base untouched


def test_config_merged_keeps_root(cfg):
    m = cfg.merged({"voice": {"engines": {"kokoro": {"voice": "bm_george"}}}})
    assert isinstance(m, Config) and m.root == cfg.root
    kokoro = m["voice"]["engines"]["kokoro"]
    assert kokoro["voice"] == "bm_george" and kokoro["speed"] == cfg["voice"]["engines"]["kokoro"]["speed"]


def test_scene_overrides_merge_and_delete():
    scenes = [{"id": "a", "text": "x", "broll": {"q": 1}}, {"id": "b", "text": "y"}]
    out = apply_scene_overrides(scenes, {"a": {"broll": None, "graphics": [{"kind": "tag"}]}, "b": {"text": "z"}})
    assert out[0] == {"id": "a", "text": "x", "graphics": [{"kind": "tag"}]}
    assert out[1]["text"] == "z"


def test_scene_overrides_reject_unknown_scene():
    with pytest.raises(TopicError):
        apply_scene_overrides([{"id": "a"}], {"zz": {}})


def write(path, data):
    path.mkdir(parents=True)
    (path / "topic.json").write_text(json.dumps(data))


def test_variant_inherits_from_base_wherever_it_lives(tmp_path, topic):
    write(tmp_path / "done" / "t", topic)
    write(tmp_path / "queue" / "v", {"base": "t", "id": "v", "overrides": {"voice": {"voice": "af_heart"}},
                                    "scene_overrides": {"a": {"text": "Changed."}}})
    v = load_topic(tmp_path / "queue" / "v")
    assert v["id"] == "v" and v["title"] == topic["title"]
    assert v["overrides"] == {"voice": {"voice": "af_heart"}}
    assert v["scenes"][0]["text"] == "Changed." and v["scenes"][1] == topic["scenes"][1]
    assert "base" not in v and "scene_overrides" not in v


def test_variant_of_a_variant(tmp_path, topic):
    write(tmp_path / "done" / "t", topic)
    write(tmp_path / "queue" / "v1", {"base": "t", "id": "v1", "overlay": "doc"})
    write(tmp_path / "queue" / "v2", {"base": "v1", "id": "v2"})
    v2 = load_topic(tmp_path / "queue" / "v2")
    assert v2["id"] == "v2" and v2["overlay"] == "doc"


def test_missing_base(tmp_path):
    write(tmp_path / "queue" / "v", {"base": "nope", "id": "v"})
    with pytest.raises(TopicError):
        load_topic(tmp_path / "queue" / "v")


def test_graphics_need_a_kind(topic):
    from pipeline.topic import validate
    topic["scenes"][0]["graphics"] = [{"text": "x"}]
    with pytest.raises(TopicError):
        validate(topic)


def test_overrides_must_be_an_object(topic):
    from pipeline.topic import validate
    topic["overrides"] = []
    with pytest.raises(TopicError):
        validate(topic)
