"""A regulation baseball: a smooth leather sphere whose mesh knows how far each point is from the
seam (for the groove), plus the red double stitching as thin raised threads along that seam."""
import math

import bmesh
import bpy
import numpy as np

LOOK = {
    "subdiv": 6,             # icosphere detail
    "waist": 0.36,           # b in the seam curve a*cos(u) + b*cos(3u): how pinched the two lobes are
    "seamSamples": 4000,
    "stitches": 108,         # a regulation ball has 108 double stitches
    "stitchHalfWidthM": 0.0034,
    "stitchRunM": 0.0016,    # how far along the seam each stitch slants
    "threadM": 0.00055,      # thread radius
    "liftM": 0.00025,
}


def seam_points(n, waist):
    """Points on the unit sphere along the seam (the classic tennis/baseball curve)."""
    a, b = 1.0 - waist, waist
    u = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c = 2 * math.sqrt(a * b)
    return np.stack([a * np.cos(u) + b * np.cos(3 * u), a * np.sin(u) - b * np.sin(3 * u), c * np.sin(2 * u)], 1)


def _seam_distance(verts, seam, radius):
    """Great-circle distance (m) from each unit vertex to the nearest seam sample."""
    best = np.full(len(verts), -1.0)
    for chunk in np.array_split(seam, 8):
        best = np.maximum(best, (verts @ chunk.T).max(1))
    return np.arccos(np.clip(best, -1, 1)) * radius


def _leather_mesh(radius, mat):
    mesh = bpy.data.meshes.new("ball")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=LOOK["subdiv"], radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    co = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    unit = co.reshape(-1, 3)
    dist = _seam_distance(unit, seam_points(LOOK["seamSamples"], LOOK["waist"]), radius)
    mesh.vertices.foreach_set("co", (unit * radius).ravel())
    attr = mesh.attributes.new("seam", "FLOAT", "POINT")
    attr.data.foreach_set("value", dist.astype(np.float32))
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(mat)
    return mesh


def _stitch_curve(radius, mat):
    """Chevron stitches: each stitch is two short threads from either side of the seam meeting
    on the centre line a little further along it."""
    L = LOOK
    seam = seam_points(L["stitches"] * 2, L["waist"])
    curve = bpy.data.curves.new("stitches", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = L["threadM"]
    curve.bevel_resolution = 2
    r = radius + L["liftM"]
    for i in range(0, len(seam), 2):
        p, nxt = seam[i], seam[(i + 1) % len(seam)]
        tangent = nxt - p
        tangent /= np.linalg.norm(tangent)
        side = np.cross(p, tangent)
        for s in (-1, 1):
            start = p + side * s * L["stitchHalfWidthM"] / radius
            end = p + tangent * L["stitchRunM"] / radius
            mid = (start + end) / 2
            spline = curve.splines.new("POLY")
            spline.points.add(2)
            for k, q in enumerate((start, mid, end)):
                q = q / np.linalg.norm(q) * (r + (L["threadM"] * 0.6 if k == 1 else 0))
                spline.points[k].co = (*q, 1.0)
    curve.materials.append(mat)
    return curve


def build(radius, leather_mat, thread_mat):
    ball = bpy.data.objects.new("ball", _leather_mesh(radius, leather_mat))
    stitches = bpy.data.objects.new("stitches", _stitch_curve(radius, thread_mat))
    stitches.parent = ball
    for o in (ball, stitches):
        bpy.context.scene.collection.objects.link(o)
    return ball
