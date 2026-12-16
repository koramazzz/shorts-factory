"""Narrating one job on this machine. The speech engine (Chatterbox, on the GPU) lives in its own
Python environment (blender.worker.voice_python), so the worker runs that Python on
`python -m pipeline narrate` from this checkout: pipeline/blender.py narrate_job writes the narration
and the timeline timed to it, which the render follows and CI mixes."""
import json
import shutil
from pathlib import Path

from pipeline import jobs

from .render import RenderError, run_logged


def narrate_command(python: str, job_json: Path, out_dir: Path) -> list:
    return [python, "-m", "pipeline", "narrate", str(job_json), str(out_dir)]


def narrate(job: dict, work: Path, settings) -> tuple:
    """(the job with its timeline, {clips-branch path: local file} of the narration and the timeline)."""
    w, b = settings.worker, settings.blender_cfg
    out = work / "narration"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    job_json = work / "narrate.json"
    job_json.write_text(json.dumps(job))
    try:
        run_logged(narrate_command(settings.voice_python(), job_json, out), work / "narration.log",
                   w["narrate_timeout_minutes"] * 60, w["error_lines"], cwd=settings.cfg.root)
    except RenderError as exc:
        raise RenderError(f"narration: {exc}") from exc
    narration, timeline = out / b["narration_name"], out / b["timeline_name"]
    files = {jobs.narration_file(b, job["id"]): narration, jobs.timeline_file(b, job["id"]): timeline}
    return jobs.narrated(job, json.loads(timeline.read_text())), files
