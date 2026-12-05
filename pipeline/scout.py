"""Scouting: before a render, list candidate footage for every shot and lay out what each would
look like on screen, so a person (or a Claude session) picks clips by looking, not by search rank.

For each shot that has no "id" yet this writes <scene>-<shot>.jpg: one row per candidate, frames
cropped to 9:16 exactly as the render will frame them, labelled with the candidate number, its id
and the second each frame comes from. scout.json lists the same candidates with ids to copy into
the topic ("id", and "start" for the moment of a clip to use).
"""
import json
import logging
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .assets import AssetLibrary
from .config import load_config
from .net import download
from .topic import load_topic, shot_requests

log = logging.getLogger(__name__)


def frame_times(duration: float, fractions: list) -> list:
    return [round(duration * f, 1) for f in fractions]


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, timeout=60).stdout.strip()
    return float(out) if out else 0.0


def _frames(preview: Path, kind: str, times: list, tile: list, work: Path) -> list:
    """9:16 centre crops of the preview at the given seconds (a photo gives the same crop each time)."""
    w, h = tile
    out = []
    for k, t in enumerate(times):
        dest = work / f"{preview.stem}-{k}.jpg"
        seek = ["-ss", str(t)] if kind == "video" else []
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *seek, "-i", str(preview), "-frames:v", "1",
                        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", str(dest)],
                       check=True, timeout=120)
        out.append(dest)
    return out


def _sheet(rows: list, cfg: dict, dest: Path) -> None:
    """rows: [(label, [(frame_path, caption)])] -> one image, a row per candidate."""
    w, h = cfg["tile"]
    pad, label_w = cfg["padding"], cfg["label_width"]
    cols = max((len(f) for _, f in rows), default=1)
    sheet = Image.new("RGB", (label_w + cols * (w + pad) + pad, len(rows) * (h + pad) + pad), cfg["background"])
    draw = ImageDraw.Draw(sheet)
    big, small = ImageFont.load_default(size=cfg["label_size"]), ImageFont.load_default(size=cfg["caption_size"])
    for r, (label, frames) in enumerate(rows):
        y = pad + r * (h + pad)
        draw.multiline_text((pad, y + pad), label, fill=cfg["text"], font=big, spacing=6)
        for c, (path, caption) in enumerate(frames):
            x = label_w + pad + c * (w + pad)
            with Image.open(path) as im:
                sheet.paste(im, (x, y))
            draw.text((x + 6, y + h - cfg["caption_size"] - 8), caption, fill=cfg["text"], font=small,
                      stroke_width=2, stroke_fill=cfg["background"])
    sheet.save(dest, quality=cfg["quality"])


def scout(topic_dir: Path, out_dir: Path) -> Path:
    topic = load_topic(topic_dir)
    cfg = load_config().merged(topic.get("overrides", {}))
    s_cfg, library = cfg["scout"], AssetLibrary(cfg)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = cfg.path("build") / "scout" / topic["id"]
    work.mkdir(parents=True, exist_ok=True)
    entries = []
    for scene in topic["scenes"]:
        for k, req in enumerate(shot_requests(scene)):
            if not req or req.get("id"):
                continue
            shot = scene["shots"][k] if "shots" in scene else {}
            candidates = library.candidates(req)
            rows, listed = [], []
            for n, c in enumerate(candidates):
                if not c.preview_url:
                    continue
                try:
                    suffix = Path(c.preview_url.split("?")[0]).suffix or ".bin"
                    preview = download(c.preview_url, work / f"{c.id}-preview{suffix}", cfg["assets"]["timeout"])
                    duration = c.duration or (probe_duration(preview) if c.preview_kind == "video" else 0)
                    times = frame_times(duration, s_cfg["fractions"]) if duration else [0]
                    frames = _frames(preview, c.preview_kind, times, s_cfg["tile"], work)
                except Exception as exc:          # one broken preview must not stop the sheet
                    log.warning("scout: preview of %s failed: %s", c.id, exc)
                    continue
                rows.append((f"#{n}\n{c.id[:12]}\n{duration:.0f}s" if duration else f"#{n}\n{c.id[:12]}",
                             [(f, f"{t}s") for f, t in zip(frames, times)]))
                listed.append({"n": n, "id": c.id, "title": c.title, "page": c.page_url, "duration": duration})
            sheet = f"{scene['id']}-{k}.jpg"
            if rows:
                _sheet(rows, s_cfg, out_dir / sheet)
            entries.append({"scene": scene["id"], "shot": k, "word": shot.get("word", "(start)"),
                            "text": scene["text"], "provider": req["provider"], "kind": req["kind"],
                            "query": req["query"], "sheet": sheet if rows else None, "candidates": listed})
            log.info("scout %s/%d %r: %d candidates", scene["id"], k, req["query"], len(listed))
    index = out_dir / "scout.json"
    index.write_text(json.dumps({"topic": topic["id"], "shots": entries}, indent=1, ensure_ascii=False))
    return index
