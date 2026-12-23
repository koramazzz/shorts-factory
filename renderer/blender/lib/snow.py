"""Snow over a flat ground: a sheet with one lane that can be swept clean, and flakes falling."""
import math
import random

from mathutils import Vector

from . import draw, mesh
from .nodes import material
from .timing import progress

LOOK = {
    "snow": {"deepM": 0.055, "groundM": 250.0, "color": (0.80, 0.84, 0.90), "shade": (0.60, 0.66, 0.76), "patchScale": 0.5, "grainScale": 45.0, "rough": 0.85, "bumpM": 0.03},
    "slabM": 0.35, "bank": {"radiusM": 0.09, "points": 80, "jitterM": (-0.04, 0.05), "seed": 7},
    "flakes": {"count": 5200, "sizeM": (0.008, 0.017), "boxM": (30.0, 30.0, 11.0), "fallMs": 1.5, "driftMs": 0.5, "seed": 12, "color": (0.95, 0.97, 1.0), "glow": 0.5},
}
BURIED = -1.0                          # where a swept slab goes (metres)


def snow():
    S = LOOK["snow"]

    def build(g):
        co = g.coords()
        color = g.mix((g.noise(co, S["patchScale"], 5), "Factor"), (*S["shade"], 1), (*S["color"], 1))
        bump = g.bump((g.noise(co, S["grainScale"], 6, 0.65), "Factor"), 0.8, S["bumpM"])
        return g.principled(Base_Color=color, Roughness=S["rough"], Normal=(bump, "Normal"), Subsurface_Weight=0.15)

    return material("snow", build)


def _prism(name, corners, depth, mat):
    """A slab of snow over four ground corners (x, y), counter-clockwise from above."""
    verts = [(x, y, z) for z in (0.0, depth) for x, y in corners]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), *[(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]]
    return mesh.mesh_object(name, verts, faces, mat, smooth=False)


class Snowfield:
    """Snow over everything but one lane across the field (along Y, its middle at x = centre(y)); the
    lane's own slabs vanish up to where it has been swept, leaving a low bank on each side."""

    def __init__(self, centre, from_y, to_y, width):
        S, B, w = LOOK["snow"], LOOK["bank"], width / 2
        self.from_y, self.to_y = from_y, to_y
        mat, h, g = snow(), S["deepM"], S["groundM"] / 2
        n = round((to_y - from_y) / LOOK["slabM"])
        ys = [from_y + i * (to_y - from_y) / n for i in range(n + 1)]
        edges = [(-g, centre(from_y)), *[(y, centre(y)) for y in ys], (g, centre(to_y))]
        for side in (-1, 1):
            verts = [p for y, x in edges for p in ((side * g, y, h), (x + side * w, y, h), (x + side * w, y, 0.0))]
            strips = [(3 * i + k, 3 * i + k + 1, 3 * i + k + 4, 3 * i + k + 3) for i in range(len(edges) - 1) for k in (0, 1)]
            mesh.mesh_object(f"snow {side}", verts, [f if side < 0 else f[::-1] for f in strips], mat, smooth=False)
        for name, (y0, y1), x in (("before", (-g, from_y), centre(from_y)), ("after", (to_y, g), centre(to_y))):
            _prism(f"snow {name}", [(x - w, y0), (x + w, y0), (x + w, y1), (x - w, y1)], h, mat)
        self.slabs = [((a + b) / 2, _prism(f"slab {i}", [(centre(a) - w, a), (centre(a) + w, a), (centre(b) + w, b), (centre(b) - w, b)], h, mat))
                      for i, (a, b) in enumerate(zip(ys, ys[1:]))]
        rng, m = random.Random(B["seed"]), B["points"]
        along = [from_y + j * (to_y - from_y) / m for j in range(m + 1)]
        self.banks = [draw.tube(f"bank {side}", [(centre(y) + side * (w + 0.02 + rng.uniform(*B["jitterM"])), y, h * 0.7) for y in along],
                                B["radiusM"], mat) for side in (-1, 1)]

    def sweep(self, y):
        """The lane is clean up to y."""
        for at, slab in self.slabs:
            slab.location.z = BURIED if at < y else 0.0
        for bank in self.banks:
            draw.reveal(bank, 0.0, progress(y, self.from_y, self.to_y))

    def targets(self):
        return [*[(s, ("location",)) for _, s in self.slabs], *[x for b in self.banks for x in draw.reveal_targets(b)]]


class Snowfall:
    """Flakes in a box round a point, falling for ever: two copies of one mesh, one above the other."""

    def __init__(self):
        F = LOOK["flakes"]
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
        F = LOOK["flakes"]
        height = F["boxM"][2]
        for i, obj in enumerate(self.copies):
            obj.location = (centre[0] + F["driftMs"] * math.sin(0.7 * t), centre[1], i * height - (F["fallMs"] * t) % height)

    def targets(self):
        return [(o, ("location",)) for o in self.copies]
