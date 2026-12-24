"""look.py <scene> <seconds,…|all> [scale] [samples]: stills of a scene of the film without baking."""
import importlib.util, json, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R), str(R / "renderer/blender")]
import bpy
from pipeline.config import load_config
from lib import render
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
cfg = load_config().for_topic({"profile": "long"})
spec = importlib.util.spec_from_file_location("scene", R / f"renderer/blender/scenes/{sys.argv[1]}.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
t0 = time.time(); film = m.Film(); print("BUILD", round(time.time() - t0, 1))
look = {**cfg["blender"]["render"], "samples": int(sys.argv[4]) if len(sys.argv) > 4 else 24, "view_transform": "AgX", "look": "AgX - High Contrast", "exposure": 0.0}
s = bpy.context.scene
render.configure(s, cfg["video"], look, {"device": "CPU", "denoise_on_gpu": False, "threads": 0, "resolution_percentage": int(sys.argv[3]) if len(sys.argv) > 3 else 33})
s.render.use_motion_blur = False
out = Path(f"/home/claude/work/st/{sys.argv[1]}"); out.mkdir(parents=True, exist_ok=True)
for f in out.glob("*"): f.unlink()
pick = [round(q["t"][0] + q["seconds"] * 0.6, 2) for q in film.shots] if sys.argv[2] == "all" else list(map(float, sys.argv[2].split(",")))
for t in pick:
    a = time.time(); film.update(t); s.render.filepath = str(out / f"{t:05.1f}.png"); bpy.ops.render.render(write_still=True); print("SHOT", t, round(time.time() - a, 1), flush=True)
from PIL import Image
ims = [Image.open(p) for p in sorted(out.glob("*.png"))]; w, h = ims[0].size; c = 2
sh = Image.new("RGB", (w * c, h * -(-len(ims) // c)))
for i, im in enumerate(ims): sh.paste(im, (i % c * w, i // c * h))
sh.save(out / "sheet.jpg", quality=90)
