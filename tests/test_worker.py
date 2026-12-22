import json
import sys
from pathlib import Path

import pytest

from pipeline.config import ROOT
from worker import narrate, render, service, settings
from worker.lock import AlreadyRunning, SingleInstance

WIN = "C:/Program Files/Blender Foundation/Blender */blender.exe"


def test_configured_blender_wins():
    assert settings.find_blender("D:/b/blender.exe", [WIN], which=lambda _: "/usr/bin/blender") == "D:/b/blender.exe"


def test_blender_on_the_path_comes_next():
    assert settings.find_blender("", [WIN], which=lambda _: "/usr/bin/blender", matches=lambda _: ["x"]) == "/usr/bin/blender"


def test_newest_installed_blender_otherwise():
    found = ["C:/Program Files/Blender Foundation/Blender 5.9/blender.exe",
             "C:/Program Files/Blender Foundation/Blender 5.10/blender.exe",
             "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe"]
    assert settings.find_blender("", [WIN], which=lambda _: None, matches=lambda _: found) == found[1]


def test_no_blender_anywhere():
    with pytest.raises(FileNotFoundError, match="local config"):
        settings.find_blender("", [WIN], which=lambda _: None, matches=lambda _: [])


def test_local_overrides_merge_over_the_channel_config(cfg):
    local = cfg.root / cfg["blender"]["worker"]["local_config"]
    local.parent.mkdir(parents=True)
    local.write_text(json.dumps({"device": "CPU", "log": {"backups": 9}}))
    s = settings.load(cfg)
    assert s.worker["device"] == "CPU" and s.worker["log"]["backups"] == 9
    assert s.worker["log"]["file"] == cfg["blender"]["worker"]["log"]["file"]
    assert s.data == cfg.root / cfg["paths"]["worker"] and s.name


def test_without_a_local_file_the_channel_config_is_used(cfg):
    assert settings.load(cfg).worker == cfg["blender"]["worker"]


def test_machine_settings_for_jobs_and_tests(cfg):
    s = settings.load(cfg)
    w = cfg["blender"]["worker"]
    assert s.machine() == {"device": w["device"], "denoise_on_gpu": w["denoise_on_gpu"], "threads": w["threads"],
                           "resolution_percentage": w["resolution_percentage"]}
    assert s.machine(test=True)["resolution_percentage"] == w["test"]["resolution_percentage"]


def test_blender_command_runs_the_entry_headless_and_fails_on_script_errors():
    cmd = render.blender_command("blender", Path("code/run.py"), Path("j.json"), Path("m.json"), Path("frames"))
    assert cmd[:6] == ["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P"]
    assert cmd[6:] == [str(Path("code/run.py")), "--", "j.json", "m.json", str(Path("frames") / "f_#####")]


def test_encode_command_reads_the_frames_blender_wrote(cfg):
    enc = {"codec": "some_codec", "options": {"cq": 18, "maxrate": "10M"}}
    cmd = render.encode_command("ffmpeg", Path("frames"), 30, enc, Path("out.mp4"))
    assert cmd[cmd.index("-i") + 1] == str(Path("frames") / "f_%05d.png")
    assert cmd[cmd.index("-start_number") + 1] == "0" and cmd[cmd.index("-framerate") + 1] == "30"
    assert cmd[cmd.index("-c:v") + 1] == "some_codec"
    assert cmd[cmd.index("-cq") + 1] == "18" and cmd[cmd.index("-maxrate") + 1] == "10M"
    assert "-an" in cmd and cmd[-1] == "out.mp4"


def test_the_gpu_encodes_first_and_the_cpu_steps_in(cfg, tmp_path, monkeypatch):
    w, tried = cfg["blender"]["worker"], []

    def run(cmd, *_, works):
        tried.append(cmd[cmd.index("-c:v") + 1])
        if tried[-1] not in works:
            raise render.RenderError("no such encoder")

    def encode(*works):
        tried.clear()
        monkeypatch.setattr(render, "run_logged", lambda *a, **k: run(*a, works=works))
        render.encode(tmp_path, 30, w, tmp_path / "out.mp4", tmp_path / "x.log")
        return list(tried)

    assert encode("h264_nvenc", "libx264") == ["h264_nvenc"]
    assert encode("libx264") == ["h264_nvenc", "libx264"]
    with pytest.raises(render.RenderError, match="no such encoder"):
        encode()


def test_a_failing_tool_reports_its_last_log_lines(tmp_path):
    cmd = [sys.executable, "-c", "print('\\n'.join(map(str, range(50)))); raise SystemExit(3)"]
    with pytest.raises(render.RenderError, match="exited 3") as err:
        render.run_logged(cmd, tmp_path / "x.log", 60, 2)
    assert str(err.value).endswith("48\n49")


def test_a_hung_tool_is_stopped(tmp_path):
    with pytest.raises(render.RenderError, match="did not finish"):
        render.run_logged([sys.executable, "-c", "import time; time.sleep(5)"], tmp_path / "x.log", 0.5, 2)


def test_only_one_worker_holds_the_lock(tmp_path):
    with SingleInstance(tmp_path / "w.lock"):
        with pytest.raises(AlreadyRunning):
            with SingleInstance(tmp_path / "w.lock"):
                pass
    with SingleInstance(tmp_path / "w.lock"):     # released when the holder is done
        pass


def test_the_narration_python_comes_from_the_local_config(cfg):
    with pytest.raises(FileNotFoundError, match="voice_python"):
        settings.load(cfg).voice_python()
    local = cfg.root / cfg["blender"]["worker"]["local_config"]
    local.parent.mkdir(parents=True)
    local.write_text(json.dumps({"voice_python": "C:/venvs/chatterbox/Scripts/python.exe"}))
    assert settings.load(cfg).voice_python() == "C:/venvs/chatterbox/Scripts/python.exe"


def test_narrate_command_runs_the_pipeline_with_the_engine_python():
    cmd = narrate.narrate_command("py.exe", Path("w/narrate.json"), Path("w/narration"))
    assert cmd == ["py.exe", "-m", "pipeline", "narrate", str(Path("w/narrate.json")), str(Path("w/narration"))]


FAKE_NARRATOR = """#!{python}
import json, os, sys
job = json.load(open(sys.argv[-2]))
assert sys.argv[1:4] == ["-m", "pipeline", "narrate"] and os.getcwd() == {root!r}
out = sys.argv[-1]
open(os.path.join(out, "{flac}"), "wb").write(b"flac")
json.dump({{"id": job["id"], "total": 2.0, "scenes": []}}, open(os.path.join(out, "{timeline}"), "w"))
{fail}
"""


def narrator_settings(cfg, tmp_path, fail=""):
    b = cfg["blender"]
    script = tmp_path / "fake-python"
    script.write_text(FAKE_NARRATOR.format(python=sys.executable, root=str(cfg.root), flac=b["narration_name"],
                                           timeline=b["timeline_name"], fail=fail))
    script.chmod(0o755)
    local = cfg.root / b["worker"]["local_config"]
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps({"voice_python": str(script)}))
    return settings.load(cfg)


@pytest.mark.skipif(sys.platform == "win32", reason="the fake narration Python is a shebang script")
def test_narrate_returns_the_timed_job_and_the_files_to_push(cfg, tmp_path):
    s, b = narrator_settings(cfg, tmp_path), cfg["blender"]
    job = {"id": "t", "timeline": None, "topic": {"id": "t"}}
    timed, files = narrate.narrate(job, tmp_path / "work", s)
    assert timed["timeline"] == {"id": "t", "total": 2.0, "scenes": []} and job["timeline"] is None
    out = tmp_path / "work" / "narration"
    assert files == {f"t/{b['narration_name']}": out / b["narration_name"], f"t/{b['timeline_name']}": out / b["timeline_name"]}


@pytest.mark.skipif(sys.platform == "win32", reason="the fake narration Python is a shebang script")
def test_a_failed_narration_is_a_failed_job_with_its_last_log_lines(cfg, tmp_path):
    s = narrator_settings(cfg, tmp_path, fail="print('CUDA out of memory'); raise SystemExit(1)")
    with pytest.raises(render.RenderError, match="^narration: fake-python exited 1:") as err:
        narrate.narrate({"id": "t"}, tmp_path / "work", s)
    assert str(err.value).endswith("CUDA out of memory")


def test_the_demo_topic_narrates_the_words_the_demo_scene_is_timed_to(cfg):
    demo = json.loads((ROOT / cfg["blender"]["worker"]["test"]["timeline"]).read_text())
    topic = service.demo_topic(demo)
    assert topic["id"] == demo["id"] and topic["overlay"] == demo["overlay"]
    assert [s["id"] for s in topic["scenes"]] == [s["id"] for s in demo["scenes"]]
    assert [s["text"].split() for s in topic["scenes"]] == [[w["w"] for w in s["words"]] for s in demo["scenes"]]
