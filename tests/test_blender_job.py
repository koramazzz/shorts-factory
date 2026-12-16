"""The pipeline's side of blender-format videos: handing the job over and attaching the render."""
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from pipeline import blender, jobs
from pipeline.gitbranch import Branch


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


@pytest.fixture
def jobs_branch(cfg, remote, monkeypatch):
    branch = Branch(remote, "origin", cfg["blender"]["jobs_branch"])
    monkeypatch.setattr(blender, "jobs_branch", lambda c: branch)
    return branch


@pytest.fixture
def blender_topic(topic):
    topic = {**topic, "format": "blender", "scenes": [dict(s) for s in topic["scenes"]]}
    del topic["scenes"][1]["broll"]
    return topic


def test_job_hands_the_topic_to_the_pc_without_narrating_it(cfg, blender_topic, jobs_branch, monkeypatch):
    monkeypatch.setattr(blender.tts, "narrate", lambda *a, **k: pytest.fail("CI must not narrate blender topics"))
    monkeypatch.setattr(blender, "head_commit", lambda root: "abc123")
    b = cfg["blender"]

    made = blender.job(blender_topic, cfg)

    pushed = json.loads(jobs_branch.read(jobs.job_file(b, "t")))
    assert pushed == made and pushed["status"] == jobs.QUEUED and pushed["commit"] == "abc123"
    assert pushed["topic"] == blender_topic and pushed["timeline"] is None
    assert pushed["config"] == jobs.narration_config(cfg.data)
    assert pushed["render"] == b["render"] and pushed["scene"] == blender.scene_module(cfg, "t")
    assert jobs_branch.list(b["jobs_dir"]) == [jobs.job_file(b, "t")]       # the job only: no narration


class FakeEngine:
    rate = 24000

    def __init__(self):
        self.heard, self.takes = [], []

    def speak(self, text, take=0):
        self.heard.append(text)
        self.takes.append(take)
        return np.linspace(-0.5, 0.5, 2400, dtype=np.float32), self.rate


def test_narrate_job_writes_the_narration_and_its_timeline(cfg, blender_topic, tmp_path, recogniser):
    topic = {**blender_topic, "pronounce": {"world": "planet"}}
    job = jobs.new_job(topic, "s.py", "abc", jobs.narration_config(cfg.data), cfg["video"], {}, jobs.now_utc())
    job["config"]["voice"]["tail"] = 0.5                       # the job's config, not the PC's, decides
    engine = FakeEngine()

    tl = blender.narrate_job(job, cfg, tmp_path / "out", engine=engine, aligner=recogniser())

    b = cfg["blender"]
    assert engine.heard == ["Hello there planet.", "Second line."]
    assert json.loads((tmp_path / "out" / b["timeline_name"]).read_text()) == tl
    assert [s["id"] for s in tl["scenes"]] == ["a", "b"] and tl["id"] == "t"
    lead = job["config"]["voice"]["lead_in"]
    assert tl["scenes"][0]["duration"] == pytest.approx(lead + 0.1 + 0.5, abs=1e-3)
    assert [w["w"] for w in tl["scenes"][0]["words"]] == ["Hello", "there", "world."]
    assert all(s["shots"] == [] for s in tl["scenes"])
    audio, rate = sf.read(tmp_path / "out" / b["narration_name"], dtype="float32")
    assert rate == 24000 and len(audio) / rate == pytest.approx(tl["total"], abs=1e-3)


def test_a_job_claimed_again_narrates_with_new_takes(cfg, blender_topic, tmp_path, recogniser):
    job = jobs.new_job(blender_topic, "s.py", "abc", jobs.narration_config(cfg.data), cfg["video"], {}, jobs.now_utc())
    engine, takes = FakeEngine(), job["config"]["voice"]["engines"]["chatterbox"]["takes"]
    blender.narrate_job({**job, "attempts": 2}, cfg, tmp_path / "out", engine=engine, aligner=recogniser())
    assert engine.takes == [takes, takes]                   # one faithful take per scene, after attempt 1's


def test_rendered_timeline_composes_with_the_pcs_narration_and_timeline(cfg, jobs_branch, tmp_path, monkeypatch):
    b = cfg["blender"]
    tl = {"id": "t", "total": 1.0, "scenes": [{"id": "a", "start": 0.0, "duration": 1.0, "shots": []}]}
    audio = np.linspace(-0.5, 0.5, 2400, dtype=np.float32)
    sf.write(tmp_path / "n.flac", audio, 24000, format="FLAC", subtype="PCM_24")
    served = {jobs.clip_file(b, "t"): b"mp4", jobs.narration_file(b, "t"): (tmp_path / "n.flac").read_bytes(),
              jobs.timeline_file(b, "t"): json.dumps(tl).encode()}
    job = jobs.rendered(jobs.new_job({"id": "t"}, "s.py", "abc", {}, cfg["video"], {}, jobs.now_utc()),
                        jobs.now_utc(), jobs.clip_file(b, "t"), "f00d", 1.0)
    jobs_branch.update(lambda _: {jobs.job_file(b, "t"): json.dumps(job).encode()}, "job", 1)
    fetched = []

    def download(url, dest, timeout):
        fetched.append(url)
        path = url.removeprefix(b["raw_url"].format(ref="f00d", path=""))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(served[path])
        return dest

    monkeypatch.setattr(blender, "download", download)

    out, samples, rate = blender.rendered_timeline({"id": "t"}, cfg)

    assert sorted(fetched) == sorted(b["raw_url"].format(ref="f00d", path=p) for p in served)
    assert rate == 24000 and np.allclose(samples, audio, atol=1e-5)
    clip = out["scenes"][0]["shots"][0]["path"]
    assert Path(clip).read_bytes() == b"mp4" and out["total"] == 1.0
    assert json.loads(jobs_branch.read(jobs.job_file(b, "t")))["status"] == jobs.COMPOSING
