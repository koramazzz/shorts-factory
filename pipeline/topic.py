"""Reads and validates a topic.json: the script, scene ids and b-roll requests for one video."""
import json
from pathlib import Path

REQUIRED_TOPIC = ("id", "title", "description", "overlay", "scenes", "sources")
REQUIRED_SCENE = ("id", "text", "highlight")
BROLL_PROVIDERS = ("nasa", "pixabay")
BROLL_KINDS = ("image", "video")


class TopicError(ValueError):
    pass


def _check_broll(scene_id: str, broll: dict) -> None:
    if broll["provider"] not in BROLL_PROVIDERS:
        raise TopicError(f"{scene_id}: unknown b-roll provider {broll['provider']!r}")
    if broll["kind"] not in BROLL_KINDS:
        raise TopicError(f"{scene_id}: unknown b-roll kind {broll['kind']!r}")
    if not broll.get("query"):
        raise TopicError(f"{scene_id}: b-roll needs a query")
    start, end = broll.get("window", [0, None])
    if start < 0 or (end is not None and end <= start):
        raise TopicError(f"{scene_id}: b-roll window must be [start >= 0, end > start or null]")


def validate(topic: dict) -> dict:
    missing = [k for k in REQUIRED_TOPIC if k not in topic]
    if missing:
        raise TopicError(f"topic is missing {missing}")
    if not topic["scenes"]:
        raise TopicError("topic has no scenes")
    seen = set()
    for scene in topic["scenes"]:
        missing = [k for k in REQUIRED_SCENE if k not in scene]
        if missing:
            raise TopicError(f"scene {scene.get('id')!r} is missing {missing}")
        if scene["id"] in seen:
            raise TopicError(f"duplicate scene id {scene['id']!r}")
        seen.add(scene["id"])
        if "broll" in scene:
            _check_broll(scene["id"], scene["broll"])
    return topic


def load_topic(topic_dir: Path) -> dict:
    return validate(json.loads((Path(topic_dir) / "topic.json").read_text()))
