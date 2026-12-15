"""The pipeline's side of blender-format videos: handing the job over and attaching the render."""
import json
import subprocess

import numpy as np
import pytest
import soundfile as sf

from pipeline import blender, jobs
from pipeline.gitbranch import Branch
from pipeline.tts import Narration


def test_scene_module_is_a_repository_path(cfg):
    assert blender.scene_module(cfg, "x") == f"{cfg['paths']['blender_scenes']}/x.py"


def test_attach_render_puts_the_render_under_every_scene():
    tl = {"total": 5.0, "scenes": [{"id": "a", "start": 0.0, "duration": 2.0, "shots": []},
                                   {"id": "b", "start": 2.0, "duration": 3.0, "shots": []}]}
    out = blender.attach_render(tl, "r.mp4")
    assert [s["shots"] for s in out["scenes"]] == [
        [{"kind": "video", "path": "r.mp4", "window": [0.0, 2.0], "start": 0.0}],
        [{"kind": "video", "path": "r.mp4", "window": [0.0, 3.0], "start": 2.0}]]
    assert tl["scenes"][0]["shots"] == [] and out["total"] == 5.0


@pytest.fixture
def remote(tmp_path, monkeypatch):
    for kind in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{kind}_NAME", "test")
        monkeypatch.setenv(f"GIT_{kind}_EMAIL", "test@example.org")
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)
    work = tmp_path / "work"
    subprocess.run(["git", "clone", "-q", str(bare), str(work)], check=True, capture_output=True)
    return work


def test_job_hands_timeline_and_narration_to_the_jobs_branch(cfg, topic, remote, monkeypatch):
    topic = {**topic, "format": "blender"}
    del topic["scenes"][1]["broll"]
    words = [[{"w": w, "t0": 0.1 * i, "t1": 0.1 * i + 0.1} for i, w in enumerate(s["text"].split())]
             for s in topic["scenes"]]
    audio = np.linspace(-0.5, 0.5, 2400, dtype=np.float32)
    narration = Narration(audio, 24000, [{"start": 0.0, "duration": 1.0, "words": words[0]},
                                         {"start": 1.0, "duration": 1.5, "words": words[1]}])
    monkeypatch.setattr(blender.tts, "narrate", lambda *a, **k: narration)
    monkeypatch.setattr(blender, "head_commit", lambda root: "abc123")
    b = cfg["blender"]
    branch = Branch(remote, "origin", b["jobs_branch"])
    monkeypatch.setattr(blender, "jobs_branch", lambda c: branch)

    made = blender.job(topic, cfg)

    pushed = json.loads(branch.read(jobs.job_file(b, "t")))
    assert pushed == made and pushed["status"] == jobs.QUEUED and pushed["commit"] == "abc123"
    assert pushed["timeline"]["total"] == 2.5 and pushed["timeline"]["scenes"][1]["words"] == words[1]
    assert pushed["render"] == b["render"] and pushed["scene"] == blender.scene_module(cfg, "t")
    flac = cfg.root / "back.flac"
    flac.write_bytes(branch.read(jobs.narration_file(b, "t")))
    back, rate = sf.read(flac, dtype="float32")
    assert rate == 24000 and np.allclose(back, audio, atol=1e-5)
