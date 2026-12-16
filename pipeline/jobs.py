"""Blender render jobs: what CI hands to the owner's PC, and how the PC's worker takes them.

A job is <jobs_dir>/<id>.json on the jobs branch (config blender.jobs_branch): the topic, the channel
config to narrate it with, the scene module and the commit to render it with. The worker narrates it
(the PC's speech engine), renders the scene timed to that narration, and pushes the clip with the
narration and its timeline beside it, <id>/ on the clips branch, so CI mixes exactly the audio the
animation was timed to. Its status moves
    queued -> claimed -> rendered -> composing
(composing: CI took the render to make the video). A claim is taken again when it has gone stale
(not finished within the claim timeout: the PC restarted mid-render) or when it is this very worker's
own (the worker is idle again, so that render died), until max_attempts claims were made; a job whose
narration or render fails goes back to queued, or to failed after its last attempt. Standard library
only: the worker on the PC imports this too.
"""
from datetime import datetime, timedelta, timezone

from .merge import deep_merge

FORMAT = "blender"       # the topic format whose background is rendered through these jobs
NARRATION_CONFIG = ("voice", "align", "shots")   # the config sections narration and its timeline read
QUEUED, CLAIMED, RENDERED, COMPOSING, FAILED = "queued", "claimed", "rendered", "composing", "failed"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def stamp(when: datetime) -> str:
    return when.astimezone(timezone.utc).isoformat(timespec="seconds")


def parse(text: str) -> datetime:
    return datetime.fromisoformat(text)


# ---- where things live ----

def job_file(blender_cfg: dict, topic_id: str) -> str:
    return f"{blender_cfg['jobs_dir']}/{topic_id}.json"


def narration_file(blender_cfg: dict, topic_id: str) -> str:
    return f"{topic_id}/{blender_cfg['narration_name']}"


def timeline_file(blender_cfg: dict, topic_id: str) -> str:
    return f"{topic_id}/{blender_cfg['timeline_name']}"


def clip_file(blender_cfg: dict, topic_id: str) -> str:
    return f"{topic_id}/{blender_cfg['clip_name']}"


def frame_count(job: dict) -> int:
    """Frames in the job's video (frame f shows second f / fps), as the Blender side counts them."""
    return round(job["timeline"]["total"] * job["video"]["fps"])


def narration_config(cfg: dict) -> dict:
    """The channel config a job is narrated with: blender topics' own narration settings
    (blender.narration, e.g. their speech engine) over the rest."""
    merged = deep_merge(cfg, cfg["blender"]["narration"])
    return {k: merged[k] for k in NARRATION_CONFIG}


# ---- state ----

def new_job(topic: dict, scene: str, commit: str, config: dict, video: dict, render: dict, when: datetime) -> dict:
    """scene: the scene module's path from the repository root; commit: the code to render it with;
    config: what to narrate it with (narration_config). The timeline comes with the narration."""
    return {"id": topic["id"], "status": QUEUED, "scene": scene, "commit": commit, "created": stamp(when),
            "attempts": 0, "worker": None, "claimed_at": None, "finished_at": None, "error": None, "clip": None,
            "video": {k: video[k] for k in ("width", "height", "fps")}, "render": render, "topic": topic,
            "config": config, "timeline": None}


def narrated(job: dict, timeline: dict) -> dict:
    return {**job, "timeline": timeline}


def _stale(job: dict, when: datetime, worker: str, timeout: timedelta) -> bool:
    return job["worker"] == worker or when - parse(job["claimed_at"]) > timeout


def takeable(job: dict, when: datetime, worker: str, timeout: timedelta, max_attempts: int) -> bool:
    if job["attempts"] >= max_attempts:
        return False
    if job["status"] == QUEUED:
        return True
    return job["status"] == CLAIMED and _stale(job, when, worker, timeout)


def abandoned(job: dict, when: datetime, worker: str, timeout: timedelta, max_attempts: int) -> bool:
    """A stale claim with no attempts left: it will never finish and should be marked failed."""
    return (job["status"] == CLAIMED and job["attempts"] >= max_attempts
            and _stale(job, when, worker, timeout))


def pick(jobs: list, when: datetime, worker: str, timeout: timedelta, max_attempts: int):
    """The oldest job this worker may take now, or None."""
    ready = [j for j in jobs if takeable(j, when, worker, timeout, max_attempts)]
    return min(ready, key=lambda j: (j["created"], j["id"]), default=None)


def claim(job: dict, worker: str, when: datetime) -> dict:
    return {**job, "status": CLAIMED, "worker": worker, "claimed_at": stamp(when), "attempts": job["attempts"] + 1,
            "error": None}


def rendered(job: dict, when: datetime, clip_path: str, clip_ref: str, seconds: float) -> dict:
    """clip_ref: the clips-branch commit holding the render, so CI fetches exactly this file."""
    return {**job, "status": RENDERED, "finished_at": stamp(when), "error": None,
            "clip": {"path": clip_path, "ref": clip_ref, "render_seconds": round(seconds, 1)}}


def failed(job: dict, when: datetime, error: str, max_attempts: int) -> dict:
    status = FAILED if job["attempts"] >= max_attempts else QUEUED
    return {**job, "status": status, "finished_at": stamp(when), "error": error}


def composing(job: dict, when: datetime) -> dict:
    return {**job, "status": COMPOSING, "composed_at": stamp(when)}
