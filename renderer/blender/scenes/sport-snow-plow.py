"""sport-snow-plow: a tractor sweeps one clean spot in the snow, and wins an NFL game.

The whole field lies under a sheet of snow with one lane left out of it. That lane is filled with
snow slabs that vanish one by one as the sweeper's brush passes, so the turf shows only where it has
been. The tractor drives across the field (along Y) to the spot of the kick, which goes toward -X."""
import math
import random

import bpy
from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg
from lib.nodes import material
from lib.timing import progress
from sports import football

LIGHT, DARK = None, (0.05, 0.055, 0.07)
CFG = {
    "yards": 33, "snapAheadYards": 7, "end": -1, "kickerM": 1.83, "menM": 1.88, "gravityMs2": 9.81,
    "snow": {"deepM": 0.055, "groundM": 250.0, "color": (0.80, 0.84, 0.90), "shade": (0.60, 0.66, 0.76), "patchScale": 0.5, "grainScale": 45.0, "rough": 0.85, "bumpM": 0.03},
    "lane": {"widthM": 1.75, "fromY": -30.0, "toY": 1.3, "slabM": 0.35, "bankM": 0.09},
    "flakes": {"count": 5200, "sizeM": (0.008, 0.017), "boxM": (30.0, 30.0, 11.0), "fallMs": 1.5, "driftMs": 0.5, "seed": 12, "color": (0.95, 0.97, 1.0), "glow": 0.5},
    # the tractor (metres; it drives along +Y, x across, y from its rear axle): made of plain shapes
    "tractor": {
        "body": (0.62, 0.16, 0.03), "dark": (0.03, 0.03, 0.035), "bristle": (0.42, 0.36, 0.18), "seat": (0.05, 0.05, 0.055),
        "boxes": [("hood", (0.0, 1.02, 0.66), (0.50, 0.92, 0.40), "body"), ("frame", (0.0, 0.62, 0.40), (0.34, 1.60, 0.14), "dark"),
                  ("fenders", (0.0, 0.0, 0.70), (0.98, 0.70, 0.07), "body"), ("seat base", (0.0, 0.08, 0.78), (0.44, 0.42, 0.10), "seat"),
                  ("seat back", (0.0, -0.13, 0.98), (0.44, 0.09, 0.36), "seat"), ("brush cover", (0.0, 2.02, 0.56), (1.62, 0.42, 0.05), "body"),
                  ("arm", (0.0, 1.70, 0.36), (0.14, 0.62, 0.10), "dark")],
        "wheels": [((-0.44, 0.0), 0.36, 0.24), ((0.44, 0.0), 0.36, 0.24), ((-0.38, 1.18), 0.22, 0.16), ((0.38, 1.18), 0.22, 0.16)],
        "lug": {"count": 12, "size": (0.05, 0.03)}, "brush": {"y": 2.02, "radiusM": 0.27, "widthM": 1.55, "rings": 14, "turnRadS": 16.0},
        "wheelAt": {"y": 0.62, "z": 1.02, "radiusM": 0.17, "tubeM": 0.016, "tiltDeg": 38.0},
        "driver": {"heightM": 1.76, "kit": (0.10, 0.12, 0.07), "at": (0.0, 0.02), "liftM": -0.03,
                   "pose": {"hip_l": (-84, -8, 0), "knee_l": (72, 0, 0), "hip_r": (-84, 8, 0), "knee_r": (72, 0, 0), "waist": (6, 0, 0), "fingers_l": (70, 40, 0), "fingers_r": (70, 40, 0)}},
        "spray": {"count": 240, "sizeM": (0.008, 0.032), "seconds": 0.7, "speedMs": (1.2, 3.4), "upMs": (1.0, 2.8), "seed": 4},
    },
    "drive": [                                               # where the tractor's rear axle is along the field (m)
        {"when": ("scene", "hook"), "v": -15.0}, {"when": ("sceneEnd", "hook"), "v": -6.5, "hold": True},
        {"when": ("scene", "when"), "v": -40.0, "cut": True}, {"when": ("scene", "plow"), "v": -31.5, "cut": True}, {"when": ("word", "He drives", "plow"), "v": -31.5},
        {"when": ("word", "cleans", "plow", -0.05), "v": -14.0, "hold": True}, {"when": ("word", "cleans", "plow"), "v": -9.0, "cut": True},
        {"when": ("word", "right", "plow"), "v": -1.4}, {"when": ("sceneEnd", "plow"), "v": -0.9, "hold": True},
        {"when": ("scene", "kick"), "v": -40.0, "cut": True}, {"when": ("scene", "driver"), "v": -27.0, "cut": True}, {"when": ("sceneEnd", "close"), "v": -25.4},
    ],
    # how far the lane is swept (the brush, along the field) once he has gone, or before he comes
    "swept": [{"scene": "kick", "to": 9.0}, {"scene": "driver", "to": -23.0}, {"scene": "close", "to": -23.0}],
    "line": {"count": 7, "spacingM": 0.95, "backM": 0.55, "wingBackM": 1.3, "wingOutM": 1.0, "rushGapM": 1.05}, "lineScenes": ("slip", "kick"),
    # before the snow stopped them: the last huddles standing about in it
    "waiting": {"scenes": ("hook", "when", "plow"), "light": [(1.6, 2.6), (2.5, 3.8), (1.1, 4.4), (3.1, 2.4)], "dark": [(-2.2, 3.4), (-3.2, 2.4), (-3.6, 4.0), (-2.0, 5.0)]},
    "slip": {"at": ("word", "But", "slip"), "from": (3.4, 0.0), "digHz": 1.3},
    "coach": {"at": (2.3, -28.6), "heightM": 1.80, "kit": (0.06, 0.07, 0.10), "from": ("word", "waves", "plow", -0.2), "to": ("word", "He drives", "plow", 0.6), "hz": 1.6},
    "angry": {"scene": "kick", "at": (-4.2, -4.4), "facing": (0.75, 0.65), "to": ("word", "The kick", "kick"), "heightM": 1.82, "kit": (0.05, 0.055, 0.07), "hz": 2.6},
    "clock": [{"when": ("scene", "kick"), "v": -2.2}, {"when": ("word", "The kick", "kick", 0.1), "v": -0.45}, {"when": ("word", "up", "kick"), "v": 0.35},
              {"when": ("word", "good", "kick"), "v": 1.9}, {"when": ("sceneEnd", "kick"), "v": 3.4}],
    "flight": {"seconds": 2.0, "overBarM": 1.9, "beyondS": 0.35, "spinRadS": 13.0},
    "trail": {"color": (1.0, 0.70, 0.16), "strength": 4.0, "alpha": 0.9, "radiusM": 0.05, "samples": 120, "fromS": 0.12},
    "fStop": 6.3,
    "camera": [
        {"when": ("scene", "hook"), "on": "tractor", "eye": (-3.6, 7.4, 1.5), "look": (0.1, 1.0, 0.95), "fov": 40.0},
        {"when": ("sceneEnd", "hook"), "on": "tractor", "eye": (-2.7, 5.6, 1.1), "look": (0.05, 1.0, 0.95), "fov": 40.0},
        {"when": ("scene", "when"), "on": "spot", "eye": (15.0, -11.0, 7.0), "look": (-0.8, 3.2, 0.9), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "when"), "on": "spot", "eye": (9.5, -7.5, 3.4), "look": (-0.6, 3.2, 1.1), "fov": 46.0},
        {"when": ("scene", "slip"), "on": "spot", "eye": (9.6, -1.3, 1.9), "look": (-10.0, -0.1, 2.1), "fov": 44.0, "cut": True},
        {"when": ("word", "But", "slip", -0.001), "on": "spot", "eye": (8.8, -1.1, 1.8), "look": (-10.0, -0.1, 1.9), "fov": 44.0},
        {"when": ("word", "But", "slip"), "on": "spot", "eye": (1.5, -1.9, 0.95), "look": (3.25, 0.0, 0.22), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "slip"), "on": "spot", "eye": (1.8, -1.5, 0.75), "look": (3.25, 0.0, 0.16), "fov": 34.0},
        {"when": ("scene", "plow"), "on": "bench", "eye": (3.3, 6.4, 1.5), "look": (1.35, -0.4, 1.10), "fov": 44.0, "cut": True},
        {"when": ("word", "He drives", "plow", -0.001), "on": "bench", "eye": (2.9, 5.9, 1.4), "look": (1.25, -0.4, 1.10), "fov": 44.0},
        {"when": ("word", "He drives", "plow"), "on": "tractor", "eye": (3.4, 7.4, 1.5), "look": (0.1, 0.8, 0.95), "fov": 42.0, "cut": True},
        {"when": ("word", "cleans", "plow", -0.05), "on": "tractor", "eye": (2.7, 6.0, 1.4), "look": (0.0, 1.0, 0.95), "fov": 42.0},
        {"when": ("word", "cleans", "plow"), "on": "spot", "eye": (4.6, -11.5, 7.6), "look": (0.0, -2.2, 0.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "plow"), "on": "spot", "eye": (3.4, -7.0, 5.4), "look": (0.0, 0.2, 0.2), "fov": 44.0},
        {"when": ("scene", "kick"), "on": "spot", "eye": (-7.0, -6.9, 1.6), "look": (-3.6, -3.4, 1.40), "fov": 42.0, "cut": True},
        {"when": ("word", "The kick", "kick", -0.001), "on": "spot", "eye": (-6.7, -6.5, 1.6), "look": (-3.8, -3.6, 1.45), "fov": 42.0},
        {"when": ("word", "The kick", "kick"), "on": "spot", "eye": (6.6, -2.0, 1.4), "look": (-4.0, 0.0, 1.9), "fov": 46.0, "cut": True},
        {"when": ("word", "and it", "kick", -0.001), "on": "spot", "eye": (5.8, -1.6, 1.5), "look": (-14.0, 0.0, 5.0), "fov": 44.0},
        {"when": ("word", "and it", "kick"), "on": "posts", "eye": (-9.0, -2.2, 1.7), "look": (3.0, 0.0, 5.0), "fov": 60.0, "cut": True},
        {"when": ("sceneEnd", "kick"), "on": "posts", "eye": (-8.0, -1.8, 1.7), "look": (1.0, 0.0, 4.9), "fov": 58.0},
        {"when": ("scene", "driver"), "on": "tractor", "eye": (-3.4, 3.4, 1.7), "look": (0.0, 0.35, 1.10), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "driver"), "on": "tractor", "eye": (-2.5, 2.9, 1.6), "look": (0.0, 0.20, 1.25), "fov": 38.0},
        {"when": ("scene", "close"), "on": "tractor", "eye": (2.5, 3.0, 1.5), "look": (0.0, 0.15, 1.25), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "tractor", "eye": (3.0, 4.4, 1.6), "look": (0.0, 0.4, 1.10), "fov": 40.0},
    ],
    "away": (0.0, 80.0, 0.0), "hide": (0.0, 0.0, -50.0),
}
KICK_WAY, RUSH_WAY, ACROSS = (-1.0, 0.0), (1.0, 0.0), (0.0, 1.0)


def _paint(name, color, rough=0.45):
    return material(name, lambda g: g.principled(Base_Color=(*color, 1), Roughness=rough))


def _snow():
    S = CFG["snow"]

    def build(g):
        co = g.coords()
        color = g.mix((g.noise(co, S["patchScale"], 5), "Factor"), (*S["shade"], 1), (*S["color"], 1))
        bump = g.bump((g.noise(co, S["grainScale"], 6, 0.65), "Factor"), 0.8, S["bumpM"])
        return g.principled(Base_Color=color, Roughness=S["rough"], Normal=(bump, "Normal"), Subsurface_Weight=0.15)

    return material("snow", build)


class Snowfield:
    """Snow over everything but one lane across the field at x; the lane's own slabs vanish up to
    where it has been swept, leaving a low bank on each side."""

    def __init__(self, x):
        S, L = CFG["snow"], CFG["lane"]
        mat, h, g, w = _snow(), S["deepM"], S["groundM"] / 2, L["widthM"] / 2
        for name, (x0, x1), (y0, y1) in (("left", (-g, x - w), (-g, g)), ("right", (x + w, g), (-g, g)),
                                         ("before", (x - w, x + w), (-g, L["fromY"])), ("after", (x - w, x + w), (L["toY"], g))):
            mesh.box(f"snow {name}", ((x0 + x1) / 2, (y0 + y1) / 2, h / 2), (x1 - x0, y1 - y0, h), mat)
        n = round((L["toY"] - L["fromY"]) / L["slabM"])
        deep = (L["toY"] - L["fromY"]) / n
        self.slabs = []
        for i in range(n):
            y = L["fromY"] + (i + 0.5) * deep
            self.slabs.append((y, mesh.box(f"slab {i}", (x, y, h / 2), (2 * w, deep, h), mat)))
        ys = [L["fromY"] + j * (L["toY"] - L["fromY"]) / 80 for j in range(81)]
        rng = random.Random(7)
        self.banks = [draw.tube(f"bank {side}", [(x + side * (w + 0.02 + rng.uniform(-0.04, 0.05)), y, h * 0.7) for y in ys], L["bankM"], mat) for side in (-1, 1)]

    def sweep(self, y):
        L = CFG["lane"]
        for at, slab in self.slabs:
            slab.location.z = -1.0 if at < y else 0.0
        for bank in self.banks:
            draw.reveal(bank, 0.0, progress(y, L["fromY"], L["toY"]))

    def targets(self):
        return [*[(s, ("location",)) for _, s in self.slabs], *[x for b in self.banks for x in draw.reveal_targets(b)]]


class Snowfall:
    """Flakes in a box round a point, falling for ever: two copies of one mesh, one above the other."""

    def __init__(self):
        F = CFG["flakes"]
        rng, (bx, by, bz) = random.Random(F["seed"]), F["boxM"]
        mat = material("flakes", lambda g: g.principled(Base_Color=(*F["color"], 1), Roughness=0.9, Emission_Color=(*F["color"], 1), Emission_Strength=F["glow"]))
        verts, faces = [], []
        for _ in range(F["count"]):
            c, r, n = Vector((rng.uniform(-bx, bx) / 2, rng.uniform(-by, by) / 2, rng.uniform(0, bz))), rng.uniform(*F["sizeM"]), len(verts)
            verts += [c + Vector(d) * r for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
            faces += [(n + a, n + b, n + e) for a, b, e in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
        first = mesh.mesh_object("flakes", verts, faces, mat)
        self.copies = [first, mesh.link(first.copy())]

    def update(self, t, centre):
        F = CFG["flakes"]
        height = F["boxM"][2]
        for i, obj in enumerate(self.copies):
            obj.location = (centre[0] + F["driftMs"] * math.sin(0.7 * t), centre[1], i * height - (F["fallMs"] * t) % height)

    def targets(self):
        return [(o, ("location",)) for o in self.copies]


class Tractor:
    """A small tractor with a turning brush in front and its driver, hung from one empty at the
    middle of its rear axle on the ground; at(y) drives it along the lane at x."""

    def __init__(self, x):
        T = CFG["tractor"]
        self.x, self.root = x, mesh.link(bpy.data.objects.new("tractor", None))
        mats = {k: _paint(f"tractor {k}", T[k], 0.35 if k == "body" else 0.7) for k in ("body", "dark", "bristle", "seat")}
        for name, at, size, key in T["boxes"]:
            part = self._hang(mesh.box(name, at, size, mats[key]))
            soft = part.modifiers.new("soft", "BEVEL")
            soft.width, soft.segments = min(size) * 0.3, 3
        self.wheels = [self._wheel(i, at, r, w, mats["dark"]) for i, (at, r, w) in enumerate(T["wheels"])]
        B = T["brush"]
        half, n = B["widthM"] / 2, 4 * B["rings"]
        profile = [(-half, 0.0), *[(-half + 2 * half * i / n, B["radiusM"] * (1.0 if i % 4 in (1, 2) else 0.86)) for i in range(n + 1)], (half, 0.0)]
        self.brush = self._hang(mesh.lathe("brush", profile, 28, mats["bristle"]))
        self.brush.location, self.brush.rotation_mode = (0.0, B["y"], B["radiusM"] * 0.96), "ZYX"      # it spins on its own axis, then lies across
        W = T["wheelAt"]
        tilt = math.radians(W["tiltDeg"])
        ring = [(W["radiusM"] * math.cos(a), W["y"] - W["radiusM"] * math.sin(a) * math.cos(tilt), W["z"] + W["radiusM"] * math.sin(a) * math.sin(tilt))
                for a in (2 * math.pi * i / 40 for i in range(41))]
        self._hang(draw.tube("steering wheel", ring, W["tubeM"], mats["dark"]))
        self._hang(draw.tube("column", [(0.0, W["y"], W["z"]), (0.0, W["y"] + 0.22, W["z"] - 0.30)], W["tubeM"], mats["dark"]))
        self.grips = [(s * W["radiusM"], W["y"] - 0.03, W["z"]) for s in (1, -1)]
        D = T["driver"]
        self.driver = Figure("driver", D["heightM"], D["kit"])
        football.gear.helmet(self.driver, "cap", {**football.GEAR["helmet"], "cut": [(0, 0.035), (60, 0.02), (90, -0.05), (180, -0.06)], "brim": [(0, 0.05), (45, 0.02), (60, 0.0)],
                                                  "pad": (0.012, 0.014, 0.012), "thickM": 0.006}, self.driver.mats["accent"])
        rng, S = random.Random(T["spray"]["seed"]), T["spray"]
        white = _paint("spray", CFG["snow"]["color"], 0.9)
        self.spray = [(draw.sphere(f"spray {i}", rng.uniform(*S["sizeM"]), white, 5, 7), rng.uniform(-half, half), rng.random(),
                       (rng.uniform(-1.4, -0.4), rng.uniform(*S["speedMs"]), rng.uniform(*S["upMs"]))) for i in range(S["count"])]

    def _hang(self, obj):
        obj.parent = self.root
        return obj

    def _wheel(self, i, at, radius, width, mat):
        L = CFG["tractor"]["lug"]
        tyre = mesh.lathe(f"wheel {i}", [(-width / 2, 0.0), (-width / 2, radius * 0.86), (-width * 0.36, radius), (width * 0.36, radius), (width / 2, radius * 0.86), (width / 2, 0.0)], 40, mat)
        for j in range(L["count"]):
            a = 2 * math.pi * j / L["count"]
            lug = mesh.box(f"lug {i} {j}", (0.0, 0.0, 0.0), (L["size"][0], L["size"][1] * 2, width * 0.9), mat)
            lug.location, lug.rotation_euler, lug.parent = (radius * math.cos(a), radius * math.sin(a), 0.0), (0.0, 0.0, a), tyre
        tyre.location, tyre.rotation_mode = (*at, radius), "ZYX"
        return self._hang(tyre), radius

    def at(self, y, t, sweeping):
        T, S = CFG["tractor"], CFG["tractor"]["spray"]
        self.root.location = (self.x, y, 0.0)
        for wheel, radius in self.wheels:
            wheel.rotation_euler = (0.0, math.pi / 2, -y / radius)
        self.brush.rotation_euler = (0.0, math.pi / 2, -T["brush"]["turnRadS"] * t)
        D, f = T["driver"], self.driver
        f.place((self.x + D["at"][0], y + D["at"][1], D["liftM"]), facing_deg(ACROSS))
        f.pose(D["pose"])
        for side, grip in zip(("_r", "_l"), self.grips):
            f.reach(side, (self.x + grip[0], y + grip[1] - 0.06, grip[2] + 0.03), (0.6 if side == "_r" else -0.6, 0.0, -1.0))
        for ball, x, phase, (vx, vy, vz) in self.spray:
            s = (t / S["seconds"] + phase) % 1.0 * S["seconds"]
            z = 0.1 + vz * s - 4.9 * s * s
            ball.location = (self.x + x + vx * s, y + T["brush"]["y"] + 0.25 + vy * s, z) if sweeping and z > 0 else CFG["hide"]

    def brush_y(self):
        return self.root.location.y + CFG["tractor"]["brush"]["y"]

    def targets(self):
        return [(self.root, ("location",)), (self.brush, ("rotation_euler",)), *[(w, ("rotation_euler",)) for w, _ in self.wheels],
                *[(b, ("location",)) for b, *_ in self.spray], *self.driver.targets()]


def _lines(snap_x):
    """The kicking team's line and wings (light) and the men across from them (dark), with their places."""
    L, n = CFG["line"], CFG["line"]["count"]
    ys = [(i - (n - 1) / 2) * L["spacingM"] for i in range(n)]
    edge = (n - 1) / 2 * L["spacingM"] + L["wingOutM"]
    light = [(snap_x + L["backM"], y) for y in ys] + [(snap_x + L["wingBackM"], y) for y in (-edge, edge)]
    dark = [(snap_x + L["backM"] - L["rushGapM"], y + L["spacingM"] / 2) for y in ys]
    men = []
    for name, kit, spots, way in (("blocker", LIGHT, light, KICK_WAY), ("rusher", DARK, dark, RUSH_WAY)):
        for i, xy in enumerate(spots):
            man = football.Player(f"{name} {i}", CFG["menM"], kit)
            man.stand(xy, way, football.POSES["block"])
            men.append((man.fig, man.fig.root.location.copy()))
    return men


def build(timing):
    football.field()
    lighting.overcast()
    end, F, S, K, A, T, half = CFG["end"], CFG["flight"], CFG["slip"], CFG["coach"], CFG["angry"], CFG["trail"], football.DIMENSIONS["ballLengthM"] / 2
    spot = (football.end_line_x(end) - end * CFG["yards"] * football.DIMENSIONS["yardM"], 0.0)
    bar = football.crossbar_top(end)
    snow, fall, tractor = Snowfield(spot[0]), Snowfall(), Tractor(spot[0])
    rest = (*spot, half)
    ball = football.ball()
    holder = football.holder(LIGHT, CFG["menM"], spot, (*spot, 2 * half), KICK_WAY)
    held_at = holder.root.location.copy()
    lines = _lines(spot[0] + end * CFG["snapAheadYards"] * football.DIMENSIONS["yardM"])
    kicker = football.Kicker(LIGHT, spot, 0.0, CFG["kickerM"])
    waiting = []
    for side, kit in (("light", LIGHT), ("dark", DARK)):
        for i, (dx, y) in enumerate(CFG["waiting"][side]):
            man = football.Player(f"waiting {side} {i}", CFG["menM"], kit)
            man.stand((spot[0] + dx, y), (-dx, -y - 6.0), football.POSES["stance"])
            waiting.append((man.fig, man.fig.root.location.copy()))
    coach, angry = (Figure(name, spec["heightM"], spec["kit"]) for name, spec in (("coach", K), ("angry coach", A)))
    flight = Flight(rest, (bar[0], 0.0, bar[2] + F["overBarM"]), (0.0, 0.0, -CFG["gravityMs2"]), F["seconds"])

    def flown(tau):
        s = min(max(tau, 0.0), F["seconds"] + F["beyondS"])
        return [p + v * s + 0.5 * a * s * s for p, v, a in zip(flight.start, flight.v0, flight.accel)]

    seconds = F["seconds"] + F["beyondS"]
    trail = draw.trail("kick", flown, seconds, T["samples"], T["radiusM"], draw.glow("trail", T))
    drive, clock, spans = Track(timing, CFG["drive"]), Track(timing, CFG["clock"]), {sid: timing.scene(sid) for sid in timing.scenes}
    swept = {k["scene"]: k["to"] for k in CFG["swept"]}
    wave, calm, shout_to, slipping = (when(timing, k) for k in (K["from"], K["to"], A["to"], S["at"]))
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "spot": lambda: (*spot, 0.0), "posts": lambda: (bar[0], 0.0, 0.0), "tractor": lambda: tuple(tractor.root.location),
        "bench": lambda: (spot[0], K["at"][1], 0.0)})
    arms = lambda angle, side: {f"shoulder{side}": (angle, (1 if side == "_r" else -1) * 16, 0), f"elbow{side}": (-20, 0, 0)}

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        y = drive.at(t)
        tractor.at(y, t, sweeping=now in ("hook", "plow") and y > CFG["lane"]["fromY"] - 1.0)
        snow.sweep(swept.get(now, -99.0) if now not in ("hook", "plow") else tractor.brush_y())
        fall.update(t, cam.focus.location)
        for fig, place in lines:
            fig.root.location = place if now in CFG["lineScenes"] and not (now == "slip" and t >= slipping) else CFG["away"]
        for fig, place in waiting:
            fig.root.location = place if now in CFG["waiting"]["scenes"] else CFG["away"]
        tau = clock.at(t)
        holder.root.location = held_at if now == "kick" else CFG["away"]
        if now == "kick":
            kicker.update(tau)
        elif now == "slip":                                  # he scrapes at the snow with his foot and finds no grass
            dig = math.sin(2 * math.pi * S["digHz"] * (t - slipping)) if t >= slipping else 0.0
            kicker.man.stand((spot[0] + S["from"][0], S["from"][1]), KICK_WAY, {**football.POSES["stance"], "waist": (20, 0, 0), "neck": (26, 0, 0), "hip_r": (-14 + 20 * dig, 0, 0), "knee_r": (14 + 8 * dig, 0, 0)})
        else:
            kicker.man.stand(CFG["away"][:2], KICK_WAY, football.POSES["stance"])
        football.point_ball(ball, flown(tau) if tau > 0 else rest, (math.sin(F["spinRadS"] * tau), 0.0, math.cos(F["spinRadS"] * tau)) if tau > 0 else (0.0, 0.0, 1.0))
        if now != "kick":
            ball.location = CFG["hide"]
        draw.reveal(trail, T["fromS"] / seconds if tau > T["fromS"] and now == "kick" else 0.0, min(1.0, tau / seconds) if tau > T["fromS"] and now == "kick" else 0.0)
        coach.place((spot[0] + K["at"][0], K["at"][1], 0.0) if now == "plow" else CFG["away"], facing_deg((-0.7, -0.25)))
        k = ease(progress(t, wave, wave + 0.3)) * (1 - ease(progress(t, calm, calm + 0.3)))
        coach.pose(poses.onto(poses.STAND, arms(-130 + 35 * math.sin(2 * math.pi * K["hz"] * t), "_r"), k))
        coach.plant()
        angry.place((spot[0] + A["at"][0], A["at"][1], 0.0) if now == A["scene"] and t < shout_to else CFG["away"], facing_deg(A["facing"]))
        shake = 22 * math.sin(2 * math.pi * A["hz"] * t)
        angry.pose({**poses.STAND, **arms(-125 + shake, "_r"), **arms(-120 - shake, "_l"), "waist": (14 + 0.3 * shake, 0, 0), "neck": (-10, 0, 0)})
        angry.plant()
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (holder.root, ("location",)), *[(f.root, ("location",)) for f, _ in (*lines, *waiting)],
                              *snow.targets(), *fall.targets(), *tractor.targets(), *cam.targets(), *kicker.man.targets(), *coach.targets(), *angry.targets(),
                              *draw.reveal_targets(trail)],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values()), *(k["t"] for k in drive.keys if k.get("cut")), slipping, shout_to])
