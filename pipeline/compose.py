"""ffmpeg: real footage underneath, the transparent overlay on top, one file per scene, then the
scenes joined and the mix added without re-encoding the picture."""
import subprocess
from pathlib import Path


def _broll_filter(broll: dict, video: dict, look: dict) -> str:
    w, h, fps = video["width"], video["height"], video["fps"]
    w0, w1 = broll["window"]
    span = w1 - w0
    darken = f"drawbox=c=black@{look['dim']}:t=fill"
    if broll["kind"] == "video":
        frame = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},setsar=1,"
                 f"tpad=stop_mode=clone:stop_duration={span}")
    else:
        frames = max(1, round(span * fps))
        zoom = look["ken_burns_zoom"]
        frame = (f"scale={2 * w}:{2 * h}:force_original_aspect_ratio=increase,crop={2 * w}:{2 * h},"
                 f"zoompan=z='1+{zoom}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                 f"d={frames}:s={w}x{h}:fps={fps},setsar=1")
    return f"[1:v]{frame},{darken},trim=duration={span},setpts=PTS-STARTPTS+{w0}/TB[b]"


def scene_command(scene: dict, overlay: Path, out: Path, cfg) -> list:
    video, look = cfg["video"], cfg["broll"]
    w, h, fps, d = video["width"], video["height"], video["fps"], scene["duration"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(overlay)]
    graph = [f"color=c=black:s={w}x{h}:r={fps}:d={d}[base]"]
    bg = "[base]"
    broll = scene.get("broll")
    if broll:
        w0, w1 = broll["window"]
        if broll["kind"] == "video":
            start = broll.get("start")
            cmd += ["-ss", str(look["video_start"] if start is None else start),
                    "-t", str(w1 - w0), "-i", broll["path"]]           # never decode the rest of a long clip
        else:
            cmd += ["-i", broll["path"]]                    # one decode: -loop would re-read the photo every frame
        graph.append(_broll_filter(broll, video, look))
        graph.append(f"[base][b]overlay=enable='between(t,{w0},{w1})':eof_action=pass[bg]")
        bg = "[bg]"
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
