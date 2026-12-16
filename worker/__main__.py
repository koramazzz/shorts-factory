"""The Blender render worker (run from the repository root):

  python -m worker run      poll the jobs branch for ever (what the logon task starts)
  python -m worker once     one round: narrate and render at most one job, then stop
  python -m worker test     narrate the demo and render its scene at test quality, touching no branch
  python -m worker check    check git, ffmpeg, Blender, the narration Python (speech engine, GPU,
                            aligner) and push access, and print what was found
"""
import logging
import subprocess
import sys
from logging.handlers import RotatingFileHandler

from . import settings as settings_mod
from .lock import AlreadyRunning, SingleInstance
from .service import Worker, test_render

MIN_PYTHON = (3, 12)
CHECK_TIMEOUT = 120      # seconds a probe may take (the narration one imports torch)


def setup_logging(s) -> None:
    log_cfg = s.worker["log"]
    s.data.mkdir(parents=True, exist_ok=True)
    handlers = [RotatingFileHandler(s.data / log_cfg["file"], maxBytes=log_cfg["max_bytes"],
                                    backupCount=log_cfg["backups"], encoding="utf-8")]
    if sys.stderr:                                  # pythonw has no console
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)


def output_lines(cmd: list, cwd=None) -> list:
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=CHECK_TIMEOUT, cwd=cwd)
    if done.returncode:
        raise RuntimeError((done.stderr.strip().splitlines() or [f"exited {done.returncode}"])[-1])
    return done.stdout.strip().splitlines() or [""]


def first_line(cmd: list) -> str:
    return output_lines(cmd)[0]


def python_version() -> str:
    if sys.version_info < MIN_PYTHON:
        raise RuntimeError(f"Python {sys.version.split()[0]}; the worker needs {'.'.join(map(str, MIN_PYTHON))} or newer")
    return sys.version.split()[0]


def check(s) -> bool:
    w, remote = s.worker, s.blender_cfg["remote"]
    checks = {
        "python": python_version,
        "git": lambda: first_line([w["git"], "--version"]),
        "ffmpeg": lambda: first_line([w["ffmpeg"], "-version"]),
        "blender": lambda: f"{s.blender()}: {first_line([s.blender(), '-b', '--factory-startup', '--version'])}",
        "narration": lambda: output_lines([s.voice_python(), "-m", "pipeline", "voice-check"], cwd=s.cfg.root)[-1],
        "repository": lambda: first_line([w["git"], "-C", str(s.cfg.root), "remote", "get-url", remote]),
        "access": lambda: first_line([w["git"], "-C", str(s.cfg.root), "push", "--dry-run", "--quiet", remote,
                                      f"HEAD:refs/heads/{s.blender_cfg['clips_branch']}-access-check"]) or "push allowed",
    }
    ok = True
    for name, probe in checks.items():
        try:
            print(f"OK    {name:<11}{probe()}")
        except Exception as exc:
            ok = False
            print(f"FAIL  {name:<11}{exc}")
    print(f"      device     {w['device']} (denoise on GPU: {w['denoise_on_gpu']}), polling every {w['poll_minutes']} min")
    return ok


def main(argv: list) -> int:
    command = argv[0] if argv else "run"
    s = settings_mod.load()
    if command == "check":
        return 0 if check(s) else 1
    setup_logging(s)
    if command == "test":
        print(*test_render(s), sep="\n")
        return 0
    if command not in ("run", "once"):
        print(__doc__)
        return 2
    try:
        with SingleInstance(s.data / "worker.lock"):
            worker = Worker(s)
            if command == "once":
                worker.prepare()
                worker.poll_once()
            else:
                worker.run()
    except AlreadyRunning as exc:
        logging.getLogger("worker").info("%s; nothing to do", exc)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
