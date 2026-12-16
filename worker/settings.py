"""The worker's settings: config/channel.json blender.worker, with this machine's own overrides from
the local config file (gitignored) on top, and the tools it runs resolved to paths (the narration
Python, voice_python, is machine-only: it is set in the local config)."""
import glob
import json
import re
import shutil
import socket
from dataclasses import dataclass
from pathlib import Path

from pipeline.config import Config, load_config
from pipeline.merge import deep_merge


def version_key(path: str) -> tuple:
    """Sort key: the numbers in a path, so Blender 5.10 sorts after Blender 5.9."""
    return tuple(int(n) for n in re.findall(r"\d+", path))


def find_blender(configured: str, patterns: list, which=shutil.which, matches=glob.glob) -> str:
    """The configured Blender, else one on the PATH, else the newest install matching the patterns."""
    if configured:
        return configured
    on_path = which("blender")
    if on_path:
        return on_path
    found = sorted((p for pattern in patterns for p in matches(pattern)), key=version_key)
    if not found:
        raise FileNotFoundError('Blender not found: put {"blender": "<path to blender.exe>"} in the local config '
                                "(blender.worker.local_config)")
    return found[-1]


def local_overrides(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


@dataclass(frozen=True)
class Settings:
    cfg: Config                 # the whole channel config, for the shared blender settings
    worker: dict                # blender.worker merged with the local overrides
    name: str                   # who claims jobs: this machine

    @property
    def blender_cfg(self) -> dict:
        return self.cfg["blender"]

    @property
    def data(self) -> Path:
        return self.cfg.path("worker")

    def blender(self) -> str:
        return find_blender(self.worker["blender"], self.worker["blender_globs"])

    def voice_python(self) -> str:
        """The Python of the speech engine's own environment, which narrates the jobs."""
        if not self.worker["voice_python"]:
            raise FileNotFoundError('no narration Python: put {"voice_python": "<the speech engine venv>/Scripts/python.exe"} '
                                    "in the local config (blender.worker.local_config)")
        return self.worker["voice_python"]

    def machine(self, test: bool = False) -> dict:
        """What run.py needs to know about this machine (device, size), for a job or a test."""
        w = self.worker
        scale = w["test"]["resolution_percentage"] if test else w["resolution_percentage"]
        return {"device": w["device"], "denoise_on_gpu": w["denoise_on_gpu"], "threads": w["threads"],
                "resolution_percentage": scale}


def load(cfg: Config = None) -> Settings:
    cfg = cfg or load_config()
    worker = cfg["blender"]["worker"]
    worker = deep_merge(worker, local_overrides(cfg.root / worker["local_config"]))
    return Settings(cfg, worker, socket.gethostname())
