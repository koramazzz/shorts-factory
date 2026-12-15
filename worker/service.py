"""The worker's loop: every few minutes, fetch the jobs branch; take the oldest job it may take
(pipeline/jobs.py has the rules), claim it with a push (so it is never rendered twice), render it
with the code of the commit that queued it, push the clip to the clips branch, and mark the job
rendered (or failed, with the error).

It works in its own clone in the data folder: blobless and never checked out, so it fetches only
what it reads and never touches the owner's working copy.
"""
import io
import json
import logging
import shutil
import subprocess
import tarfile
import time
from datetime import timedelta
from pathlib import Path

from pipeline import jobs
from pipeline.gitbranch import NO_WINDOW, Branch
from pipeline.merge import deep_merge

from . import render

log = logging.getLogger("worker")


class Worker:
    def __init__(self, settings):
        self.s = settings
        b, w = settings.blender_cfg, settings.worker
        self.clone = settings.data / "repo"
        self.jobs = Branch(self.clone, b["remote"], b["jobs_branch"], w["git"])
        self.clips = Branch(self.clone, b["remote"], b["clips_branch"], w["git"])
        self.timeout = timedelta(minutes=w["claim_timeout_minutes"])

    def _git(self, *args) -> bytes:
        done = subprocess.run([self.s.worker["git"], *args], capture_output=True, creationflags=NO_WINDOW)
        if done.returncode:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.decode(errors='replace').strip()}")
        return done.stdout

    # ---- setup ----
    def prepare(self) -> None:
        """Make the worker's own clone on first run, from the repository this worker runs in."""
        if (self.clone / ".git").exists():
            return
        remote = self.s.blender_cfg["remote"]
        url = self._git("-C", str(self.s.cfg.root), "remote", "get-url", remote).decode().strip()
        log.info("cloning %s into %s", url, self.clone)
        self._git("clone", "--quiet", "--filter=blob:none", "--no-checkout", "--origin", remote, url, str(self.clone))

    def export(self, commit: str) -> Path:
        """The Blender library and scenes as they were at commit, in a fresh folder."""
        code = self.s.data / "code"
        shutil.rmtree(code, ignore_errors=True)
        code.mkdir(parents=True)
        self._git("-C", str(self.clone), "fetch", "--quiet", self.s.blender_cfg["remote"], commit)
        archive = self._git("-C", str(self.clone), "archive", "--format=tar", commit, self.s.cfg["paths"]["blender"])
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(code, filter="data")
        return code

    # ---- jobs branch ----
    def _all_jobs(self) -> list:
        listed = self.jobs.list(self.s.blender_cfg["jobs_dir"])
        return [json.loads(self.jobs.read(p)) for p in listed if p.endswith(".json")]

    def _write(self, job: dict, change, message: str):
        """Apply change(current) to the job on the branch, only while it is still the same job (the
        topic may have been queued again meanwhile). Returns the job as written, or None."""
        path, written = jobs.job_file(self.s.blender_cfg, job["id"]), {}

        def edit(branch):
            raw = branch.read(path)
            current = json.loads(raw) if raw else None
            if not current or current["created"] != job["created"]:
                return None
            new = change(current)
            if new is None:
                return None
            written["job"] = new
            return {path: json.dumps(new, indent=1).encode()}

        self.jobs.update(edit, message, self.s.blender_cfg["push_attempts"])
        return written.get("job")

    def _claim(self, job: dict):
        w, name = self.s.worker, self.s.name

        def take(current):
            now = jobs.now_utc()
            if not jobs.takeable(current, now, name, self.timeout, w["max_attempts"]):
                return None
            return jobs.claim(current, name, now)

        return self._write(job, take, f"Claim the Blender render of {job['id']} on {name}")

    def _give_up_abandoned(self, all_jobs: list) -> None:
        w, now = self.s.worker, jobs.now_utc()
        for job in all_jobs:
            if jobs.abandoned(job, now, self.s.name, self.timeout, w["max_attempts"]):
                log.warning("%s: no attempts left, marking it failed", job["id"])
                self._write(job, lambda cur: jobs.failed(cur, jobs.now_utc(), "the render never finished", w["max_attempts"]),
                            f"Give up the Blender render of {job['id']}")

    # ---- one round ----
    def poll_once(self) -> bool:
        """Render at most one job; True when there was a job to take."""
        w = self.s.worker
        self.jobs.fetch()
        all_jobs = self._all_jobs()
        self._give_up_abandoned(all_jobs)
        job = jobs.pick(all_jobs, jobs.now_utc(), self.s.name, self.timeout, w["max_attempts"])
        if job is None:
            return False
        job = self._claim(job)
        if job is None:
            return True                       # it changed under us: look again
        log.info("%s: rendering (attempt %d, commit %s)", job["id"], job["attempts"], job["commit"][:7])
        started = time.monotonic()
        try:
            clip = render.render(job, self.export(job["commit"]), self.s.data / "jobs" / job["id"], self.s)
            self._push_clip(job, clip, time.monotonic() - started)
        except Exception as exc:
            log.exception("%s: render failed", job["id"])
            self._write(job, lambda cur: jobs.failed(cur, jobs.now_utc(), str(exc)[-4000:], w["max_attempts"]),
                        f"Record the failed Blender render of {job['id']}")
        return True

    def _push_clip(self, job: dict, clip: Path, seconds: float) -> None:
        b, w = self.s.blender_cfg, self.s.worker
        size_mb = clip.stat().st_size / 1e6
        if size_mb > w["clip_warn_mb"]:
            log.warning("%s: the clip is %.0f MB; GitHub refuses files over 100 MB", job["id"], size_mb)
        path = jobs.clip_file(b, job["id"])
        ref = self.clips.update(lambda _: {path: clip}, f"Add the Blender render of {job['id']}", b["push_attempts"])
        self._write(job, lambda cur: jobs.rendered(cur, jobs.now_utc(), path, ref, seconds),
                    f"Mark the Blender render of {job['id']} done")
        log.info("%s: rendered in %.0f s, pushed %s (%.1f MB)", job["id"], seconds, path, size_mb)

    def run(self) -> None:
        self.prepare()
        log.info("worker %s polling every %s minutes", self.s.name, self.s.worker["poll_minutes"])
        while True:
            try:
                busy = self.poll_once()
            except Exception:
                log.exception("poll failed")
                busy = False
            if not busy:
                time.sleep(self.s.worker["poll_minutes"] * 60)


def test_render(settings) -> Path:
    """Render the demo scene at test quality from this checkout, without touching any branch."""
    cfg, t = settings.cfg, settings.worker["test"]
    timeline = json.loads((cfg.root / t["timeline"]).read_text())
    job = jobs.new_job(timeline["id"], t["scene"], "working copy", timeline, cfg["video"],
                       deep_merge(cfg["blender"]["render"], t["render"]), jobs.now_utc())
    started = time.monotonic()
    clip = render.render(job, cfg.root, settings.data / "test", settings, test=True)
    seconds = time.monotonic() - started
    log.info("test render: %s, %d frames in %.0f s (%.2f s a frame)", clip, jobs.frame_count(job), seconds,
             seconds / jobs.frame_count(job))
    return clip
