"""Which topic CI works on next, and what it does with it. A topic's folder is its stage:
drafts -> queue -> (rendering, blender topics only, while the PC renders) -> done.

Standard library only: `python -m pipeline next` runs before the workflow installs anything.
"""
import json
from pathlib import Path

from . import jobs
from .gitbranch import Branch

VIDEO, BLENDER_JOB = "video", "blender-job"


def waiting(folder: Path) -> list:
    return sorted(p.parent for p in folder.glob("*/topic.json")) if folder.exists() else []


def rendered_ids(cfg, ids: list) -> set:
    """Which of these topics have a finished render waiting on the jobs branch."""
    if not ids:
        return set()                  # nothing is rendering: no need to ask the remote
    b = cfg["blender"]
    branch = Branch(cfg.root, b["remote"], b["jobs_branch"])
    branch.fetch()
    found = set()
    for topic_id in ids:
        raw = branch.read(jobs.job_file(b, topic_id))
        if raw and json.loads(raw)["status"] == jobs.RENDERED:
            found.add(topic_id)
    return found


def next_topic(cfg, rendered=rendered_ids):
    """A rendering topic whose render has arrived (it finishes work already started), else the
    first topic in the queue, else None."""
    rendering = waiting(cfg.path("rendering"))
    arrived = rendered(cfg, [p.name for p in rendering])
    for topic_dir in rendering:
        if topic_dir.name in arrived:
            return topic_dir
    queued = waiting(cfg.path("queue"))
    return queued[0] if queued else None


def stage(topic: dict, topic_dir: Path, cfg) -> str:
    """blender-job: hand the topic to the PC; video: make the video (a blender topic only once its
    render is in, which is when it waits in the rendering folder)."""
    if topic.get("format") == jobs.FORMAT and Path(topic_dir).resolve().parent != cfg.path("rendering").resolve():
        return BLENDER_JOB
    return VIDEO
