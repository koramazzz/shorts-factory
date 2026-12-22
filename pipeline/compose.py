"""ffmpeg: real footage underneath, the transparent overlay on top, one file per scene, then the
scenes joined and the mix added without re-encoding the picture.

Shots are placed in whole frames, not seconds: a window's edges are rounded to the scene's frame
grid once, so the shot before a cut ends on exactly the frame before the next one starts. Placing
them in seconds let ffmpeg round each edge its own way, which left a black frame at some cuts.
"""
import subprocess
from pathlib import Path


def frame_at(seconds: float, fps: int) -> int:
    return round(seconds * fps)


def frame_span(window: list, fps: int) -> tuple:
    """The frames [first, end) a window covers; neighbouring windows share their cut frame."""
    return frame_at(window[0], fps), frame_at(window[1], fps)


def _shot_filter(i: int, shot: dict, video: dict, look: dict) -> str:
    """Input i becomes [s{i}]: cropped to 9:16, moving (punch-in for clips, Ken Burns for photos),
    darkened, and placed on exactly the frames of its window."""
    w, h, fps = video["width"], video["height"], video["fps"]
    w0, w1 = shot["window"]
    span = w1 - w0
    first, end = frame_span(shot["window"], fps)
    frames = max(1, end - first)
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
    return (f"[{i}:v]{frame},setsar=1,{darken},trim=end_frame={frames},settb=1/{fps},"
            f"setpts=N+{first}[s{i}]")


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
        cmd += _shot_input(shot, look)
        graph.append(_shot_filter(i, shot, video, look))
        graph.append(f"{bg}[s{i}]overlay=eof_action=pass[bg{i}]")   # a shot shows only on its own frames
        bg = f"[bg{i}]"
    graph.append(f"{bg}[0:v]overlay=format=auto,format=yuv420p[v]")
    return cmd + ["-filter_complex", ";".join(graph), "-map", "[v]", "-frames:v", str(frame_at(d, fps)),
                  "-r", str(fps), "-c:v", "libx264", "-preset", video["preset"], "-crf", str(video["crf"]),
                  "-pix_fmt", "yuv420p", "-an", str(out)]


def run(cmd: list, timeout: float = None) -> None:
    subprocess.run(cmd, check=True, timeout=timeout)


def compose_scene(scene: dict, overlay: Path, out: Path, cfg, runner=run) -> Path:
    tmp = out.with_name(out.stem + ".tmp.mp4")       # a stopped render must not leave a playable file
    runner(scene_command(scene, overlay, tmp, cfg), timeout=cfg["video"]["ffmpeg_timeout"])
    tmp.rename(out)
    return out


def master(m: dict) -> str:
    """The audio filter that lifts the mix to the platforms' loudness; a limiter holds its peaks."""
    return (f"volume={m['gain_db']}dB,alimiter=limit={10 ** (m['peak_db'] / 20):.4f}"
            f":attack={m['attack_ms']}:release={m['release_ms']}:level=false")


def finish(scene_files: list, audio: Path, out: Path, cfg, runner=run) -> Path:
    concat = out.with_suffix(".concat.txt")
    concat.write_text("".join(f"file '{Path(f).resolve()}'\n" for f in scene_files))
    runner(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
            "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", master(cfg["master"]), "-c:a", "aac",
            "-b:a", cfg["video"]["audio_bitrate"], "-shortest", "-movflags", "+faststart", str(out)],
           timeout=cfg["video"]["ffmpeg_timeout"])
    concat.unlink()
    return out
