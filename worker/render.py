"""Rendering one job on this machine: Blender writes every frame as a PNG (renderer/blender/run.py),
then ffmpeg encodes them into the clip, lightly compressed (CI re-encodes it under the overlay). The
encoders are tried in order: the GPU's first, the CPU's when this machine's ffmpeg or driver lacks it."""
import json
import logging
import shutil
import subprocess
from pathlib import Path

from pipeline import jobs
from pipeline.gitbranch import NO_WINDOW

FRAME_PREFIX, FRAME_DIGITS = "f_", 5
ENTRY = "run.py"          # in the Blender library folder (config paths.blender)
log = logging.getLogger("worker")

EVEN_SIZE = "crop=trunc(iw/2)*2:trunc(ih/2)*2"    # H.264 needs even sides; a no-op at full size


class RenderError(RuntimeError):
    pass


def blender_command(blender: str, entry: Path, job_json: Path, machine_json: Path, frames: Path) -> list:
    output = str(frames / (FRAME_PREFIX + "#" * FRAME_DIGITS))
    return [blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(entry), "--",
            str(job_json), str(machine_json), output]


def encode_command(ffmpeg: str, frames: Path, fps: int, encoder: dict, out: Path) -> list:
    pattern = str(frames / f"{FRAME_PREFIX}%0{FRAME_DIGITS}d.png")
    return [ffmpeg, "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", "0", "-i", pattern,
            "-vf", EVEN_SIZE, "-c:v", encoder["codec"],
            *[part for name, value in encoder["options"].items() for part in (f"-{name}", str(value))],
            "-movflags", "+faststart", "-an", str(out)]


def tail(path: Path, lines: int) -> str:
    text = path.read_text(errors="replace") if path.exists() else ""
    return "\n".join(text.splitlines()[-lines:])


def run_logged(cmd: list, log_path: Path, timeout: float, error_lines: int, cwd: Path = None) -> None:
    """Run cmd with its output in log_path; a failure carries the log's last lines."""
    with open(log_path, "wb") as fh:
        try:
            done = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, timeout=timeout, cwd=cwd,
                                  creationflags=NO_WINDOW)
        except subprocess.TimeoutExpired:
            raise RenderError(f"{Path(cmd[0]).name} did not finish in {timeout / 60:.0f} minutes")
    if done.returncode:
        raise RenderError(f"{Path(cmd[0]).name} exited {done.returncode}:\n{tail(log_path, error_lines)}")


def encode(frames: Path, fps: int, w: dict, out: Path, log_path: Path) -> None:
    """Encode the frames with the first of the worker's encoders that works on this machine."""
    *preferred, last = w["encoders"]
    timeout = w["render_timeout_minutes"] * 60
    for encoder in preferred:
        try:
            return run_logged(encode_command(w["ffmpeg"], frames, fps, encoder, out), log_path, timeout, w["error_lines"])
        except RenderError as exc:
            log.warning("%s cannot encode here, trying the next encoder: %s", encoder["codec"], exc)
    run_logged(encode_command(w["ffmpeg"], frames, fps, last, out), log_path, timeout, w["error_lines"])


def render(job: dict, code_root: Path, work: Path, settings, test: bool = False) -> Path:
    """Render job with the code under code_root (the repository at the job's commit); returns the clip."""
    w = settings.worker
    frames = work / "frames"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    job_json, machine_json = work / "job.json", work / "machine.json"
    job_json.write_text(json.dumps(job))
    machine_json.write_text(json.dumps(settings.machine(test)))
    timeout = w["render_timeout_minutes"] * 60
    entry = code_root / settings.cfg["paths"]["blender"] / ENTRY
    run_logged(blender_command(settings.blender(), entry, job_json, machine_json, frames), work / "blender.log",
               timeout, w["error_lines"])
    made, wanted = len(list(frames.glob(f"{FRAME_PREFIX}*.png"))), jobs.frame_count(job)
    if made != wanted:
        raise RenderError(f"Blender wrote {made} frames, the video needs {wanted}:\n{tail(work / 'blender.log', w['error_lines'])}")
    clip = work / f"{job['id']}.mp4"
    encode(frames, job["video"]["fps"], w, clip, work / "ffmpeg.log")
    shutil.rmtree(frames)
    return clip
