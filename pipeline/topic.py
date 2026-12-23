"""Reads and validates a topic.json: the script, scene ids and b-roll requests for one video."""
import json
from pathlib import Path

from .align import normalize
from .config import load_config
from .jobs import FORMAT as BLENDER
from .merge import deep_merge

REQUIRED_TOPIC = ("id", "title", "description", "overlay", "scenes", "sources")
REQUIRED_SCENE = ("id", "text", "highlight")
BROLL_PROVIDERS = ("nasa", "pixabay", "generated")
BROLL_KINDS = ("image", "video")
ENDINGS = ("loop", "follow")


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
    if not isinstance(topic.get("overrides", {}), dict):
        raise TopicError("overrides must be an object")
    pronounce = topic.get("pronounce", {})
    if not isinstance(pronounce, dict) or not all(isinstance(v, str) and v for v in pronounce.values()):
        raise TopicError("pronounce must map script words to how the voice should read them")
    if topic.get("ending", ENDINGS[0]) not in ENDINGS:
        raise TopicError(f"unknown ending {topic['ending']!r}; use one of {ENDINGS}")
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
        if "broll" in scene and "shots" in scene:
            raise TopicError(f"{scene['id']}: use either broll or shots, not both")
        if "broll" in scene:
            _check_broll(scene["id"], scene["broll"])
        _check_shots(scene)
        for g in scene.get("graphics", []) + [g for s in scene.get("shots", []) for g in s.get("graphics", [])]:
            if not g.get("kind"):
                raise TopicError(f"{scene['id']}: every graphic needs a kind")
        if topic.get("format") == BLENDER and any(shot_requests(scene)):
            raise TopicError(f"{scene['id']}: a blender topic takes no footage; its render is the background")
    return topic


def check_blender_scene(topic: dict, scenes_dir: Path) -> None:
    """A blender topic needs its scene module, <scenes_dir>/<id>.py."""
    if topic.get("format") == BLENDER and not (Path(scenes_dir) / f"{topic['id']}.py").exists():
        raise TopicError(f"blender topic {topic['id']!r} has no scene module {Path(scenes_dir) / topic['id']}.py")


def check_profile(topic: dict, profiles: dict) -> None:
    if topic.get("profile", next(iter(profiles))) not in profiles:
        raise TopicError(f"unknown profile {topic['profile']!r}; use one of {sorted(profiles)}")


def _check_shots(scene: dict) -> None:
    """A scene may be cut into shots; every shot after the first starts on a word of the script."""
    script = [normalize(w) for w in scene["text"].split()]
    cursor = 0
    for i, shot in enumerate(scene.get("shots", [])):
        if "broll" in shot:
            _check_broll(scene["id"], shot["broll"])
        if i == 0:
            continue
        if not shot.get("word"):
            raise TopicError(f"{scene['id']}: shot {i} needs the word it starts on")
        at = find_phrase(script, shot["word"], cursor)
        if at is None:
            raise TopicError(f"{scene['id']}: shot {i} word {shot['word']!r} is not in the script after shot {i - 1}")
        cursor = at + 1


def find_phrase(script_words: list, phrase: str, start: int = 0):
    """Index of the first script word where phrase begins, at or after start (words normalised)."""
    target = [normalize(w) for w in phrase.split()]
    for i in range(start, len(script_words) - len(target) + 1):
        if script_words[i:i + len(target)] == target:
            return i
    return None


def shot_requests(scene: dict) -> list:
    """The footage a scene asks for, one entry per shot (None for a shot without footage)."""
    if "shots" in scene:
        return [s.get("broll") for s in scene["shots"]]
    return [scene["broll"]] if "broll" in scene else []


def apply_scene_overrides(scenes: list, overrides: dict) -> list:
    """Merge per-scene changes by scene id; a null value removes that key from the scene."""
    unknown = set(overrides) - {s["id"] for s in scenes}
    if unknown:
        raise TopicError(f"scene_overrides name unknown scenes {sorted(unknown)}")
    out = []
    for scene in scenes:
        change = overrides.get(scene["id"], {})
        merged = deep_merge(scene, {k: v for k, v in change.items() if v is not None})
        out.append({k: v for k, v in merged.items() if change.get(k, 0) is not None})
    return out


def find_topic(topics_root: Path, topic_id: str) -> Path:
    """A topic lives in one of the stage folders (queue, done); find it by id wherever it is now."""
    found = [d / topic_id for d in sorted(topics_root.iterdir()) if (d / topic_id / "topic.json").exists()]
    if not found:
        raise TopicError(f"base topic {topic_id!r} not found under {topics_root}")
    return found[0]


def resolve(raw: dict, topic_dir: Path) -> dict:
    """A variant names a base topic by id and lists only what it changes."""
    if "base" not in raw:
        return raw
    base_dir = find_topic(Path(topic_dir).resolve().parent.parent, raw["base"])
    base = resolve(json.loads((base_dir / "topic.json").read_text()), base_dir)
    variant = {k: v for k, v in raw.items() if k not in ("base", "scene_overrides")}
    topic = deep_merge(base, variant)
    topic["scenes"] = apply_scene_overrides(topic["scenes"], raw.get("scene_overrides", {}))
    return topic


def load_topic(topic_dir: Path) -> dict:
    topic = validate(resolve(json.loads((Path(topic_dir) / "topic.json").read_text()), topic_dir))
    cfg = load_config()
    check_profile(topic, cfg["profiles"])
    check_blender_scene(topic, cfg.path("blender_scenes"))
    return topic
