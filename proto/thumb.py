"""thumb.py <name|all> [samples]: the pictures behind the long video's thumbnails, 1280x720, from the snow game's film set."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R), str(R / "renderer/blender")]
import bpy
from pipeline.config import load_config
from lib import render
from scenes import prisoner, prisoner_2, prisoner_3
from scenes.prisoner import X, shot

OUT = Path("/home/claude/work/thumb"); OUT.mkdir(parents=True, exist_ok=True)
SMILE = {"smile": 0.95, "raise": 0.45}
# name: the shot, the tractor along the field, how the driver holds his head and face, f-stop
THUMBS = {
    "tractor": (shot("tractor", 1.0, ((-27.9, 1.5, 1.30),) * 2, ((-25.35, -3.4, 1.10),) * 2, 26.0, ((-17.0, -17.0, 9.0), 26000.0), ((-28.5, 0.5, 3.0), 1100.0), focus=(-24.6, -3.4, 1.5)), -3.4, (-2, 4, 26), 2.0),
    "face": (shot("face", 1.0, ((X - 1.05, -8.9, 1.42),) * 2, ((X - 0.26, -11.4, 1.50),) * 2, 10.5, ((X + 3.0, -17.0, 5.0), 14000.0), ((X - 2.4, -9.0, 2.1), 520.0), focus=(X, -11.35, 1.5)), -11.42, (-3, 3, 18), 2.0),
    "swerve": (shot("swerve", 1.0, ((X - 2.6, 2.6, 8.0),) * 2, ((X - 2.3, -4.6, 0.0),) * 2, 34.0, ((X + 9.0, -20.0, 9.0), 16000.0), ((X - 9.0, 0.0, 6.0), 900.0), focus=(X - 1.0, -4.0, 0.8)), -4.4, (0, 0, 0), 8.0),
}


class Film(prisoner_3.Film):
    shots = prisoner.on_clock([t[0] for t in THUMBS.values()])

    def play(self, sid, s, k, t):
        super().play(sid, s, k, t)
        _, y, neck, stop = THUMBS[sid]
        self.tractor_at(y, t, True)
        man = self.tractor.driver
        man.pose({**prisoner.TRACTOR["driver"]["pose"], "neck": neck}); man.person.express(**SMILE)
        self.tractor.hold_wheel(); self.cam.data.dof.aperture_fstop = stop
        return (0.0, 0.0, 0.0)


for o in list(bpy.data.objects): bpy.data.objects.remove(o)
cfg, scene, film = load_config().for_topic({"profile": "long"}), bpy.context.scene, Film()
for o in [o for o in bpy.data.objects if o.name.startswith("haze")]: bpy.data.objects.remove(o)      # clean air: a small picture needs contrast
for o in [o for o in bpy.data.objects if o.name.startswith("stands")]: o.data.energy *= 0.22                 # and a quiet background
look = {**cfg["blender"]["render"], "samples": int(sys.argv[2]) if len(sys.argv) > 2 else 48, "view_transform": "AgX", "look": "AgX - High Contrast", "exposure": 0.35}
render.configure(scene, cfg["video"], look, {"device": "CPU", "denoise_on_gpu": False, "threads": 0, "resolution_percentage": 67})
scene.render.use_motion_blur, scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = False, 1280, 720, int(sys.argv[3]) if len(sys.argv) > 3 else 100
for q in film.shots:
    if sys.argv[1] in (q["id"], "all"):
        film.update(q["t"][0] + 0.5); scene.render.filepath = str(OUT / f"{q['id']}.png"); bpy.ops.render.render(write_still=True); print("DONE", q["id"], flush=True)
