from pathlib import Path

from pipeline.compose import compose_scene, finish, scene_command


def graph(cmd):
    return cmd[cmd.index("-filter_complex") + 1]


def test_drawn_scene_has_overlay_only(cfg):
    cmd = scene_command({"duration": 2.0, "shots": []}, Path("o.mov"), Path("s.mp4"), cfg)
    g = graph(cmd)
    assert cmd.count("-i") == 1
    assert "color=c=black:s=1080x1920" in g and "[base][0:v]overlay" in g
    assert cmd[-1] == "s.mp4" and "-t" in cmd


def test_video_broll_is_cropped_held_and_windowed(cfg):
    scene = {"duration": 5.0, "shots": [{"kind": "video", "path": "clip.mp4", "window": [1.0, 3.0], "start": None}]}
    cmd = scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)
    g = graph(cmd)
    assert cmd[cmd.index("-ss") + 1] == str(cfg["broll"]["video_start"])
    assert cmd[cmd.index("-ss") + 2: cmd.index("-ss") + 4] == ["-t", "2.0"]          # only the window is read
    assert "crop=1242:2208" in g and "s=1080x1920" in g and "tpad=stop_mode=clone" in g   # margin for the push-in
    assert "between(t,1.0,3.0)" in g and "PTS-STARTPTS+1.0/TB" in g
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
    assert out == tmp_path / "v.mp4"
    assert not (tmp_path / "v.concat.txt").exists()


def test_shots_chain_in_order(cfg):
    scene = {"duration": 4.0, "shots": [
        {"kind": "video", "path": "a.mp4", "window": [0, 1.5], "start": None},
        {"kind": "image", "path": "b.jpg", "window": [1.5, 4.0], "start": None}]}
    cmd = scene_command(scene, Path("o.mov"), Path("s.mp4"), cfg)
    g = graph(cmd)
    assert cmd.count("-i") == 3 and cmd[cmd.index("a.mp4") - 2: cmd.index("a.mp4") - 1] == ["1.5"]
    assert "[base][s1]overlay=enable='between(t,0,1.5)'" in g and "[bg1][s2]overlay=enable='between(t,1.5,4.0)'" in g
    assert "[bg2][0:v]overlay" in g
