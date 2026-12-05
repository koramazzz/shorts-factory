"""ffmpeg: real footage underneath, the transparent overlay on top, one file per scene, then the
scenes joined and the mix added without re-encoding the picture."""
import subprocess
from pathlib import Path


def _shot_filter(i: int, shot: dict, video: dict, look: dict) -> str:
    """Input i becomes [s{i}]: cropped to 9:16, moving (punch-in for clips, Ken Burns for photos),
    darkened, and placed at its window in scene time."""
    w, h, fps = video["width"], video["height"], video["fps"]
    w0, w1 = shot["window"]
    span = w1 - w0
    frames = max(1, round(span * fps))
    darken = f"drawbox=c=black@{look['dim']}:t=fill"
    if shot["kind"] == "video":
        m = look["motion_margin"]                     # crop a little large so the push-in stays sharp
        cw, ch = 2 * round(w * m / 2), 2 * round(h * m / 2)
        frame = (f"scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch},fps={fps},setsar=1,"
                 f"tpad=stop_mode=clone:stop_duration={span},"
                 f"zoompan=z='1+{look['punch_in']}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                 f"d=1:s={w}x{h}:fps={fps}")
    else:
        frame = (f"scale={2 * w}:{2 * h}:force_original_aspect_ratio=increase,crop={2 * w}:{2 * h},"
                 f"zoompan=z='1+{look['ken_burns_zoom']}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                 f"d={frames}:s={w}x{h}:fps={fps}")
    return f"[{i}:v]{frame},setsar=1,{darken},trim=duration={span},setpts=PTS-STARTPTS+{w0}/TB[s{i}]"


def _shot_input(shot: dict, look: dict) -> list:
    if shot["kind"] == "image":
        return ["-i", shot["path"]]                   # one decode: -loop would re-read the photo every frame
    w0, w1 = shot["window"]
    start = look["video_start"] if shot.get("start") is None else shot["start"]
    return ["-ss", str(start), "-t", str(w1 - w0), "-i", shot["path"]]   # never decode the rest of a clip


def scene_command(scene: dict, overlay: Path, out: Path, cfg) -> list:
    video, look = cfg["video"], cfg["broll"]
    w, h, fps, d = video["width"], video["height"], video["fps"], scene["duration"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(overlay)]
    graph = [f"color=c=black:s={w}x{h}:r={fps}:d={d}[base]"]
    bg = "[base]"
    for i, shot in enumerate(scene.get("shots", []), start=1):
        w0, w1 = shot["window"]
        cmd += _shot_input(shot, look)
        graph.append(_shot_filter(i, shot, video, look))
        graph.append(f"{bg}[s{i}]overlay=enable='between(t,{w0},{w1})':eof_action=pass[bg{i}]")
        bg = f"[bg{i}]"
    graph.append(f"{bg}[0:v]overlay=format=auto,format=yuv420p[v]")
    return cmd + ["-filter_complex", ";".join(graph), "-map", "[v]", "-t", str(d), "-r", str(fps),
                  "-c:v", "libx264", "-preset", video["preset"], "-crf", str(video["crf"]),
                  "-pix_fmt", "yuv420p", "-an", str(out)]


def run(cmd: list, timeout: float = None) -> None:
    subprocess.run(cmd, check=True, timeout=timeout)


def compose_scene(scene: dict, overlay: Path, out: Path, cfg, runner=run) -> Path:
    tmp = out.with_name(out.stem + ".tmp.mp4")       # a stopped render must not leave a playable file
    runner(scene_command(scene, overlay, tmp, cfg), timeout=cfg["video"]["ffmpeg_timeout"])
    tmp.rename(out)
    return out


def finish(scene_files: list, audio: Path, out: Path, cfg, runner=run) -> Path:
    concat = out.with_suffix(".concat.txt")
    concat.write_text("".join(f"file '{Path(f).resolve()}'\n" for f in scene_files))
    runner(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
            "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
            "-b:a", cfg["video"]["audio_bitrate"], "-shortest", "-movflags", "+faststart", str(out)],
           timeout=cfg["video"]["ffmpeg_timeout"])
    concat.unlink()
    return out
