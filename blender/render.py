"""Builds the pitch scene and renders it with Cycles on the CPU.
    python render.py stills <outDir> <scale%> [seconds ...]   stills at those video seconds
    python render.py clip <outDir> <scale%> <fps>        a PNG sequence of the whole shot
Prints the seconds every frame took."""
import sys
import time
from pathlib import Path

import bpy
import addon_utils  # noqa: E402  (importable only after bpy)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ball as ball_mod  # noqa: E402
import field  # noqa: E402
import lighting  # noqa: E402
import materials  # noqa: E402
import rig  # noqa: E402
from shot import Shot, load  # noqa: E402

RENDER = {
    "samples": 32, "adaptiveThreshold": 0.03, "bounces": {"max": 4, "diffuse": 2, "glossy": 2, "transmission": 0},
    "shutter": 0.5, "view": "Khronos PBR Neutral", "look": "None", "exposure": 0.0, "threads": 0,
}


def setup_render(shot):
    addon_utils.enable("cycles", default_set=True)
    s = bpy.context.scene
    r, c = s.render, s.cycles
    r.engine = "CYCLES"
    c.device = "CPU"
    c.samples = RENDER["samples"]
    c.use_adaptive_sampling = True
    c.adaptive_threshold = RENDER["adaptiveThreshold"]
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    b = RENDER["bounces"]
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = b["max"], b["diffuse"], b["glossy"], b["transmission"]
    c.caustics_reflective = c.caustics_refractive = False
    r.use_motion_blur = True
    r.motion_blur_shutter = RENDER["shutter"]
    r.use_persistent_data = True
    v = shot.d["video"]
    r.resolution_x, r.resolution_y = v["width"], v["height"]
    r.image_settings.file_format = "PNG"
    s.view_settings.view_transform = RENDER["view"]
    s.view_settings.look = RENDER["look"]
    s.view_settings.exposure = RENDER["exposure"]


def build_scene(shot):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    F = shot.d["field"]
    mats = {"grass": materials.grass(), "clay": materials.clay(), "chalk": materials.chalk(),
            "rubber": materials.plain("rubber", "rubber"), "padding": materials.plain("padding", "padding"),
            "stands": materials.stands(), "suites": materials.plain("glass", "glass"), "lamps": materials.lamps()}
    field.build(F, mats)
    lighting.build(shot.d["light"])
    ball = ball_mod.build(F["ballDiameterM"] / 2, materials.leather(), materials.plain("thread", "thread"))
    cam = rig.camera(shot, ball)
    rig.animate(shot, ball, cam)


def render_frame(scene, frame, path):
    scene.frame_set(frame)
    scene.render.filepath = str(path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t0


def main():
    mode, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    shot = Shot(load())
    setup_render(shot)
    build_scene(shot)
    scene, fps = bpy.context.scene, shot.d["video"]["fps"]
    scene.render.resolution_percentage = int(sys.argv[3])
    if mode == "stills":
        for sec in map(float, sys.argv[4:]):
            dt = render_frame(scene, int(round(sec * fps)), out / f"A_{sec:.1f}s.png")
            print(f"still {sec}s: {dt:.1f} s/frame", flush=True)
    else:
        scale, clip_fps = int(sys.argv[3]), int(sys.argv[4])
        step = fps // clip_fps
        times = []
        for f in range(scene.frame_start, scene.frame_end + 1, step):
            times.append(render_frame(scene, f, out / f"f_{f:04d}.png"))
            print(f"frame {f}: {times[-1]:.1f} s", flush=True)
        print(f"clip mean: {sum(times) / len(times):.1f} s/frame at {scale}%", flush=True)


if __name__ == "__main__":
    main()
