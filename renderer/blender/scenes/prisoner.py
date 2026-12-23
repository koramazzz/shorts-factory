"""prisoner (prototype): the 1982 snow game told as a night story. Five shots on fixed seconds, lit
from behind through falling snow and haze, so men read as silhouettes."""
import math

import bpy
from mathutils import Vector

from lib import camera, draw, gear, mesh, poses, rig
from lib.figure import Figure
from lib.motion import ease, facing_deg, lerp, lerp3
from lib.nodes import material
from lib.snow import LOOK as SNOW, Snowfall, Snowfield
from lib.statue import Statue
from lib.timing import progress
from lib.tractor import LOOK as TRACTOR, Tractor
from sports import football

CFG = {
    "world": ((0.055, 0.085, 0.14), 0.10), "haze": {"density": 0.008, "anisotropy": 0.55, "color": (0.80, 0.88, 1.0), "boxM": (150.0, 150.0, 26.0)},
    # each shot's lights: position (m), watts, colour, size (m)
    "back": {"color": (0.72, 0.85, 1.0), "sizeM": 2.2, "spotDeg": 62.0}, "warm": {"color": (1.0, 0.62, 0.30), "sizeM": 1.0, "spotDeg": 75.0},
    "lamps": {"at": [(-0.17, 1.50, 0.70), (0.17, 1.50, 0.70)], "watts": 900.0, "color": (1.0, 0.86, 0.62), "spotDeg": 58.0, "radiusM": 0.052, "glow": 60.0},
    "fStop": 2.2, "exposure": 0.0, "laneX": -22.86,
    "flakes": {"count": 15000, "sizeM": (0.004, 0.013), "glow": 0.25, "fallMs": 1.5},
    "run": {"speedMs": 5.4}, "away": (0.0, 90.0, 0.0),
}
X = CFG["laneX"]
# seconds, eye from/to, look from/to, vertical field of view, focus point, back light (from, watts), warm light (from, watts)
DRIVER = (X, -31.5 + 0.05, 1.42)
def shot(id, seconds, eye, look, fov, back, warm, focus=None, on=None):
    return {"id": id, "seconds": seconds, "eye": eye, "look": look, "fov": fov, "back": back, "warm": warm, "focus": focus, "on": on}


PARKED = ((X + 9.0, -43.0, 11.0), 30000.0)
SHOTS = [
    shot("silhouette", 3.2, ((X - 3.2, -25.6, 0.42), (X - 2.7, -26.4, 0.46)), ((X, -30.6, 1.00), (X, -30.7, 1.02)), 27.0, PARKED, ((X - 8.0, -33.0, 5.0), 350.0)),
    shot("driver", 4.6, ((X - 2.3, -29.4, 1.42), (X - 2.0, -29.7, 1.44)), ((X + 0.05, -31.2, 1.40), (X + 0.05, -31.25, 1.42)), 21.0, ((X + 6.0, -37.0, 6.0), 9000.0), ((X - 3.5, -33.5, 2.2), 120.0), focus=DRIVER),
    shot("reveal", 3.2, ((X - 6.2, -22.0, 0.75), (X - 7.2, -20.6, 0.85)), ((X, -29.6, 1.30), (X, -29.4, 1.40)), 27.0, PARKED, ((X - 8.0, -33.0, 5.0), 500.0)),
    shot("line", 5.2, ((-15.0, -5.6, 0.8), (-16.0, -4.9, 0.85)), ((-31.0, 1.2, 1.30), (-31.0, 1.5, 1.30)), 19.0, ((-58.0, 12.0, 15.0), 60000.0), ((-20.0, 14.0, 6.0), 700.0), focus=(-28.8, 0.4, 1.4)),
    shot("posts", 3.2, ((-41.0, -5.0, 0.7), (-42.0, -4.4, 0.7)), ((-54.9, 0.0, 5.4), (-54.9, 0.0, 5.6)), 40.0, ((-72.0, 6.0, 15.0), 70000.0), ((-45.0, 10.0, 3.0), 500.0)),
    shot("foot", 5.6, ((-19.9, -2.0, 0.26), (-20.1, -1.9, 0.24)), ((-21.4, 0.0, 0.20), (-21.4, 0.0, 0.20)), 22.0, ((-30.0, 7.0, 7.0), 12000.0), ((-16.0, 4.0, 2.0), 160.0)),
    shot("run", 6.6, ((1.2, 13.6, 1.0), (0.4, 13.2, 1.1)), ((-0.5, 0.0, 1.05), (-0.5, 0.0, 1.05)), 17.0, ((3.0, -17.0, 9.0), 42000.0), ((-14.0, -8.0, 6.0), 900.0), on="coach"),
    shot("run to us", 6.4, ((-7.6, 1.5, 0.75), (-5.2, 1.2, 0.95)), ((0.0, 0.0, 1.20), (0.0, 0.0, 1.35)), 20.0, ((16.0, -6.0, 9.0), 36000.0), ((-3.0, 9.0, 4.0), 500.0), on="coach"),
    shot("him", 3.2, ((X - 0.9, -27.5, 1.35), (X - 0.75, -28.0, 1.38)), ((X, -31.2, 1.36), (X, -31.2, 1.40)), 21.0, ((X + 4.0, -41.0, 8.0), 22000.0), ((X - 4.0, -31.0, 2.5), 220.0), focus=DRIVER),
    shot("order", 5.0, ((X + 1.5, -34.2, 1.90), (X + 1.3, -33.8, 1.85)), ((X - 0.35, -28.0, 1.30), (X - 0.35, -28.0, 1.30)), 31.0, ((X - 5.0, -10.0, 13.0), 27000.0), ((X + 5.0, -36.0, 4.0), 260.0), focus=(X - 0.75, -28.4, 1.5)),
    shot("go", 5.6, ((X - 1.9, -12.0, 0.50), (X - 1.7, -12.6, 0.55)), ((X, -24.0, 0.85), (X, -18.0, 0.80)), 24.0, ((X + 5.0, -44.0, 13.0), 46000.0), ((X - 9.0, -22.0, 4.0), 300.0)),
]
for _i, _s in enumerate(SHOTS):
    _s["t"] = (round(sum(q["seconds"] for q in SHOTS[:_i]), 3), round(sum(q["seconds"] for q in SHOTS[:_i + 1]), 3))
PARKA = {"jersey": {"from": 0.495, "sleeve": 0.93, "collarDrop": -0.022, "offset": 0.046, "smooth": 60, "gap": 0.006, "folds": (0.011, 11.0), "solid": 0.004},
         "pants": {"top": 0.573, "hem": 0.075, "offset": 0.024, "smooth": 30, "gap": 0.0054, "folds": (0.005, 12.0), "solid": 0.0016}}
WOOL = {"cut": [(0, 0.052), (70, 0.02), (110, -0.03), (180, -0.05)], "brim": [(0, 0.012), (180, 0.012)], "pad": (0.014, 0.016, 0.022), "thickM": 0.012, "rows": 24, "segments": 64}
CLOTH = {"light": ((0.42, 0.43, 0.45), (0.05, 0.055, 0.07)), "dark": ((0.035, 0.05, 0.085), (0.03, 0.032, 0.04)), "coat": ((0.055, 0.07, 0.10), (0.02, 0.022, 0.028)), "grounds": ((0.16, 0.10, 0.045), (0.03, 0.035, 0.05))}      # jersey, sleeves and legs
ELBOWS = {"_l": (1.0, 0.1, -0.4), "_r": (-1.0, 0.1, -0.4)}
COLD = [{"_l": (-0.074, -0.131, 0.665), "_r": (0.080, -0.153, 0.636)}, {"_l": (0.098, -0.022, 0.555), "_r": (-0.098, -0.022, 0.555)}, None]


def _spot(name, L):
    data = bpy.data.lights.new(name, "SPOT")
    data.color, data.shadow_soft_size, data.spot_size, data.spot_blend = L["color"], L["sizeM"], math.radians(L["spotDeg"]), 0.6
    return mesh.link(bpy.data.objects.new(name, data))


def _aim(lamp, at, target):
    lamp.location = at
    lamp.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def _haze():
    H = CFG["haze"]
    mat = bpy.data.materials.new("haze"); mat.use_nodes = True
    tree = mat.node_tree; tree.nodes.clear()
    out, vol = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Density"].default_value, vol.inputs["Anisotropy"].default_value, vol.inputs["Color"].default_value = H["density"], H["anisotropy"], (*H["color"], 1)
    tree.links.new(vol.outputs[0], out.inputs["Volume"])
    x, y, z = H["boxM"]
    mesh.box("haze", (0.0, 0.0, z / 2 + 0.02), (x, y, z), mat)


def dress(fig, cloth):
    """Winter clothes: the figure's arms and legs in cloth too; only its face and hands' owner stays pale."""
    jersey, limbs = CLOTH[cloth]
    paint = {k: material(f"{fig.name} {k}", lambda g, c=c: g.principled(Base_Color=(*c, 1), Roughness=0.8)) for k, c in (("jersey", jersey), ("limbs", limbs))}
    for obj in fig.root.children_recursive:
        if obj.type != "MESH" or obj is fig.head:
            continue
        for slot in obj.material_slots:
            if slot.material == fig.mats["vinyl"]:
                slot.material = paint["limbs"]
            elif slot.material == fig.mats["kit"]:
                slot.material = paint["jersey"]
    return fig


class Film:
    def __init__(self):
        football.field()
        w = bpy.data.worlds.new("night"); w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value, w.node_tree.nodes["Background"].inputs["Strength"].default_value = (*CFG["world"][0], 1), CFG["world"][1]
        bpy.context.scene.world = w
        _haze()
        SNOW["flakes"].update(CFG["flakes"])
        self.snow, self.fall, self.tractor = Snowfield(lambda y: X, -30.0, 1.3, 1.75), Snowfall(), Tractor(lambda y: X)
        self.back, self.warm = _spot("back", CFG["back"]), _spot("warm", CFG["warm"])
        L = CFG["lamps"]
        glow = draw.glow("headlamp", {"color": L["color"], "strength": L["glow"], "alpha": 1.0})
        self.lamps, self.discs = [], []
        for i, at in enumerate(L["at"]):
            data = bpy.data.lights.new(f"headlamp {i}", "SPOT")
            data.color, data.spot_size, data.spot_blend, data.shadow_soft_size = L["color"], math.radians(L["spotDeg"]), 0.5, 0.03
            lamp = mesh.link(bpy.data.objects.new(data.name, data))
            lamp.location, lamp.rotation_euler, lamp.parent = (at[0], at[1] + 0.06, at[2]), (math.radians(83.0), 0.0, 0.0), self.tractor.root
            disc = draw.sphere(f"disc {i}", L["radiusM"], glow, 12, 16); disc.location, disc.parent = at, self.tractor.root
            self.lamps.append(lamp); self.discs.append(disc)
        self.men = []
        for g, (kit, spots, facing) in enumerate([
                ("light", [(-28.6, -4.6), (-28.3, -2.2), (-28.7, 0.4), (-28.2, 2.6), (-28.8, 5.0)], (-1.0, 0.1)),
                ("dark", [(-31.2, -3.4), (-31.6, -0.8), (-31.0, 1.6), (-31.5, 4.0), (-33.0, 6.4)], (1.0, 0.0)),
                ("dark", [(-10.4, -28.4), (-8.4, -28.9), (-6.0, -28.5), (-3.8, -28.8), (-1.6, -28.3), (0.8, -28.9), (3.0, -28.5), (-12.4, -28.8), (-14.6, -28.4), (5.2, -28.8)], (0.0, 1.0))]):
            for i, at in enumerate(spots):
                self.men.append((g, i, self._statue(kit, (g + i) % 3).copy(f"man {g} {i}"), at, math.radians(facing_deg(facing))))
        self.kicker = dress(football.Player("kicker", 1.83, None).fig, "light")
        self.coach = dress(Figure("coach", 1.80, None, outfit=PARKA), "coat")
        self._driver()
        for man, wool in ((self.coach, (0.02, 0.022, 0.03)), (self.tractor.driver, (0.20, 0.03, 0.025))):
            gear.helmet(man, "wool hat", WOOL, material(f"{man.name} wool", lambda g, c=wool: g.principled(Base_Color=(*c, 1), Roughness=1.0)))
        self.focus = mesh.link(bpy.data.objects.new("focus", None))
        self.cam = camera.create(focus=self.focus, fstop=CFG["fStop"])

    def _driver(self):
        """The man on the tractor in a work coat, in place of the library's plain driver."""
        old = self.tractor.driver
        for obj in (*old.root.children_recursive, old.root):
            bpy.data.objects.remove(obj)
        self.tractor.driver = dress(Figure("henderson", TRACTOR["driver"]["heightM"], None, outfit=PARKA), "grounds")

    statues = {}

    def _statue(self, kit, cold):
        if (kit, cold) not in self.statues:
            fig = dress(football.Player(f"statue {len(self.statues)}", 1.88, None).fig, kit)
            fig.pose(football.POSES["stance"])
            if COLD[cold]:
                fig.hands_to(COLD[cold], ELBOWS)
            fig.plant()
            self.statues[(kit, cold)] = Statue(fig)
        return self.statues[(kit, cold)]

    def update(self, t):
        shot = next(s for s in reversed(SHOTS) if t >= s["t"][0])
        sid, k = shot["id"], progress(t, *shot["t"])
        s = t - shot["t"][0]
        eye, look = lerp3(*shot["eye"], ease(k)), lerp3(*shot["look"], ease(k))
        running = sid.startswith("run")
        x = (6.0 if sid == "run" else -2.0) - CFG["run"]["speedMs"] * s * 0.95
        on = (x, -26.6, 0.0) if shot["on"] else (0.0, 0.0, 0.0)
        eye, look = ([a + b for a, b in zip(p, on)] for p in (eye, look))
        camera.aim(self.cam, eye, look, shot["fov"])
        self.focus.location = shot["focus"] or look
        for lamp, key in ((self.back, "back"), (self.warm, "warm")):
            at, watts = shot[key]
            _aim(lamp, [a + b for a, b in zip(at, on)], look); lamp.data.energy = watts
        # the tractor waits with its lamps off, lights them when it is told to go, then comes at us
        lit = 1.0 if sid == "go" else progress(s, 4.2, 4.3) if sid == "order" else 0.0
        for lamp, disc in zip(self.lamps, self.discs):
            lamp.data.energy = CFG["lamps"]["watts"] * lit
            disc.scale = (1, 1, 1) if lit else (0.001,) * 3
        y = lerp(-27.5, -17.0, k) if sid == "go" else -31.5
        self.tractor.at(y, t, sweeping=sid == "go")
        self.snow.sweep(self.tractor.brush_y() if sid == "go" else -30.0)
        self.fall.update(t, lerp3(eye, look, min(1.0, 9.0 / math.dist(eye, look))))
        for g, i, obj, at, turn in self.men:
            here = (sid == "line" and g < 2) or (running and g == 2)
            beat = 2 * math.pi * (0.23 * t + 0.37 * (3 * g + i))
            obj.location = (*at, 0.0) if here else CFG["away"]
            obj.rotation_euler = (math.radians(1.8) * math.sin(beat), 0.0, turn + math.radians(4.0) * math.sin(0.6 * beat))
        if sid == "foot":
            dig = math.sin(2 * math.pi * 0.9 * s) if s < 3.2 else 0.0
            slip = ease(progress(s, 3.2, 3.5)) * (1 - 0.5 * ease(progress(s, 3.6, 4.4)))
            self.kicker.place((-21.4, 0.0, 0.0), facing_deg((-1.0, 0.0)))
            self.kicker.pose({**football.POSES["stance"], "hip_r": (-14 + 18 * dig - 30 * slip, 0, 0), "knee_r": (14 + 8 * dig, 0, 0), "waist": (10 + 14 * slip, 0, 0)})
            self.kicker.plant()
        else:
            self.kicker.place(CFG["away"], 0.0)
        if running:
            self.coach.place((x, -26.6, 0.0), facing_deg((-1.0, 0.0)))
            self.coach.pose(poses.sprint(s * CFG["run"]["speedMs"] / poses.STRIDE_M)); self.coach.plant()
        elif sid == "order":
            self.coach.place((X - 0.75, -28.3, 0.0), facing_deg((0.25, -1.0)))
            point = ease(progress(s, 1.6, 1.95)) * (1 - ease(progress(s, 6.0, 6.5)))
            self.coach.pose(poses.onto({**poses.STAND, "waist": (8, 0, 0), "neck": (4, 0, 0)}, {"shoulder_l": (40, -62 - 6 * math.sin(7 * s), 0), "elbow_l": (-8, 0, 0), "waist": (6, 0, 22), "neck": (2, 0, 14)}, point))
            self.coach.plant()
        else:
            self.coach.place(CFG["away"], 0.0)

    def targets(self):
        return [(self.cam, ("location", "rotation_euler")), (self.cam.data, ("lens",)), (self.focus, ("location",)), *[(o, ("location", "rotation_euler")) for o in (self.back, self.warm)],
                *[(l.data, ("energy",)) for l in (self.back, self.warm, *self.lamps)], *[(d, ("scale",)) for d in self.discs], *[(m[2], ("location", "rotation_euler")) for m in self.men],
                *self.snow.targets(), *self.fall.targets(), *self.tractor.targets(), *self.kicker.targets(), *self.coach.targets()]


def build(timing):
    film = Film()
    rig.bake(timing, film.update, film.targets(), cuts=[s["t"][0] for s in SHOTS[1:]])
