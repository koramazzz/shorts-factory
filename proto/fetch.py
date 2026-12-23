"""Footage for the long video's style test (prototype branch only). proto/want.json lists searches to
look at (a sheet of 16:9 frames each) and the clips and pictures to download."""
import json
import subprocess
import sys
from pathlib import Path

import requests
from PIL import Image, ImageDraw

sys.path.insert(0, ".")
from pipeline.assets import PixabayVideos
from pipeline.config import load_config
from pipeline.net import download

TILE, SHOTS = (320, 180), (0.1, 0.5, 0.85)
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
want, cfg = json.loads(Path("proto/want.json").read_text()), load_config()
pixabay = PixabayVideos({**cfg["assets"]["pixabay"], "max_candidates": 8}, 60)


def frame(path, second, to):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(second), "-i", str(path), "-frames:v", "1", "-vf",
                    f"scale={TILE[0]}:{TILE[1]}:force_original_aspect_ratio=increase,crop={TILE[0]}:{TILE[1]}", str(to)], check=False)
    return Image.open(to) if to.exists() else Image.new("RGB", TILE)


for query in want["search"]:
    found = pixabay.search(query, "video")
    if not found:
        print("nothing for", query); continue
    sheet = Image.new("RGB", (TILE[0] * len(SHOTS), TILE[1] * len(found)))
    for r, c in enumerate(found):
        clip = download(c.preview_url, Path(f"/tmp/p/{c.id}.mp4"), 60)
        for k, f in enumerate(SHOTS):
            sheet.paste(frame(clip, c.duration * f, Path(f"/tmp/p/{c.id}-{k}.jpg")), (k * TILE[0], r * TILE[1]))
        ImageDraw.Draw(sheet).text((6, r * TILE[1] + 6), f"{c.id} {c.duration:.0f}s", fill="yellow", stroke_width=2, stroke_fill="black", font_size=20)
    sheet.save(out / f"{query.replace(' ', '-')}.jpg", quality=80)
for clip_id in want["clips"]:
    raw = download(pixabay.by_id(clip_id, "video").file_url, Path(f"/tmp/p/{clip_id}-raw.mp4"), 300)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-t", "25", "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                    "-c:v", "libx264", "-crf", "19", "-maxrate", "16M", "-bufsize", "32M", str(out / f"{clip_id}.mp4")], check=True)
for name, url in want["pictures"].items():
    r = requests.get(url, headers={"User-Agent": "shorts-factory/1.0 (github.com/koramazzz/shorts-factory)"}, timeout=60)
    r.raise_for_status(); (out / name).write_bytes(r.content)
