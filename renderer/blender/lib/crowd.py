"""A full house: a simple seated figure on nearly every seat of a kit's stands, all in one static
mesh (it is built once, and nothing about it moves), in ordinary mixed clothes.

A kit names its seat rows by where they run: treads() finds the steps people sit on in its stands'
profile, and fill() seats them along each row's line."""
import bmesh
import bpy
import numpy as np

from . import mesh
from .nodes import material

LOOK = {
    "seatM": 0.56, "filled": 0.93, "standing": 0.07, "standM": 0.42, "seed": 11,
    "jitterM": (0.07, 0.10, 0.06),                       # along the row, across it, up
    # the body, a six-sided trunk from the lap to the shoulders: heights, half width along the row
    # and half depth across it at each; the head on top
    "trunk": [(0.42, 0.21, 0.17), (0.78, 0.23, 0.14), (0.98, 0.19, 0.10), (1.03, 0.07, 0.06)],
    "headM": (0.105, 1.17), "headDetail": 2, "rough": 0.85,
    "clothes": [(0.52, 0.51, 0.48), (0.06, 0.07, 0.10), (0.26, 0.23, 0.18), (0.10, 0.17, 0.28), (0.38, 0.10, 0.07),
                (0.025, 0.027, 0.033), (0.64, 0.62, 0.58), (0.17, 0.17, 0.18), (0.10, 0.20, 0.13), (0.48, 0.34, 0.12)],
    "heads": [(0.46, 0.33, 0.25), (0.30, 0.19, 0.13), (0.16, 0.10, 0.07), (0.05, 0.045, 0.04), (0.40, 0.37, 0.33)],
}


def treads(profile, key):
    """(distance, height) of the middle of every level step with this material in a stands profile
    [(distance, height, material of the face that ends here)]."""
    return [((a[0] + b[0]) / 2, b[1]) for a, b in zip(profile, profile[1:]) if b[2] == key and a[1] == b[1]]


def _person():
    """One figure sitting at the origin, facing across the row (+Y), the row along X: vertices,
    faces, and which vertices are the head."""
    L = LOOK
    angles = np.radians([0, 60, 120, 180, 240, 300])
    verts = [(w * np.cos(a), d * np.sin(a), z) for z, w, d in L["trunk"] for a in angles]
    faces = [(6 * k + i, 6 * k + (i + 1) % 6, 6 * k + 6 + (i + 1) % 6, 6 * k + 6 + i)
             for k in range(len(L["trunk"]) - 1) for i in range(6)]
    ball = bmesh.new()
    bmesh.ops.create_icosphere(ball, subdivisions=L["headDetail"], radius=L["headM"][0])
    n = len(verts)
    verts += [(v.co.x, v.co.y, v.co.z * 1.2 + L["headM"][1]) for v in ball.verts]
    faces += [tuple(n + v.index for v in f.verts) for f in ball.faces]
    ball.free()
    return np.array(verts), faces, np.arange(len(verts)) >= n


def _seats(line, closed):
    """Even places along a row's line [(x, y)]: (points, unit directions along the row)."""
    p = np.array(line + line[:1] if closed else line, dtype=float)
    step = np.diff(p, axis=0)
    length = np.hypot(*step.T)
    along = np.concatenate([[0.0], np.cumsum(length)])
    at = np.arange(LOOK["seatM"] / 2, along[-1], LOOK["seatM"])
    i = np.clip(np.searchsorted(along, at, side="right") - 1, 0, len(step) - 1)
    way = step[i] / length[i, None]
    return p[i] + way * (at - along[i])[:, None], way


def _cloth():
    def build(g):
        return g.principled(Base_Color=(g.node("ShaderNodeAttribute", attribute_name="tint"), "Color"), Roughness=LOOK["rough"])

    return material("crowd", build)


def fill(rows, closed=False):
    """Seat people along rows: [(line, height)], the line [(x, y)] a row runs along at that height."""
    L, rand = LOOK, np.random.default_rng(LOOK["seed"])
    body, faces, is_head = _person()
    places, ways, heights = [], [], []
    for line, z in rows:
        at, way = _seats(line, closed)
        taken = rand.random(len(at)) < L["filled"]
        places.append(at[taken])
        ways.append(way[taken])
        heights.append(np.full(taken.sum(), z))
    at, way, z = np.concatenate(places), np.concatenate(ways), np.concatenate(heights)
    n, across = len(at), np.stack([-way[:, 1], way[:, 0]], axis=1)
    jitter = (rand.random((n, 3)) - 0.5) * 2 * np.array(L["jitterM"])
    lift = jitter[:, 2] + L["standM"] * (rand.random(n) < L["standing"])
    centre = at + way * jitter[:, :1] + across * jitter[:, 1:2]
    xy = centre[:, None] + way[:, None] * body[None, :, :1] + across[:, None] * body[None, :, 1:2]
    up = z[:, None] + body[None, :, 2] + lift[:, None]
    verts = np.concatenate([xy, up[..., None]], axis=2).reshape(-1, 3)
    k = len(body)
    corners = np.concatenate([np.array(f) for f in faces])
    sizes = np.array([len(f) for f in faces])

    data = bpy.data.meshes.new("crowd")
    data.vertices.add(n * k)
    data.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    data.loops.add(n * len(corners))
    data.loops.foreach_set("vertex_index", (corners[None] + k * np.arange(n)[:, None]).astype(np.int32).ravel())
    data.polygons.add(n * len(faces))
    data.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(np.tile(sizes, n))[:-1]]).astype(np.int32))
    data.update(calc_edges=True)
    data.shade_smooth()
    clothes, heads = (np.array(L[c])[rand.integers(len(L[c]), size=n)] for c in ("clothes", "heads"))
    tint = np.where(is_head[None, :, None], heads[:, None], clothes[:, None]).reshape(-1, 3)
    colour = data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    colour.data.foreach_set("color", np.concatenate([tint, np.ones((n * k, 1))], axis=1).astype(np.float32).ravel())
    data.materials.append(_cloth())
    return mesh.link(bpy.data.objects.new("crowd", data))
