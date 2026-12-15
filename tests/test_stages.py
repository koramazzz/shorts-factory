import json

from pipeline import stages


def add_topic(folder, topic_id, fmt="3d"):
    (folder / topic_id).mkdir(parents=True)
    (folder / topic_id / "topic.json").write_text(json.dumps({"id": topic_id, "format": fmt}))
    return folder / topic_id


def test_next_is_the_first_queued_topic(cfg):
    add_topic(cfg.path("queue"), "b")
    add_topic(cfg.path("queue"), "a")
    assert stages.next_topic(cfg, lambda c, ids: set()) == cfg.path("queue") / "a"


def test_next_prefers_a_render_that_arrived(cfg):
    add_topic(cfg.path("queue"), "a")
    add_topic(cfg.path("rendering"), "r1", "blender")
    add_topic(cfg.path("rendering"), "r2", "blender")
    assert stages.next_topic(cfg, lambda c, ids: {"r2"}) == cfg.path("rendering") / "r2"


def test_next_skips_renders_still_on_the_pc(cfg):
    add_topic(cfg.path("rendering"), "r", "blender")
    asked = []
    assert stages.next_topic(cfg, lambda c, ids: asked.append(ids) or set()) is None
    assert asked == [["r"]]


def test_next_with_nothing_anywhere(cfg):
    assert stages.next_topic(cfg, lambda c, ids: set()) is None


def test_rendered_ids_does_not_ask_the_remote_without_rendering_topics(cfg):
    assert stages.rendered_ids(cfg, []) == set()       # cfg.root is no git repository: any git call fails


def test_a_queued_blender_topic_becomes_a_job(cfg):
    topic_dir = add_topic(cfg.path("queue"), "a", "blender")
    assert stages.stage({"format": "blender"}, topic_dir, cfg) == stages.BLENDER_JOB


def test_a_rendering_blender_topic_becomes_a_video(cfg):
    topic_dir = add_topic(cfg.path("rendering"), "a", "blender")
    assert stages.stage({"format": "blender"}, topic_dir, cfg) == stages.VIDEO


def test_other_formats_are_videos(cfg):
    topic_dir = add_topic(cfg.path("queue"), "a")
    assert stages.stage({"format": "3d"}, topic_dir, cfg) == stages.VIDEO
