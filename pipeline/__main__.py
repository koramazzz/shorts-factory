"""CLI.

  python -m pipeline build <topic_dir>    render one topic to out/<id>.mp4 (+ out/<id>.json)
  python -m pipeline next                 print the first topic waiting in the queue (or nothing)
"""
import json
import logging
import subprocess
import sys
from pathlib import Path

import soundfile as sf

from . import audio, compose, metadata, timeline, tts
from .assets import AssetLibrary
from .config import load_config
from .topic import load_topic

log = logging.getLogger("pipeline")


def build(topic_dir: Path) -> Path:
    cfg = load_config()
    topic = load_topic(topic_dir)
    work = cfg.path("build") / topic["id"]
    out_dir = cfg.path("out")
    for d in (work / "overlay", work / "scenes", out_dir):
        d.mkdir(parents=True, exist_ok=True)

    log.info("narration")
    narration = tts.narrate(cfg, topic["scenes"])

    log.info("footage")
    library = AssetLibrary(cfg)
    assets = [library.broll(s["broll"]) if "broll" in s else None for s in topic["scenes"]]
    for s, a in zip(topic["scenes"], assets):
        log.info("  %-10s %s", s["id"], f"{a.provider}: {a.title[:60]}" if a else "drawn")
    textures = {name: library.texture(name) for name in topic.get("textures", [])}

    tl = timeline.build(topic, narration.scenes, assets)
    tl["textures"] = {k: str(v) if v else None for k, v in textures.items()}
    tl_path = work / "timeline.json"
    tl_path.write_text(json.dumps(tl, indent=1))

    log.info("overlay")
    renderer = cfg.path("renderer")
    subprocess.run(["node", str(renderer / "render.js"), str(tl_path), str(work / "overlay"),
                    str(cfg.root / "config" / "channel.json")], check=True)

    log.info("compose")
    scene_files = []
    for i, scene in enumerate(tl["scenes"]):
        overlay = work / "overlay" / f"overlay_{i:02d}.mov"
        scene_files.append(compose.compose_scene(scene, overlay, work / "scenes" / f"scene_{i:02d}.mp4", cfg))

    log.info("audio")
    mix_path = work / "mix.wav"
    sf.write(mix_path, audio.mix(narration.audio, narration.rate, tl, cfg), cfg["video"]["audio_rate"])

    video = compose.finish(scene_files, mix_path, out_dir / f"{topic['id']}.mp4", cfg)
    used = [name for name, path in textures.items() if path]
    meta = metadata.describe(topic, metadata.credits(assets, cfg["assets"], used, cfg["assets"]["textures"]))
    (out_dir / f"{topic['id']}.json").write_text(json.dumps(meta, indent=1))
    log.info("done: %s (%.1fs)", video, tl["total"])
    return video


def next_topic() -> None:
    queue = load_config().path("queue")
    waiting = sorted(p.parent for p in queue.glob("*/topic.json")) if queue.exists() else []
    if waiting:
        print(waiting[0])


def main(argv: list) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(argv) >= 2 and argv[0] == "build":
        build(Path(argv[1]))
    elif argv[:1] == ["next"]:
        next_topic()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
