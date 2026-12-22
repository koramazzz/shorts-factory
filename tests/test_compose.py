import re
from pathlib import Path

import pytest

from pipeline.compose import compose_scene, finish, frame_at, frame_span, scene_command


def graph(cmd):
    return cmd[cmd.index("-filter_complex") + 1]


def scene_frames(cmd):
    return int(cmd[cmd.index("-frames:v") + 1])


def placements(cmd):
    """(first frame, frame count) of every shot, in shot order."""
    g = graph(cmd)
    return [(int(first), int(count)) for count, first in
            re.findall(r"trim=end_frame=(\d+),settb=1/\d+,setpts=N\+(\d+)\[s\d+\]", g)]


def test_drawn_scene_has_overlay_only(cfg):
    cmd = scene_command({"duration": 2.0, "shots": []}, Path("o.mov"), Path("s.mp4"), cfg)
    g = graph(cmd)
    assert cmd.count("-i") == 1
    assert "color=c=black:s=1080x1920" in g and "[base][0:v]overlay" in g
    assert cmd[-1] == "s.mp4" and scene_frames(cmd) == 60


def test_video_broll_is_cropped_held_and_windowed(cfg):
    scene = {"duration": 5.0, "shots": [{"kind": "video", "path": "clip.mp4", "window": [1.0, 3.0], "start": None}]}
    cmd = scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)
    g = graph(cmd)
    assert cmd[cmd.index("-ss") + 1] == str(cfg["broll"]["video_start"])
    assert cmd[cmd.index("-ss") + 2: cmd.index("-ss") + 4] == ["-t", "2.0"]          # only the window is read
    assert "crop=1242:2208" in g and "s=1080x1920" in g and "tpad=stop_mode=clone" in g   # margin for the push-in
    assert "trim=end_frame=60,settb=1/30,setpts=N+30[s1]" in g      # frames 30-89: seconds 1.0 to 3.0
    assert f"zoompan=z='1+{cfg['broll']['punch_in']}" in g and ":d=1:" in g        # clips push in
    assert f"drawbox=c=black@{cfg['broll']['dim']}" in g


def test_video_broll_custom_start(cfg):
    scene = {"duration": 5.0, "shots": [{"kind": "video", "path": "c.mp4", "window": [0, 2.0], "start": 4.5}]}
    cmd = scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)
    assert cmd[cmd.index("-ss") + 1] == "4.5"


def test_image_broll_uses_ken_burns(cfg):
    scene = {"duration": 4.0, "shots": [{"kind": "image", "path": "p.jpg", "window": [0, 2.0], "start": None}]}
    cmd = scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)
    assert "-loop" not in cmd                                    # the photo is decoded once
    assert "zoompan" in graph(cmd) and ":d=60:" in graph(cmd)       # 2.0 s at 30 fps from one frame


def test_compose_scene_renames_only_after_success(cfg, tmp_path):
    out = tmp_path / "scene.mp4"
    seen = []

    def runner(cmd, timeout):
        assert timeout == cfg["video"]["ffmpeg_timeout"]
        seen.append(cmd[-1])
        Path(cmd[-1]).write_bytes(b"v")

    compose_scene({"duration": 1.0, "shots": []}, tmp_path / "o.mov", out, cfg, runner=runner)
    assert seen[0].endswith(".tmp.mp4") and out.exists()


def test_finish_copies_video_and_cleans_up(cfg, tmp_path):
    cmds = []
    out = finish([tmp_path / "a.mp4", tmp_path / "b.mp4"], tmp_path / "mix.wav", tmp_path / "v.mp4", cfg,
                 runner=lambda cmd, timeout: cmds.append(cmd))
    cmd = cmds[0]
    assert "-c:v" in cmd and cmd[cmd.index("-c:v") + 1] == "copy"
    assert f"volume={cfg['master']['gain_db']}dB,alimiter=" in cmd[cmd.index("-af") + 1]
    assert out == tmp_path / "v.mp4"
    assert not (tmp_path / "v.concat.txt").exists()


def test_shots_chain_in_order(cfg):
    scene = {"duration": 4.0, "shots": [
        {"kind": "video", "path": "a.mp4", "window": [0, 1.5], "start": None},
        {"kind": "image", "path": "b.jpg", "window": [1.5, 4.0], "start": None}]}
    cmd = scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)
    g = graph(cmd)
    assert cmd.count("-i") == 3 and cmd[cmd.index("a.mp4") - 2: cmd.index("a.mp4") - 1] == ["1.5"]
    assert "[base][s1]overlay=eof_action=pass[bg1]" in g and "[bg1][s2]overlay=eof_action=pass[bg2]" in g
    assert "[bg2][0:v]overlay" in g


def test_frame_span_rounds_to_the_frame_grid():
    assert frame_at(2.047, 30) == 61 and frame_at(4.217, 30) == 127
    assert frame_span([1.29, 2.951], 30) == (39, 89)


@pytest.mark.parametrize("duration, windows", [
    (4.217, [[0, 2.047], [2.047, 4.217]]),                    # left frames 61 and 126 black before
    (3.583, [[0, 1.29], [1.29, 2.951], [2.951, 3.583]]),      # left frame 88 black before
    (5.906, [[0, 5.536], [5.536, 5.906]]),
])
def test_cut_shots_cover_every_frame_of_the_scene(cfg, duration, windows):
    """No frame between two shots or after the last one is left to the black base."""
    shots = [{"kind": "video", "path": f"c{i}.mp4", "window": w, "start": None} for i, w in enumerate(windows)]
    cmd = scene_command({"duration": duration, "shots": shots}, Path("o.mov"), Path("s.mp4"), cfg)
    placed = placements(cmd)
    fps = cfg["video"]["fps"]
    assert [first for first, _ in placed] == [frame_at(w[0], fps) for w in windows]
    assert all(a + n == b for (a, n), (b, _) in zip(placed, placed[1:]))      # each cut is seamless
    last_first, last_count = placed[-1]
    assert last_first + last_count == scene_frames(cmd) == frame_at(duration, fps)


def test_broll_ending_early_stops_on_its_own_frame(cfg):
    scene = {"duration": 6.007, "shots": [{"kind": "image", "path": "p.jpg", "window": [0, 4.007], "start": None}]}
    cmd = scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)
    assert placements(cmd) == [(0, 120)] and scene_frames(cmd) == 180
    assert ":d=120:" in graph(cmd)


def test_tiny_window_still_yields_a_frame(cfg):
    scene = {"duration": 1.0, "shots": [{"kind": "image", "path": "p.jpg", "window": [0.5, 0.51], "start": None}]}
    assert placements(scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)) == [(15, 1)]
