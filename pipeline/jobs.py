"""Blender render jobs: what CI hands to the owner's PC, and how the PC's worker takes them.

A job is <jobs_dir>/<id>.json on the jobs branch (config blender.jobs_branch), with the narration
it was timed to at <jobs_dir>/<id>.flac beside it. Its status moves
    queued -> claimed -> rendered -> composing
(composing: CI took the render to make the video). A claim is taken again when it has gone stale
(not finished within the claim timeout: the PC restarted mid-render) or when it is this very worker's
own (the worker is idle again, so that render died), until max_attempts claims were made; a render
that fails goes back to queued, or to failed after its last attempt. Standard library only: the
worker on the PC imports this too.
"""
from datetime import datetime, timedelta, timezone

FORMAT = "blender"       # the topic format whose background is rendered through these jobs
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
    return f"{blender_cfg['jobs_dir']}/{topic_id}.flac"


def clip_file(blender_cfg: dict, topic_id: str) -> str:
    return f"{topic_id}/{blender_cfg['clip_name']}"


def frame_count(job: dict) -> int:
    """Frames in the job's video (frame f shows second f / fps), as the Blender side counts them."""
    return round(job["timeline"]["total"] * job["video"]["fps"])


# ---- state ----

def new_job(topic_id: str, scene: str, commit: str, timeline: dict, video: dict, render: dict, when: datetime) -> dict:
    """scene: the scene module's path from the repository root; commit: the code to render it with."""
    return {"id": topic_id, "status": QUEUED, "scene": scene, "commit": commit, "created": stamp(when),
            "attempts": 0, "worker": None, "claimed_at": None, "finished_at": None, "error": None, "clip": None,
            "video": {k: video[k] for k in ("width", "height", "fps")}, "render": render, "timeline": timeline}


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
