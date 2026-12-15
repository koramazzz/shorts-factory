import json
import sys
from pathlib import Path

import pytest

from worker import render, settings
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
    local.write_text(json.dumps({"device": "CPU", "encode": {"crf": 10}}))
    s = settings.load(cfg)
    assert s.worker["device"] == "CPU" and s.worker["encode"]["crf"] == 10
    assert s.worker["encode"]["preset"] == cfg["blender"]["worker"]["encode"]["preset"]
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
    enc = cfg["blender"]["worker"]["encode"]
    cmd = render.encode_command("ffmpeg", Path("frames"), 30, enc, Path("out.mp4"))
    assert cmd[cmd.index("-i") + 1] == str(Path("frames") / "f_%05d.png")
    assert cmd[cmd.index("-start_number") + 1] == "0" and cmd[cmd.index("-framerate") + 1] == "30"
    assert cmd[cmd.index("-crf") + 1] == str(enc["crf"]) and cmd[cmd.index("-maxrate") + 1] == enc["maxrate"]
    assert "-an" in cmd and cmd[-1] == "out.mp4"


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
