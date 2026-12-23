"""A small tractor with a turning brush in front and its driver, made of plain shapes (metres; built
driving along +Y, x across, y from its rear axle)."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from . import draw, gear, mesh
from .figure import Figure
from .motion import facing_deg
from .nodes import material
from .snow import LOOK as SNOW

LOOK = {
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
    "cap": {"cut": [(0, 0.035), (60, 0.02), (90, -0.05), (180, -0.06)], "brim": [(0, 0.05), (45, 0.02), (60, 0.0)],
            "pad": (0.012, 0.014, 0.012), "thickM": 0.006, "rows": 24, "segments": 64},
}
HIDE = (0.0, 0.0, -50.0)


def _paint(name, color, rough):
    return material(name, lambda g: g.principled(Base_Color=(*color, 1), Roughness=rough))


class Tractor:
    """A small tractor with a turning brush in front and its driver, hung from one empty at the
    middle of its rear axle on the ground; at(y) drives it along the lane whose middle is at
    x = centre(y), its brush always on the lane."""

    def __init__(self, centre):
        T = LOOK
        self.centre, self.root = centre, mesh.link(bpy.data.objects.new("tractor", None))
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
        gear.helmet(self.driver, "cap", T["cap"], self.driver.mats["accent"])
        rng, S = random.Random(T["spray"]["seed"]), T["spray"]
        white = _paint("spray", SNOW["snow"]["color"], 0.9)
        self.spray = [(draw.sphere(f"spray {i}", rng.uniform(*S["sizeM"]), white, 5, 7), rng.uniform(-half, half), rng.random(),
                       (rng.uniform(-1.4, -0.4), rng.uniform(*S["speedMs"]), rng.uniform(*S["upMs"]))) for i in range(S["count"])]

    def _hang(self, obj):
        obj.parent = self.root
        return obj

    def _wheel(self, i, at, radius, width, mat):
        L = LOOK["lug"]
        tyre = mesh.lathe(f"wheel {i}", [(-width / 2, 0.0), (-width / 2, radius * 0.86), (-width * 0.36, radius), (width * 0.36, radius), (width / 2, radius * 0.86), (width / 2, 0.0)], 40, mat)
        for j in range(L["count"]):
            a = 2 * math.pi * j / L["count"]
            lug = mesh.box(f"lug {i} {j}", (0.0, 0.0, 0.0), (L["size"][0], L["size"][1] * 2, width * 0.9), mat)
            lug.location, lug.rotation_euler, lug.parent = (radius * math.cos(a), radius * math.sin(a), 0.0), (0.0, 0.0, a), tyre
        tyre.location, tyre.rotation_mode = (*at, radius), "ZYX"
        return self._hang(tyre), radius

    def at(self, y, t, sweeping):
        T, S = LOOK, LOOK["spray"]
        x, ahead = self.centre(y), T["brush"]["y"]
        yaw = math.atan2(x - self.centre(y + ahead), ahead)
        turn = Matrix.Rotation(yaw, 4, "Z")
        place = Matrix.Translation((x, y, 0.0)) @ turn
        self.root.location, self.root.rotation_euler = (x, y, 0.0), (0.0, 0.0, yaw)
        for wheel, radius in self.wheels:
            wheel.rotation_euler = (0.0, math.pi / 2, -y / radius)
        self.brush.rotation_euler = (0.0, math.pi / 2, -T["brush"]["turnRadS"] * t)
        D, f = T["driver"], self.driver
        f.place(place @ Vector((*D["at"], D["liftM"])), facing_deg((0.0, 1.0)) + math.degrees(yaw))
        f.pose(D["pose"])
        self.hold_wheel()
        for ball, across, phase, (vx, vy, vz) in self.spray:
            s = (t / S["seconds"] + phase) % 1.0 * S["seconds"]
            z = 0.1 + vz * s - 4.9 * s * s
            ball.location = place @ Vector((across + vx * s, ahead + 0.25 + vy * s, z)) if sweeping and z > 0 else HIDE

    def hold_wheel(self):
        """Put the driver's hands on the wheel, however he is posed."""
        place = Matrix.Translation(self.root.location) @ Matrix.Rotation(self.root.rotation_euler.z, 4, "Z")
        for side, (gx, gy, gz) in zip(("_r", "_l"), self.grips):
            self.driver.reach(side, place @ Vector((gx, gy - 0.06, gz + 0.03)), place.to_3x3() @ Vector((0.6 if side == "_r" else -0.6, 0.0, -1.0)))

    def brush_y(self):
        """How far along the field the brush is."""
        return self.root.location.y + LOOK["brush"]["y"] * math.cos(self.root.rotation_euler.z)

    def targets(self):
        return [(self.root, ("location", "rotation_euler")), (self.brush, ("rotation_euler",)), *[(w, ("rotation_euler",)) for w, _ in self.wheels],
                *[(b, ("location",)) for b, *_ in self.spray], *self.driver.targets()]
