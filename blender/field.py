"""The ball field at true scale from shot.json's field sizes: grass, the pitcher's mound, the dirt
circle round home plate, the plate, the rubber, chalk lines, and a dark, empty stadium behind the
plate. Shot coordinates (x right, y up, z from the mound toward the plate, plate tip at 0) map to
Blender's (x, -z, y)."""
import math

import bpy
import numpy as np

LOOK = {
    "groundM": 400.0,
    "lift": {"clay": 0.004, "chalk": 0.007, "foul": 0.006},
    "moundRings": 60, "moundSegments": 160, "moundBumpM": 0.012,
    "homeSegments": 160,
    "foulLineM": 120.0, "foulStartM": 1.65,
    "plateThickM": 0.02, "rubberThickM": 0.03,
    "stadium": {"wallM": 2.6, "gapM": 3.0, "arcDeg": 160, "segments": 120,
                "decks": [{"rows": 10, "depthM": 0.85, "riseM": 0.40}, {"rows": 8, "depthM": 0.85, "riseM": 0.55}],
                "suiteM": 3.2, "suiteDepthM": 4.0,
                "roofSetbackM": 2.0, "roofClearM": 3.5, "roofM": 1.4, "roofDepthM": 14.0},
}


def B(x, y, z):
    return (x, -z, y)


def mesh_object(name, verts, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def disc(name, center, radius, height_at, segments, rings, mat):
    """A round patch of ground whose height comes from height_at(r) (metres from its centre)."""
    verts = [B(center[0], height_at(0.0), center[1])]
    for i in range(1, rings + 1):
        r = radius * i / rings
        for j in range(segments):
            a = 2 * math.pi * j / segments
            verts.append(B(center[0] + r * math.cos(a), height_at(r), center[1] + r * math.sin(a)))
    faces = [(0, 1 + j, 1 + (j + 1) % segments) for j in range(segments)]
    for i in range(rings - 1):
        o, n = 1 + i * segments, 1 + (i + 1) * segments
        faces += [(o + j, n + j, n + (j + 1) % segments, o + (j + 1) % segments) for j in range(segments)]
    return mesh_object(name, verts, faces, mat)


def box(name, center, size, mat):
    """An axis-aligned box in shot coordinates."""
    (cx, cy, cz), (sx, sy, sz) = center, size
    vs = [B(cx + dx * sx / 2, cy + dy * sy / 2, cz + dz * sz / 2) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_object(name, vs, faces, mat)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def strip(name, a, b, width, y, mat):
    """A flat chalk strip on the ground from (x, z) point a to b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * width / 2
    pts = [a + n, b + n, b - n, a - n]
    return mesh_object(name, [B(p[0], y, p[1]) for p in pts], [(0, 1, 2, 3)], mat)


def _smooth(e0, e1, x):
    k = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return k * k * (3 - 2 * k)


def build(F, mats):
    L = LOOK
    g = L["groundM"] / 2
    mesh_object("grass", [B(-g, 0, -g), B(g, 0, -g), B(g, 0, g), B(-g, 0, g)], [(0, 1, 2, 3)], mats["grass"])

    mound_center = (0.0, -F["rubberToPlateM"] + F["rubberBehindMoundCenterM"])
    R, H, plateau = F["moundDiameterM"] / 2, F["moundHeightM"], F["moundPlateauM"] / 2
    disc("mound", mound_center, R, lambda r: L["lift"]["clay"] + H * (1 - _smooth(plateau, R, r)),
         L["moundSegments"], L["moundRings"], mats["clay"])
    w = F["plateWidthM"]
    disc("home circle", (0.0, -w / 2), F["homeCircleRadiusM"], lambda r: L["lift"]["clay"],
         L["homeSegments"], 2, mats["clay"])

    rw, rd = F["rubberM"]
    box("rubber", (0, H + L["rubberThickM"] / 2, -F["rubberToPlateM"] - rd / 2), (rw, L["rubberThickM"], rd), mats["rubber"])
    _plate(w, mats["rubber"])
    _chalk(F, mats["chalk"])
    _stadium(F, mats)


def _plate(w, mat):
    t = LOOK["plateThickM"]
    outline = [(0, 0), (w / 2, -w / 2), (w / 2, -w), (-w / 2, -w), (-w / 2, -w / 2)]
    verts = [B(x, y, z) for y in (0, t) for x, z in outline]
    n = len(outline)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_object("plate", verts, faces, mat)
    for p in o.data.polygons:
        p.use_smooth = False


def _chalk(F, mat):
    y, cw, w = LOOK["lift"]["chalk"], F["chalkM"], F["plateWidthM"]
    bw, bd = F["boxM"]
    for side in (-1, 1):
        cx, cz = side * (w / 2 + F["boxGapM"] + bw / 2), -w / 2
        x0, x1, z0, z1 = cx - bw / 2, cx + bw / 2, cz - bd / 2, cz + bd / 2
        for i, (a, b) in enumerate([((x0, z0), (x1, z0)), ((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1))]):
            strip(f"box {side} {i}", a, b, cw, y, mat)
        # foul lines run from the plate's back corner toward first and third base, past them
        # (not drawn inside the batter's box)
        near, far = LOOK["foulStartM"] / math.sqrt(2), LOOK["foulLineM"] / math.sqrt(2)
        strip(f"foul {side}", (side * near, -near), (side * far, -far), cw, LOOK["lift"]["foul"], mat)


def _stadium_profile(r0):
    """(distance from the plate, height, material of the face that ends here) up through the
    backstop wall, two decks of seat rows with a band of suites between, and the roof's edge."""
    S = LOOK["stadium"]
    prof = [(r0, 0.0, None), (r0, S["wallM"], "padding"), (r0 + S["gapM"], S["wallM"], "stands")]
    for i, deck in enumerate(S["decks"]):
        if i:
            d, h, _ = prof[-1]
            prof += [(d, h + S["suiteM"], "suites"), (d + S["suiteDepthM"], h + S["suiteM"], "stands")]
        for _ in range(deck["rows"]):
            d, h, _ = prof[-1]
            prof += [(d, h + deck["riseM"], "stands"), (d + deck["depthM"], h + deck["riseM"], "stands")]
    d, h, _ = prof[-1]
    return prof + [(d + S["roofSetbackM"], h + S["roofClearM"], "stands"),
                   (d + S["roofSetbackM"], h + S["roofClearM"] + S["roofM"], "lamps"),
                   (d + S["roofSetbackM"] + S["roofDepthM"], h + S["roofClearM"] + S["roofM"], "stands")]


def _stadium(F, mats):
    """An empty stadium on an arc behind the plate: padded backstop wall, seat decks, lit suites
    and a roof edge lined with floodlights."""
    S = LOOK["stadium"]
    prof = _stadium_profile(F["backstopBehindPlateM"])
    keys = sorted({k for _, _, k in prof[1:]})
    half = math.radians(S["arcDeg"]) / 2
    angles = [-half + 2 * half * j / S["segments"] for j in range(S["segments"] + 1)]
    verts = [B(r * math.sin(a), y, r * math.cos(a)) for a in angles for r, y, _ in prof]
    n = len(prof)
    faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1)
             for j in range(len(angles) - 1) for i in range(n - 1)]
    o = mesh_object("stadium", verts, faces, mats[keys[0]])
    for k in keys[1:]:
        o.data.materials.append(mats[k])
    seg_mat = [keys.index(prof[i + 1][2]) for i in range(n - 1)]
    for f, p in enumerate(o.data.polygons):
        p.use_smooth = False
        p.material_index = seg_mat[f % (n - 1)]
