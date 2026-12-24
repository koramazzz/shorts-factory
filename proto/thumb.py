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
    "tractor": (shot("tractor", 1.0, ((-28.3, 2.5, 1.55),) * 2, ((-24.55, -3.3, 1.12),) * 2, 27.0, ((-17.0, -22.0, 12.0), 60000.0), ((-28.0, 1.5, 3.2), 1500.0), focus=(-24.5, -3.4, 1.5)), -3.4, (-2, 4, 22), 8.0),
    "face": (shot("face", 1.0, ((X - 1.25, -8.5, 1.42),) * 2, ((X + 0.42, -11.4, 1.44),) * 2, 15.0, ((X + 4.0, -20.0, 7.0), 30000.0), ((X - 2.6, -8.2, 2.3), 800.0), focus=(X, -11.4, 1.5)), -11.42, (-3, 3, 16), 2.8),
    "swerve": (shot("swerve", 1.0, ((X - 2.0, 4.4, 9.2),) * 2, ((X - 1.0, -5.2, 0.0),) * 2, 36.0, ((X + 7.0, -34.0, 15.0), 60000.0), ((X - 9.0, 0.0, 6.0), 1500.0), focus=(X - 1.0, -4.0, 0.8)), -4.4, (0, 0, 0), 8.0),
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
look = {**cfg["blender"]["render"], "samples": int(sys.argv[2]) if len(sys.argv) > 2 else 48, "view_transform": "AgX", "look": "AgX - High Contrast", "exposure": 0.35}
render.configure(scene, cfg["video"], look, {"device": "CPU", "denoise_on_gpu": False, "threads": 0, "resolution_percentage": 67})
scene.render.use_motion_blur, scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = False, 1280, 720, int(sys.argv[3]) if len(sys.argv) > 3 else 100
for q in film.shots:
    if sys.argv[1] in (q["id"], "all"):
        film.update(q["t"][0] + 0.5); scene.render.filepath = str(OUT / f"{q['id']}.png"); bpy.ops.render.render(write_still=True); print("DONE", q["id"], flush=True)
