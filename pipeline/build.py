"""Renders one topic end to end: narration, footage, overlay, composite, mix, metadata.

A blender-format topic gets its narration and its background from the render job the owner's PC
finished (see blender.py); everything after that is the same as for every other format.
"""
import json
import logging
import subprocess
import time
from pathlib import Path

import soundfile as sf

from . import audio, blender, compose, metadata, timeline, tts
from .assets import AssetLibrary
from .config import load_config
from .jobs import FORMAT as BLENDER
from .topic import load_topic, shot_requests

log = logging.getLogger("pipeline")


def build(topic_dir: Path) -> Path:
    topic = load_topic(topic_dir)
    cfg = load_config().merged(topic.get("overrides", {}))
    if topic.get("format") == BLENDER:
        log.info("blender render")
        tl, samples, rate = blender.rendered_timeline(topic, cfg)
        return render(topic, cfg.merged(cfg["blender"]["compose"]), tl, samples, rate, [])

    log.info("narration")
    narration = tts.narrate(cfg, topic["scenes"], pronounce=topic.get("pronounce", {}))

    log.info("footage")
    library = AssetLibrary(cfg)
    assets = [[library.broll(r) if r else None for r in shot_requests(s)] for s in topic["scenes"]]
    for s, found in zip(topic["scenes"], assets):
        for a in found or [None]:
            log.info("  %-10s %s", s["id"], f"{a.provider}: {a.title[:60]}" if a else "drawn")
    tl = timeline.build(topic, narration.scenes, assets, cfg["shots"]["cut_lead"])
    return render(topic, cfg, tl, narration.audio, narration.rate, [a for found in assets for a in found])


def render(topic: dict, cfg, tl: dict, samples, rate: int, footage: list) -> Path:
    """Overlay, composite, mix and metadata for a timeline whose narration and footage are ready.
    footage: the assets the timeline's shots use, for the credits."""
    work = cfg.path("build") / topic["id"]
    out_dir = cfg.path("out")
    for d in (work / "overlay", work / "scenes", out_dir):
        d.mkdir(parents=True, exist_ok=True)

    library = AssetLibrary(cfg)
    textures = {name: library.texture(name) for name in topic.get("textures", [])}
    tl["textures"] = {k: str(v) if v else None for k, v in textures.items()}
    tl_path = work / "timeline.json"
    tl_path.write_text(json.dumps(tl, indent=1))

    log.info("overlay")
    channel_path = work / "channel.json"
    channel_path.write_text(json.dumps(cfg.data, indent=1))
    subprocess.run(["node", str(cfg.path("renderer") / "render.js"), str(tl_path), str(work / "overlay"),
                    str(channel_path)], check=True)

    log.info("compose")
    scene_files = []
    for i, scene in enumerate(tl["scenes"]):
        started = time.monotonic()
        overlay = work / "overlay" / f"overlay_{i:02d}.mov"
        scene_files.append(compose.compose_scene(scene, overlay, work / "scenes" / f"scene_{i:02d}.mp4", cfg))
        log.info("  scene %d (%s): %.1fs", i, scene["id"], time.monotonic() - started)

    log.info("audio")
    mix_path = work / "mix.wav"
    sf.write(mix_path, audio.mix(samples, rate, tl, cfg), cfg["video"]["audio_rate"])

    video = compose.finish(scene_files, mix_path, out_dir / f"{topic['id']}.mp4", cfg)
    used = [name for name, path in textures.items() if path]
    meta = metadata.describe(topic, metadata.credits(footage, cfg["assets"], used, cfg["assets"]["textures"]),
                             metadata.upload_notes(footage, cfg["assets"]))
    (out_dir / f"{topic['id']}.json").write_text(json.dumps(meta, indent=1))
    (out_dir / f"{topic['id']}.txt").write_text(metadata.notes(meta))
    log.info("done: %s (%.1fs)", video, tl["total"])
    return video
