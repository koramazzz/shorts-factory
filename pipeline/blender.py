"""Blender-format videos are made in two halves around the owner's PC:

1. job(topic_dir): narration and timeline as for any video, handed to the PC as a render job on the
   jobs branch (the timeline, so the 3D animation can follow the narration word by word, and the
   narration itself, so the video is mixed with exactly the audio the animation was timed to).
2. rendered_timeline(topic, cfg): once the PC's worker has pushed the render to the clips branch,
   the job's timeline with the render as every scene's full-frame background, for build.render.
"""
import json
import logging
import subprocess
from pathlib import Path

import soundfile as sf

from . import jobs, timeline, tts
from .gitbranch import Branch
from .net import download
from .topic import shot_requests

log = logging.getLogger("pipeline")


def jobs_branch(cfg) -> Branch:
    b = cfg["blender"]
    return Branch(cfg.root, b["remote"], b["jobs_branch"])


def head_commit(root: Path) -> str:
    return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


def scene_module(cfg, topic_id: str) -> str:
    """The topic's scene module as a path from the repository root."""
    return (cfg.path("blender_scenes") / f"{topic_id}.py").relative_to(cfg.root).as_posix()


def job(topic: dict, cfg) -> dict:
    """Narrate the topic and hand its render job to the PC; returns the job."""
    log.info("narration")
    narration = tts.narrate(cfg, topic["scenes"], pronounce=topic.get("pronounce", {}))
    no_footage = [[None] * len(shot_requests(s)) for s in topic["scenes"]]
    tl = timeline.build(topic, narration.scenes, no_footage, cfg["shots"]["cut_lead"])
    b = cfg["blender"]
    new = jobs.new_job(topic["id"], scene_module(cfg, topic["id"]), head_commit(cfg.root), tl, cfg["video"],
                       b["render"], jobs.now_utc())

    out = cfg.path("out") / b["jobs_dir"]
    out.mkdir(parents=True, exist_ok=True)
    job_path, flac_path = out / f"{topic['id']}.json", out / f"{topic['id']}.flac"
    job_path.write_text(json.dumps(new, indent=1))
    sf.write(flac_path, narration.audio, narration.rate, format="FLAC", subtype="PCM_24")

    log.info("handing the job to the Blender PC (%s branch)", b["jobs_branch"])
    jobs_branch(cfg).update(lambda _: {jobs.job_file(b, topic["id"]): job_path, jobs.narration_file(b, topic["id"]): flac_path},
                            f"Queue the Blender render of {topic['id']}", b["push_attempts"])
    return new


def attach_render(tl: dict, clip: Path) -> dict:
    """The timeline with the render under every scene: each scene shows the render's own seconds."""
    scenes = [{**s, "shots": [{"kind": "video", "path": str(clip), "window": [0.0, s["duration"]], "start": s["start"]}]}
              for s in tl["scenes"]]
    return {**tl, "scenes": scenes}


def rendered_timeline(topic: dict, cfg) -> tuple:
    """(timeline with the render attached, narration samples, rate) of a topic the PC has rendered.
    Marks the job composing, so the arrival check does not start another video from it."""
    b, branch = cfg["blender"], jobs_branch(cfg)
    path = jobs.job_file(b, topic["id"])

    def take(br):
        raw = br.read(path)
        current = json.loads(raw) if raw else None
        if not current or current["status"] not in (jobs.RENDERED, jobs.COMPOSING):
            raise RuntimeError(f"{topic['id']}: no finished render on {b['jobs_branch']} "
                               f"(status {current and current['status']})")
        return {path: json.dumps(jobs.composing(current, jobs.now_utc()), indent=1).encode()}

    branch.update(take, f"Compose the Blender render of {topic['id']}", b["push_attempts"])
    done = json.loads(branch.read(path))
    work = cfg.path("build") / topic["id"]
    work.mkdir(parents=True, exist_ok=True)
    narration = work / "narration.flac"
    narration.write_bytes(branch.read(jobs.narration_file(b, topic["id"])))
    samples, rate = sf.read(narration, dtype="float32")

    clip = done["clip"]
    cache = cfg.root / cfg["assets"]["cache_dir"] / "blender" / clip["ref"] / Path(clip["path"]).name
    url = b["raw_url"].format(ref=clip["ref"], path=clip["path"])
    log.info("render: %s", url)
    return attach_render(done["timeline"], download(url, cache, cfg["assets"]["timeout"])), samples, rate
