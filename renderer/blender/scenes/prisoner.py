"""prisoner (prototype): the 1982 snow game told as a night story, first half: from the prison to the coach's order. Shots
on fixed seconds, lit from behind through falling snow and haze. prisoner_2.py is the second half, on the same film set."""
import math

import bpy

from lib import draw, film, gear, mesh, poses, uniform
from lib.figure import Figure
from lib.film import aim, bake, blink, dark_world, haze, on_clock, shot
from lib.motion import ease, facing_deg, lerp
from lib.nodes import material
from lib.snow import LOOK as SNOW, Snowfall, Snowfield
from lib.statue import Statue
from lib.timing import progress
from lib.tractor import LOOK as TRACTOR, Tractor
from sports import football

CFG = {
    "world": ((0.055, 0.085, 0.14), 0.10), "haze": {"density": 0.008, "anisotropy": 0.55, "color": (0.80, 0.88, 1.0), "boxM": (150.0, 150.0, 26.0)},
    # each shot's lights: position (m), watts, colour, size (m)
    "back": {"color": (0.72, 0.85, 1.0), "sizeM": 2.2, "spotDeg": 62.0}, "warm": {"color": (1.0, 0.76, 0.52), "sizeM": 1.0, "spotDeg": 75.0},
    "lamps": {"at": [(-0.17, 1.50, 0.70), (0.17, 1.50, 0.70)], "watts": 900.0, "color": (1.0, 0.86, 0.62), "spotDeg": 58.0, "radiusM": 0.052, "glow": 60.0},
    "fStop": 2.2, "exposure": 0.0, "laneX": -22.86,
    "flakes": {"count": 15000, "sizeM": (0.004, 0.013), "glow": 0.25, "fallMs": 1.5},
    "bank": {"radiusM": 0.065, "points": 260, "jitterM": (-0.045, 0.05)}, "spray": {"count": 420, "sizeM": (0.003, 0.012)},
    "run": {"speedMs": 5.4}, "away": (0.0, 90.0, 0.0),
    # the stadium behind everything: banks of floodlights on the rim (out of focus they are discs of light), the crowd just lit
    "banks": {"at": [(-52, 63), (-18, 65), (16, 65), (50, 63), (-52, -63), (-18, -65), (16, -65), (50, -63), (-73, 26), (-73, -26), (73, 26), (73, -26)], "zM": 23.0,
              "grid": (7, 2), "gapM": 1.25, "lampM": 0.40, "color": (0.80, 0.90, 1.0), "glow": 26.0},
    "stands": {"at": [(0, 24, 58), (0, -24, -58), (-34, 0, 0), (34, 0, 0)], "zM": 20.0, "watts": 16000.0, "color": (0.62, 0.76, 1.0), "sizeM": 34.0},
}
X = CFG["laneX"]
# seconds, eye from/to, look from/to, vertical field of view, focus point, back light (from, watts), warm light (from, watts)
DRIVER = (X - 0.05, -31.42, 1.44)
PARKED = ((X + 9.0, -43.0, 11.0), 30000.0)
HEAD = 1.66                                              # a standing man's eyes, metres
SIDE = -26.6                                             # the sideline the coach comes down
SHOTS = [
    shot("silhouette", 3.5, ((X - 3.2, -25.6, 0.42), (X - 2.7, -26.4, 0.46)), ((X, -30.6, 1.00), (X, -30.7, 1.02)), 27.0, PARKED, ((X - 8.0, -33.0, 5.0), 350.0)),
    shot("driver", 3.4, ((X - 1.55, -29.75, 1.40), (X - 1.40, -29.85, 1.42)), ((X, -31.40, 1.47), (X, -31.42, 1.48)), 14.0, ((X + 6.0, -37.0, 6.0), 9000.0), ((X - 2.8, -28.6, 2.2), 480.0), face=("henderson", 0.1)),
    shot("reveal", 2.4, ((X - 6.2, -22.0, 0.75), (X - 7.2, -20.6, 0.85)), ((X, -29.6, 1.30), (X, -29.4, 1.40)), 27.0, PARKED, ((X - 8.0, -33.0, 5.0), 500.0)),
    shot("line", 4.9, ((-15.0, -5.6, 0.8), (-16.0, -4.9, 0.85)), ((-31.0, 1.2, 1.30), (-31.0, 1.5, 1.30)), 19.0, ((-58.0, 12.0, 15.0), 60000.0), ((-20.0, 14.0, 6.0), 900.0), focus=(-28.8, 0.4, 1.4)),
    shot("posts", 3.2, ((-41.0, -5.0, 0.7), (-42.0, -4.4, 0.7)), ((-54.9, 0.0, 5.4), (-54.9, 0.0, 5.6)), 40.0, ((-72.0, 6.0, 15.0), 70000.0), ((-45.0, 10.0, 3.0), 500.0)),
    shot("foot", 2.4, ((-19.9, -2.0, 0.26), (-20.1, -1.9, 0.24)), ((-21.4, 0.0, 0.20), (-21.4, 0.0, 0.20)), 22.0, ((-30.0, 7.0, 7.0), 12000.0), ((-16.0, 4.0, 2.0), 160.0)),
    shot("cold", 2.9, ((-18.55, -0.75, 1.68), (-18.75, -0.68, 1.70)), ((-21.4, 0.0, 1.70), (-21.4, 0.0, 1.71)), 7.0, ((-30.0, 7.0, 7.0), 16000.0), ((-18.2, -2.2, 2.3), 420.0), face=("kicker", 0.03)),
    shot("run", 3.5, ((1.2, 13.6, 1.0), (0.4, 13.2, 1.1)), ((-0.5, 0.0, 1.05), (-0.5, 0.0, 1.05)), 17.0, ((3.0, -17.0, 9.0), 42000.0), ((-14.0, -8.0, 6.0), 900.0), on="coach"),
    shot("looking", 2.1, ((-2.35, 0.95, 1.60), (-2.15, 0.90, 1.62)), ((0.0, 0.0, HEAD - 0.03), (0.0, 0.0, HEAD - 0.02)), 11.0, ((14.0, -7.0, 9.0), 30000.0), ((-2.6, 2.6, 2.2), 520.0), on="coach", face=("coach", 0.07)),
    shot("run to us", 3.7, ((-7.6, 1.5, 0.75), (-5.2, 1.2, 0.95)), ((0.0, 0.0, 1.20), (0.0, 0.0, 1.35)), 20.0, ((16.0, -6.0, 9.0), 36000.0), ((-3.0, 9.0, 4.0), 700.0), on="coach"),
    shot("him", 2.7, ((X - 0.75, -28.4, 1.36), (X - 0.55, -28.9, 1.40)), ((X, -31.40, 1.46), (X, -31.42, 1.49)), 11.0, ((X + 4.0, -41.0, 8.0), 22000.0), ((X - 2.8, -28.0, 2.3), 640.0), face=("henderson", 0.08)),
    shot("order", 1.6, ((X + 1.5, -34.2, 1.90), (X + 1.4, -34.0, 1.87)), ((X - 0.35, -28.0, 1.30), (X - 0.35, -28.0, 1.30)), 31.0, ((X - 5.0, -10.0, 13.0), 27000.0), ((X + 5.0, -36.0, 4.0), 420.0), focus=(X - 0.75, -28.4, 1.5)),
    shot("says", 2.2, ((X - 0.10, -30.6, 1.52), (X - 0.14, -30.4, 1.54)), ((X - 0.75, -28.3, HEAD - 0.06), (X - 0.75, -28.3, HEAD - 0.05)), 10.0, ((X - 6.0, -14.0, 11.0), 24000.0), ((X + 1.5, -30.9, 2.2), 480.0), face=("coach", 0.05)),
    shot("hears", 2.1, ((X - 0.80, -29.55, 1.44), (X - 0.74, -29.70, 1.44)), ((X, -31.40, 1.50), (X, -31.42, 1.51)), 8.5, ((X + 4.0, -41.0, 8.0), 22000.0), ((X - 2.4, -29.0, 2.2), 480.0), face=("henderson", 0.04)),
    shot("go", 2.6, ((X - 1.9, -12.0, 0.50), (X - 1.7, -12.6, 0.55)), ((X, -24.0, 0.85), (X, -18.0, 0.80)), 24.0, ((X + 5.0, -44.0, 13.0), 46000.0), ((X - 9.0, -22.0, 4.0), 300.0)),
]


on_clock(SHOTS)
# the men who only stand: uniform, pose (None: against the cold), places, facing
CROWD = [
    ("light", None, [(-28.6, -4.6), (-28.3, -2.2), (-28.7, 0.4), (-28.2, 2.6), (-28.8, 5.0)], (-1.0, 0.1)),
    ("dark", None, [(-31.2, -3.4), (-31.6, -0.8), (-31.0, 1.6), (-31.5, 4.0), (-33.0, 6.4)], (1.0, 0.0)),
    ("light", None, [(-10.4, -28.4), (-8.4, -28.9), (-6.0, -28.5), (-3.8, -28.8), (-1.6, -28.3), (0.8, -28.9), (3.0, -28.5), (-12.4, -28.8), (-14.6, -28.4), (5.2, -28.8)], (0.0, 1.0)),
]
WOOL = {"cut": [(0, 0.048), (50, 0.040), (80, 0.016), (110, -0.014), (180, -0.050)], "brim": [(0, 0.008), (180, 0.008)], "pad": (0.010, 0.011, 0.026), "full": 0.80, "thickM": 0.009, "rows": 24, "segments": 64}
CLOTH = {   # two neutral uniforms, nobody's real colours
    "light": {"jersey": (0.52, 0.54, 0.57), "pants": (0.045, 0.05, 0.06), "sleeves": (0.06, 0.065, 0.075), "socks": (0.50, 0.51, 0.53),
              "stripe": (0.045, 0.05, 0.06), "gloves": (0.012, 0.012, 0.014), "helmet": (0.055, 0.06, 0.072)},
    "dark": {"jersey": (0.030, 0.042, 0.075), "pants": (0.36, 0.37, 0.39), "sleeves": (0.30, 0.31, 0.33), "socks": (0.030, 0.042, 0.075),
             "stripe": (0.52, 0.53, 0.55), "gloves": (0.012, 0.012, 0.014), "helmet": (0.030, 0.036, 0.055)}}
# where the stripes run: socks (heights) and jersey sleeves (shares of the arm), fractions; the pants' seam (how far to the side)
STRIPES = {"socks": (0.200, 0.226), "sleeve": (0.33, 0.40), "seam": 0.93, "glove": 0.97, "armR": 0.085}
FOLDS = {"jersey": 0.016, "pants": 0.013, "sleeves": 0.007, "socks": 0.005, "stripe": 0.010, "gloves": 0.004}      # how deep the cloth creases, metres
TINTS = {"coach": {"clothes": (0.62, 0.66, 0.80), "hair": (0.45, 0.36, 0.30), "brows": (0.8, 0.7, 0.6)}, "henderson": {"clothes": (1.0, 0.80, 0.55), "brows": (1.1, 0.8, 0.55)}}
FACES = ("player1", "player2", "player3")
ELBOWS = {"_l": (1.0, 0.1, -0.4), "_r": (-1.0, 0.1, -0.4)}
STILL = {"block": football.POSES["block"], "cheer": poses.CELEBRATE}
COLD = [{"_l": (-0.074, -0.131, 0.665), "_r": (0.080, -0.153, 0.636)}, {"_l": (0.098, -0.022, 0.555), "_r": (-0.098, -0.022, 0.555)}, None]


def knit(g, color):
    """Ribbed wool: ribs running up the hat, fuzz between them."""
    ribs = g.node("ShaderNodeTexWave", {"Vector": g.coords(), "Scale": 34.0, "Distortion": 1.2, "Detail": 2.0, "Detail Scale": 6.0})
    fuzz = g.noise(g.coords(), 500.0, 4.0)
    height = g.math("ADD", (ribs, 0), (g.math("MULTIPLY", (fuzz, 0), 0.6), 0))
    dark = tuple(0.45 * c for c in color)
    return g.principled(Base_Color=g.mix((height, 0), (*dark, 1), (*color, 1)), Roughness=1.0, Sheen_Weight=0.6, Normal=(g.bump((height, 0), 0.7, 0.004), "Normal"))


def player(name, height, cloth, person):
    """A player in a winter uniform."""
    man = football.Player(name, height, accent=CLOTH[cloth]["helmet"], person=person, outfit=football.WINTER)
    dress(man.fig, cloth)
    return man


def dress(fig, cloth):
    return uniform.wear(fig, cloth, CLOTH[cloth], FOLDS, STRIPES)


def _stadium_lights():
    """The floodlight banks on the rim and the light that falls on the crowd (kept out of the haze)."""
    B, S = CFG["banks"], CFG["stands"]
    glow = draw.glow("floodlight", {"color": B["color"], "strength": B["glow"], "alpha": 1.0})
    for x, y in B["at"]:
        along = (0, 1) if abs(x) > 70 else (1, 0)
        for i in range(B["grid"][0]):
            for j in range(B["grid"][1]):
                off = (i - (B["grid"][0] - 1) / 2) * B["gapM"]
                lamp = draw.sphere(f"flood {x} {y} {i} {j}", B["lampM"], glow, 8, 12)
                lamp.location = (x + along[0] * off, y + along[1] * off, B["zM"] + j * B["gapM"])
    for x, y0, y in S["at"]:
        data = bpy.data.lights.new("stands", "AREA"); data.energy, data.color, data.size = S["watts"], S["color"], S["sizeM"]
        obj = mesh.link(bpy.data.objects.new("stands", data)); obj.visible_volume_scatter = False
        aim(obj, (x, y0, S["zM"]), (x if y else (72 if x > 0 else -72), y, 9.0))


class Film(film.Film):
    """The set, the cast and the camera of the night; a half gives its shots and acts them out (play)."""
    shots, look, crowd, lane_to = SHOTS, CFG, CROWD, 1.3

    @staticmethod
    def lane(y):
        """x of the middle of the swept lane at y."""
        return X

    def set(self):
        football.field()
        dark_world(*CFG["world"]); haze(CFG["haze"]); _stadium_lights()
        SNOW["flakes"].update(CFG["flakes"]); SNOW["bank"].update(CFG["bank"]); TRACTOR["spray"].update(CFG["spray"])
        self.snow, self.fall, self.tractor = Snowfield(self.lane, -30.0, self.lane_to, 1.75), Snowfall(), Tractor(self.lane)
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
        for g, (kit, pose, spots, facing) in enumerate(self.crowd):
            for i, at in enumerate(spots):
                self.men.append((g, i, self._statue(kit, (g + i) % 3, pose).copy(f"man {g} {i}"), at, math.radians(facing_deg(facing))))
        self._driver()
        gear.helmet(self.tractor.driver, "wool hat", WOOL, material("red wool", lambda g: knit(g, (0.20, 0.03, 0.025))))
        self.faces["henderson"] = self.tractor.driver

    def cast(self):
        """The men who act in this half (besides the driver); returns them."""
        self.kicker = player("kicker", 1.83, "light", "player2").fig
        self.coach = Figure("coach", 1.80, person="coach", tints=TINTS["coach"])
        self.faces.update(coach=self.coach, kicker=self.kicker)
        return [self.kicker, self.coach]

    def _driver(self):
        """The man on the tractor in a work coat, in place of the library's plain driver."""
        old = self.tractor.driver
        for obj in (*old.root.children_recursive, old.root):
            bpy.data.objects.remove(obj)
        self.tractor.driver = Figure("henderson", TRACTOR["driver"]["heightM"], person="henderson", tints=TINTS["henderson"])

    statues = {}

    def _statue(self, kit, cold, pose=None):
        """A player standing for good: in a pose, or against the cold in one of three ways."""
        if (kit, cold, pose) not in self.statues:
            fig = player(f"statue {len(self.statues)}", 1.88, kit, FACES[cold]).fig
            fig.pose(STILL[pose] if pose else football.POSES["stance"])
            if COLD[cold] and not pose:
                fig.hands_to(COLD[cold], ELBOWS)
            fig.plant()
            self.statues[(kit, cold, pose)] = Statue(fig)
        return self.statues[(kit, cold, pose)]

    def air(self, t, at):
        self.fall.update(t, at)

    def tractor_at(self, y, t, going, lit=None, clean=-30.0):
        """The tractor at y on its lane, its brush turning when it is going, and the lane clean behind it (standing: clean up
        to `clean`); its lamps are lit when it is going, or as `lit` says."""
        lit = going if lit is None else lit
        for lamp, disc in zip(self.lamps, self.discs):
            lamp.data.energy = CFG["lamps"]["watts"] * lit
            disc.scale = (1, 1, 1) if lit else (0.001,) * 3
        self.tractor.at(y, t, sweeping=going)
        self.snow.sweep(self.tractor.brush_y() if going else clean)

    def stand(self, t, here):
        """The still men shift on their feet; here(group): whether the group is on set."""
        for g, i, obj, at, turn in self.men:
            beat = 2 * math.pi * (0.23 * t + 0.37 * (3 * g + i))
            obj.location = (*at, 0.0) if here(g) else CFG["away"]
            obj.rotation_euler = (math.radians(1.8) * math.sin(beat), 0.0, turn + math.radians(4.0) * math.sin(0.6 * beat))

    def play(self, sid, s, k, t):
        """Everybody's part in shot sid, s seconds (k of the way) in; returns where the camera's own coordinates start."""
        running, stopped = sid.startswith("run"), sid == "looking"
        x = -4.0 if stopped else (6.0 if sid == "run" else -2.0) - CFG["run"]["speedMs"] * s * 0.95
        on = (x, SIDE, 0.0) if running or stopped else (0.0, 0.0, 0.0)
        # the tractor waits with its lamps off, lights them when it is told to go, then comes at us
        self.tractor_at(lerp(-27.5, -17.0, k) if sid == "go" else -31.5, t, sid == "go")
        self.stand(t, lambda g: (sid == "line" and g < 2) or ((running or stopped) and g == 2))
        if sid == "foot":
            dig = math.sin(2 * math.pi * 0.9 * s) if s < 1.1 else 0.0
            slip = ease(progress(s, 1.1, 1.4)) * (1 - 0.5 * ease(progress(s, 1.6, 2.2)))
            self.kicker.place((-21.4, 0.0, 0.0), facing_deg((-1.0, 0.0)))
            self.kicker.pose({**football.POSES["stance"], "hip_r": (-14 + 18 * dig - 30 * slip, 0, 0), "knee_r": (14 + 8 * dig, 0, 0), "waist": (10 + 14 * slip, 0, 0)})
            self.kicker.plant()
        elif sid == "cold":
            shiver, breath = 0.5 * math.sin(2 * math.pi * 7.0 * s) * (0.6 + 0.4 * math.sin(3.1 * s)), 0.5 + 0.5 * math.sin(2 * math.pi * 0.55 * s)
            self.kicker.place((-21.4, 0.0, 0.0), facing_deg((1.0, -0.12)))
            self.kicker.pose({**football.POSES["stance"], "neck": (6 - 2.0 * breath, 0, -5 + 9 * ease(progress(s, 0.9, 1.7)) + shiver), "waist": (4, 0, 0.6 * shiver)})
            self.kicker.plant()
            self.kicker.person.express(frown=0.55, talk=0.10 + 0.14 * breath, blink=blink(s, 0.7, 2.2))
        else:
            self.kicker.place(CFG["away"], 0.0)
        if running:
            self.coach.place((x, SIDE, 0.0), facing_deg((-1.0, 0.0)))
            self.coach.person.express(frown=0.5, talk=0.18, blink=blink(s, 1.3))
            self.coach.pose(poses.sprint(s * CFG["run"]["speedMs"] / poses.STRIDE_M)); self.coach.plant()
        elif stopped:
            self.coach.place((x, SIDE, 0.0), facing_deg((-1.0, 0.25)))
            scan = 26 * math.cos(math.pi * ease(progress(s, 0.25, 1.35)))
            self.coach.pose({**poses.STAND, "waist": (9, 0, 0.35 * scan), "neck": (-9, 0, scan)}); self.coach.plant()
            self.coach.person.express(frown=0.75 * (1 - ease(progress(s, 1.35, 1.6))) , talk=0.16 + 0.05 * math.sin(9 * s), blink=blink(s, 0.75))
        elif sid in ("order", "says", "hears"):
            self.coach.place((X - 0.75, -28.3, 0.0), facing_deg((0.25, -1.0)))
            point = ease(progress(s, 0.0, 0.35)) if sid == "order" else ease(progress(s, 1.0, 1.25)) if sid == "says" else 1.0
            jab = math.sin(7 * s)
            self.coach.pose(poses.onto({**poses.STAND, "waist": (10, 0, 0), "neck": (-9, 0, 0)}, {"shoulder_l": (40, -62 - 6 * jab, 0), "elbow_l": (-8, 0, 0), "waist": (9, 0, 12), "neck": (-9 + 2.5 * jab, 0, -6)}, point))
            self.coach.plant()
            mouth = max(0.0, 0.42 * math.sin(2 * math.pi * 3.1 * s) + 0.25 * math.sin(2 * math.pi * 5.3 * s + 1.0))
            self.coach.person.express(frown=0.85, talk=mouth, blink=blink(s, 1.55))
        else:
            self.coach.place(CFG["away"], 0.0)
        self._drive(sid, s)
        return on

    def _drive(self, sid, s):
        """The man at the wheel: waits, sees that it is him they want, and takes it."""
        man = self.tractor.driver
        look = {"driver": (4, 0, 14 - 10 * ease(progress(s, 1.2, 2.0))), "him": (10 - 13 * ease(progress(s, 0.5, 1.0)), 0, 8), "order": (-4, 0, 10), "says": (-4, 0, 10),
                "hears": (-4 + 7 * math.sin(math.pi * progress(s, 1.25, 1.75)), 0, 10)}.get(sid, (4, 0, 0))
        man.pose({**TRACTOR["driver"]["pose"], "neck": look})
        self.tractor.hold_wheel()
        man.person.express(**{"him": {"raise": 0.7 * ease(progress(s, 0.9, 1.2)), "blink": blink(s, 0.62, 1.5)}, "hears": {"frown": 0.35, "press": 0.8 * ease(progress(s, 0.9, 1.3)), "blink": blink(s, 0.5)},
                              "driver": {"frown": 0.25, "blink": blink(s, 0.9, 2.6)}}.get(sid, {"frown": 0.2}))

    def targets(self):
        return [*super().targets(), *[(l.data, ("energy",)) for l in self.lamps], *[(d, ("scale",)) for d in self.discs], *[(m[2], ("location", "rotation_euler")) for m in self.men],
                *self.snow.targets(), *self.fall.targets(), *self.tractor.targets()]


def build(timing):
    bake(Film(), timing)
