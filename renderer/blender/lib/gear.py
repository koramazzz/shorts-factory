"""Gear for the figure, built round its rest pose and carried by its bones so it follows every pose:
helmet shells (with a brim, ear flaps or a cut-away face), face cages and masks, a padded mitt or
glove, and capsules (gloves, pads) along a hand. Shapes are plain: no logo, number or team colour.
Kits give the sizes (metres round the figure's skull or hand) and the accent material."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import mesh
from .figure import LOOK
from .skeleton import RIG


def _interp(table, deg):
    """Piecewise-linear lookup in [(angle, value)], symmetric about 0 degrees (the face)."""
    a = abs(math.remainder(deg, 360.0))
    xs, ys = zip(*table)
    return float(np.interp(a, xs, ys))


def helmet(fig, name, spec, mat):
    """A helmet shell over the figure's skull: an ellipsoid dome (the skull's size plus spec pad)
    down to its equator, then walls down to spec cut (z below the eyes at each angle round the
    head, 0 = the face), with a brim (spec brim: how far a peak sticks out there). Returns
    (object, centre, radii) for a cage or mask in front of it."""
    centre, half = fig.skull()
    radii = half + np.array(spec["pad"])
    cut = [(a, centre[2] + dz) for a, dz in spec["cut"]]
    obj = _shell(f"{fig.name} {name}", centre, radii, lambda d: _interp(cut, d), lambda d: _interp(spec["brim"], d),
                 spec["rows"], spec["segments"], spec["thickM"], mat, spec.get("full", 1.0))
    fig.hang(obj, "head")
    return obj, centre, radii


def _shell(name, centre, radii, cut, brim, rows, segments, thick, mat, full=1.0):
    """full: below 1 the dome is boxier than an ellipsoid, as a real head is."""
    cx, cy, cz = centre
    rx, ry, rz = radii
    verts, faces = [], []
    for j in range(segments):
        deg = 360.0 * j / segments
        a = math.radians(deg)
        dx, dy = math.sin(a), -math.cos(a)
        low = cut(deg)
        out = max(brim(deg), 0.006)                     # at least a small rolled lip
        # the dome comes down to its equator, or stops where it is cut above it; walls go on from there
        end = math.asin(min(1.0, max(0.0, low - cz) / rz) ** (1 / full))
        dome = [(max(math.cos(e), 0.0) ** full, cz + rz * math.sin(e) ** full) for e in np.linspace(math.pi / 2, end, rows // 2 + 1)]
        foot_r, foot_z = dome[-1]
        wall = [(foot_r - 0.06 * k ** 2, foot_z + (min(low, foot_z - 0.002) - foot_z) * k) for k in np.linspace(0.0, 1.0, rows - rows // 2 + 1)[1:]]
        prof = dome + wall
        for r, z in prof:
            verts.append((cx + dx * rx * r, cy + dy * ry * r, z))
        r_end, z_end = prof[-1]
        verts.append((cx + dx * (rx * r_end + out * 0.55), cy + dy * (ry * r_end + out * 0.55), z_end - out * 0.10))
        verts.append((cx + dx * (rx * r_end + out), cy + dy * (ry * r_end + out), z_end - out * 0.22))
    n = len(prof) + 2
    for j in range(segments):
        k = (j + 1) % segments
        faces += [(j * n + i, k * n + i, k * n + i + 1, j * n + i + 1) for i in range(n - 1)]
    obj = mesh.mesh_object(name, verts, faces, mat)
    solid = obj.modifiers.new("thickness", "SOLIDIFY")
    solid.thickness, solid.offset = thick, 1.0
    sub = obj.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 2
    return obj


def cage(fig, name, centre, radii, spec, mat):
    """A face cage in front of a helmet (centre, radii from helmet()): horizontal bars at spec
    barsZ (below the eyes) round the front of the head, spanDeg either side, and vertical bars at
    barsDeg, spec gap in front of the face."""
    cx, cy, cz = centre
    rx, ry = radii[0] + spec["side"], radii[1] + spec["gap"]

    def at(deg, z):
        a = math.radians(deg)
        return (cx + math.sin(a) * rx, cy - math.cos(a) * ry, cz + z)

    curves = [[at(d, z) for d in np.linspace(-spec["spanDeg"], spec["spanDeg"], 24)] for z in spec["barsZ"]]
    curves += [[at(d, z) for z in np.linspace(*spec["spanZ"], 12)] for d in spec["barsDeg"]]
    data = bpy.data.curves.new(f"{fig.name} {name}", "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", spec["wire"], 3
    for pts in curves:
        sp = data.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (*q, 1.0)
    data.materials.append(mat)
    obj = mesh.link(bpy.data.objects.new(data.name, data))
    fig.hang(obj, "head")
    return obj


def face_mask(fig, name, spec, mat):
    """A plain moulded mask over the front of the head, spec gap off the face: from spec spanZ (below
    and above the eyes) and spanDeg either side, with an opening (an ellipse: angle, height, half
    width in degrees, half height) for each of spec holes."""
    centre, (rx, ry, rz) = Vector(fig.head.location), (r + spec["gap"] for r in fig.head.scale)
    low, high = spec["spanZ"]
    across, up = spec["grid"]
    verts, faces, at = [], [], []
    for i in range(up + 1):
        z = low + (high - low) * i / up
        deep = rz * (LOOK["egg"]["chin"] if z < 0 else 1.0)
        round_ = math.sqrt(max(0.0, 1.0 - (z / deep) ** 2))
        narrow = 1.0 - spec["taper"] * (2 * i / up - 1) ** 2               # its outline rounds off at brow and chin
        for j in range(across + 1):
            deg = (2 * j / across - 1) * spec["spanDeg"] * narrow
            a = math.radians(deg)
            verts.append(centre + Vector((math.sin(a) * rx * round_, -math.cos(a) * ry * round_, z)))
            at.append((deg, z))
    n = across + 1
    for i in range(up):
        for j in range(across):
            corners = (i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
            deg, z = (sum(at[c][k] for c in corners) / 4 for k in (0, 1))
            if all(((deg - d) / w) ** 2 + ((z - h) / t) ** 2 > 1 for d, h, w, t in spec["holes"]):
                faces.append(corners)
    obj = mesh.mesh_object(f"{fig.name} {name}", verts, faces, mat)
    solid = obj.modifiers.new("thickness", "SOLIDIFY")
    solid.thickness, solid.offset = spec["thickM"], 1.0
    sub = obj.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    fig.hang(obj, "head")
    return obj


def mitt(fig, side, spec, mat):
    """A padded mitt or glove on a hand (side "_l" / "_r"): a thick round pad with a hollow pocket
    facing the palm and a rolled rim, spec size (width, height, thickness), its centre spec along
    the hand from the wrist and spec out off the palm."""
    wrist, along, palm = fig.hand(side)
    w, h, t = spec["size"]
    verts, faces = [], []
    rings, segs = 16, 32
    for i in range(rings + 1):
        th = math.pi * i / rings
        for j in range(segs):
            ph = 2 * math.pi * j / segs
            x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
            dent = 0.75 * math.exp(-((x * x + y * y) / 0.3)) if z > 0 else 0.0     # the pocket
            verts.append((x * w / 2, y * h / 2 * (1 + 0.08 * y), (z - dent * z) * t / 2))
    for i in range(rings):
        for j in range(segs):
            k = (j + 1) % segs
            faces.append((i * segs + j, i * segs + k, (i + 1) * segs + k, (i + 1) * segs + j))
    obj = mesh.mesh_object(f"{fig.name} mitt{side}", verts, faces, mat)
    mesh.weld(obj)
    data = bpy.data.curves.new(f"{fig.name} mitt rim{side}", "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", spec["rim"], 4
    sp = data.splines.new("POLY")
    ring = [(math.cos(a) * w / 2 * 0.86, math.sin(a) * h / 2 * 0.86 * (1 + 0.08 * math.sin(a)), t * 0.22)
            for a in np.linspace(0, 2 * math.pi, 65)[:-1]]
    sp.points.add(len(ring) - 1)
    for p, q in zip(sp.points, ring):
        p.co = (*q, 1.0)
    sp.use_cyclic_u = True
    data.materials.append(mat)
    rim = mesh.link(bpy.data.objects.new(data.name, data))
    rim.parent = obj
    up, pocket = Vector(along), Vector(palm)
    centre = Vector(wrist) + up * spec["along"] + pocket * spec["out"]
    obj.matrix_basis = Matrix.Translation(centre) @ Matrix((up.cross(pocket), up, pocket)).transposed().to_4x4()
    sub = obj.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    fig.hang(obj, f"wrist{RIG["sides"][side]}")
    return obj


def hand_pad(fig, side, name, spec, mat):
    """A padded capsule along a hand from its wrist (a hockey glove's gauntlet and fist): spec
    lengthM, radii (at the wrist, at the knuckles), backM: how far it starts behind the wrist."""
    wrist, along, _ = fig.hand(side)
    r0, r1 = spec["radii"]
    obj = mesh.capsule(f"{fig.name} {name}{side}", spec["lengthM"], r0, r1, mat)
    obj.location = Vector(wrist) - Vector(along) * spec["backM"]
    obj.rotation_euler = Vector((0.0, 0.0, -1.0)).rotation_difference(Vector(along)).to_euler()
    fig.hang(obj, f"wrist{RIG["sides"][side]}")
    return obj

