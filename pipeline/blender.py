"""Blender-format videos are made in three steps around the owner's PC:

1. job(topic, cfg), in CI: the topic's render job, handed to the PC on the jobs branch.
2. narrate_job(job, cfg, out_dir), on the PC (the worker runs `python -m pipeline narrate` with the
   speech engine's Python): the narration with the PC's engine, and the timeline timed to it, so the
   3D animation follows the narration word by word. The worker pushes both next to the render.
3. rendered_timeline(topic, cfg), in CI once the render is in: that timeline with the render as every
   scene's full-frame background, and that narration, for build.render.
"""
import json
import logging
import subprocess
from pathlib import Path

import soundfile as sf

from . import jobs, timeline, tts, voices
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
    """Hand the topic's render job to the PC; returns the job."""
    b = cfg["blender"]
    new = jobs.new_job(topic, scene_module(cfg, topic["id"]), head_commit(cfg.root), jobs.narration_config(cfg.data),
                       cfg["video"], b["render"], jobs.now_utc())
    log.info("handing the job to the Blender PC (%s branch)", b["jobs_branch"])
    jobs_branch(cfg).update(lambda _: {jobs.job_file(b, topic["id"]): json.dumps(new, indent=1).encode()},
                            f"Queue the Blender render of {topic['id']}", b["push_attempts"])
    return new


def narrate_job(job: dict, cfg, out_dir: Path, engine=None, aligner=False) -> dict:
    """Narrate the job's topic with the job's config into out_dir (config blender.narration_name),
    with the timeline timed to it (blender.timeline_name); returns the timeline.
    engine, aligner: as for tts.narrate. A job claimed again reads every line with takes its earlier
    attempts did not try."""
    cfg, topic, b = cfg.merged(job["config"]), job["topic"], cfg["blender"]
    first_take = max(job["attempts"] - 1, 0) * voices.engine_settings(cfg)["takes"]
    narration = tts.narrate(cfg, topic["scenes"], engine=engine, aligner=aligner, pronounce=topic.get("pronounce", {}),
                            first_take=first_take)
    no_footage = [[None] * len(shot_requests(s)) for s in topic["scenes"]]
    tl = timeline.build(topic, narration.scenes, no_footage, cfg["shots"]["cut_lead"])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sf.write(out_dir / b["narration_name"], narration.audio, narration.rate, format="FLAC", subtype="PCM_24")
    (out_dir / b["timeline_name"]).write_text(json.dumps(tl, indent=1))
    return tl


def check_narration(cfg) -> str:
    """What the PC narrates blender jobs with (engine, device, aligner); raises when any is missing."""
    import faster_whisper
    cfg = cfg.merged(jobs.narration_config(cfg.data))
    return f"{voices.probe(cfg)}; aligner faster-whisper {faster_whisper.__version__}"


def attach_render(tl: dict, clip: Path) -> dict:
    """The timeline with the render under every scene: each scene shows the render's own seconds."""
    scenes = [{**s, "shots": [{"kind": "video", "path": str(clip), "window": [0.0, s["duration"]], "start": s["start"]}]}
              for s in tl["scenes"]]
    return {**tl, "scenes": scenes}


def rendered_timeline(topic: dict, cfg) -> tuple:
    """(timeline with the render attached, narration samples, rate) of a topic the PC has rendered:
    the render, narration and timeline of the clips-branch commit the job names. Marks the job
    composing, so the arrival check does not start another video from it."""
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
    ref = json.loads(branch.read(path))["clip"]["ref"]
    cache = cfg.root / cfg["assets"]["cache_dir"] / "blender" / ref

    def fetch(file: str) -> Path:
        url = b["raw_url"].format(ref=ref, path=file)
        log.info("  %s", url)
        return download(url, cache / Path(file).name, cfg["assets"]["timeout"])

    clip = fetch(jobs.clip_file(b, topic["id"]))
    samples, rate = sf.read(fetch(jobs.narration_file(b, topic["id"])), dtype="float32")
    tl = json.loads(fetch(jobs.timeline_file(b, topic["id"])).read_text())
    return attach_render(tl, clip), samples, rate
