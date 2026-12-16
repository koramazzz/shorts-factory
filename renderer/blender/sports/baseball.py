"""Baseball kit: the infield round home plate and the mound at true scale, an empty stadium behind
the plate, and a regulation ball with its seam groove and red double stitching.

Coordinates: metres, Z up, the tip of home plate at the origin, the pitcher's mound toward +Y
(fair territory is +Y, the backstop is -Y). Sizes are MLB's Official Baseball Rules (rule 2.01 and
appendix 2.01: 60 ft 6 in rubber to plate, 18 ft mound circle 10 in high, 13 ft home circle, 17 in
plate, 4 x 6 ft batter's boxes 6 in from the plate, 3 in chalk lines, 60 ft backstop; rule 3.01:
the ball's 9 to 9 1/4 in circumference, 108 double stitches; rule 3.02: a round wooden bat at most
2.61 in thick and 42 in long, made as a common 34 in, 2.5 in barrel, about 15/16 in handle)."""
import math

import bmesh
import bpy
import numpy as np

from lib import materials, mesh
from lib.nodes import material

DIMENSIONS = {
    "rubberToPlateM": 18.44, "moundDiameterM": 5.49, "moundHeightM": 0.254, "rubberBehindMoundCenterM": 0.457,
    "moundPlateauM": 1.52, "rubberM": (0.61, 0.15), "plateWidthM": 0.432, "homeCircleRadiusM": 3.96,
    "boxM": (1.22, 1.83), "boxGapM": 0.152, "chalkM": 0.076, "backstopBehindPlateM": 18.3, "ballDiameterM": 0.074,
    "batLengthM": 0.864, "batBarrelM": 0.0635,
}

LOOK = {
    "groundM": 400.0,
    "lift": {"clay": 0.004, "chalk": 0.007, "foul": 0.006},
    "moundRings": 60, "moundSegments": 160, "homeSegments": 160,
    "foulLineM": 120.0, "foulStartM": 1.65,
    "plateThickM": 0.02, "rubberThickM": 0.03,
    "stadium": {"wallM": 2.6, "gapM": 3.0, "arcDeg": 160, "segments": 120,
                "decks": [{"rows": 10, "depthM": 0.85, "riseM": 0.40}, {"rows": 8, "depthM": 0.85, "riseM": 0.55}],
                "suiteM": 3.2, "suiteDepthM": 4.0,
                "roofSetbackM": 2.0, "roofClearM": 3.5, "roofM": 1.4, "roofDepthM": 14.0},
    "ball": {"subdiv": 6, "waist": 0.36, "seamSamples": 4000, "stitches": 108, "stitchHalfWidthM": 0.0034,
             "stitchRunM": 0.0016, "threadM": 0.00055, "liftM": 0.00025},
    # the bat's turned profile: (fraction of its length from the knob, fraction of the barrel's
    # diameter: handle 0.38, knob 0.57); its wood: pale ash with darker grain lines along the bat, under clear lacquer
    "bat": {"profile": [(0.0, 0.0), (0.0, 0.50), (0.015, 0.57), (0.03, 0.44), (0.05, 0.38), (0.30, 0.39),
                        (0.45, 0.50), (0.60, 0.80), (0.70, 0.97), (0.95, 1.0), (0.985, 0.92), (1.0, 0.0)],
            "segments": 48, "wood": (0.55, 0.38, 0.20), "grain": (0.33, 0.20, 0.09), "grainScale": 90.0,
            "grainWarp": 4.0, "rough": 0.28},
}


# ---- field ----

def rubber_front():
    """Centre of the pitcher's rubber's front edge, on top of the mound: where a pitch starts from."""
    D = DIMENSIONS
    return (0.0, D["rubberToPlateM"], D["moundHeightM"] + LOOK["rubberThickM"])


def field():
    """The ground, mound, home circle, plate, rubber, chalk and the stadium behind the plate."""
    D, L = DIMENSIONS, LOOK
    mats = {"grass": materials.grass(), "clay": materials.clay(), "chalk": materials.chalk(),
            "rubber": materials.plain("rubber", "rubber"), "padding": materials.plain("padding", "padding"),
            "stands": materials.stands(), "suites": materials.plain("glass", "glass"), "lamps": materials.lamps()}
    g = L["groundM"] / 2
    mesh.mesh_object("grass", [(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [(0, 1, 2, 3)], mats["grass"])

    R, H, plateau = D["moundDiameterM"] / 2, D["moundHeightM"], D["moundPlateauM"] / 2
    mound_center = (0.0, D["rubberToPlateM"] - D["rubberBehindMoundCenterM"])
    mesh.disc("mound", mound_center, R, lambda r: L["lift"]["clay"] + H * (1 - _smoothstep(plateau, R, r)),
              L["moundSegments"], L["moundRings"], mats["clay"])
    w = D["plateWidthM"]
    mesh.disc("home circle", (0.0, w / 2), D["homeCircleRadiusM"], lambda r: L["lift"]["clay"],
              L["homeSegments"], 2, mats["clay"])

    rw, rd = D["rubberM"]
    mesh.box("rubber", (0, D["rubberToPlateM"] + rd / 2, H + L["rubberThickM"] / 2), (rw, rd, L["rubberThickM"]),
             mats["rubber"])
    mesh.prism("plate", [(0, 0), (w / 2, w / 2), (w / 2, w), (-w / 2, w), (-w / 2, w / 2)], L["plateThickM"],
               mats["rubber"])
    _chalk(mats["chalk"])
    _stadium(mats)


def _smoothstep(e0, e1, x):
    k = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return k * k * (3 - 2 * k)


def _chalk(mat):
    D, L = DIMENSIONS, LOOK
    z, cw, w = L["lift"]["chalk"], D["chalkM"], D["plateWidthM"]
    bw, bd = D["boxM"]
    for side in (-1, 1):
        cx, cy = side * (w / 2 + D["boxGapM"] + bw / 2), w / 2
        x0, x1, y0, y1 = cx - bw / 2, cx + bw / 2, cy - bd / 2, cy + bd / 2
        for i, (a, b) in enumerate([((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))]):
            mesh.strip(f"box {side} {i}", a, b, cw, z, mat)
        # foul lines run from the plate's back corner toward first and third base and on past them
        near, far = L["foulStartM"] / math.sqrt(2), L["foulLineM"] / math.sqrt(2)
        mesh.strip(f"foul {side}", (side * near, near), (side * far, far), cw, L["lift"]["foul"], mat)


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


def _stadium(mats):
    """An empty stadium on an arc behind the plate: padded backstop wall, seat decks, lit suites
    and a roof edge lined with floodlights."""
    S = LOOK["stadium"]
    prof = _stadium_profile(DIMENSIONS["backstopBehindPlateM"])
    keys = sorted({k for _, _, k in prof[1:]})
    half = math.radians(S["arcDeg"]) / 2
    angles = [-half + 2 * half * j / S["segments"] for j in range(S["segments"] + 1)]
    verts = [(r * math.sin(a), -r * math.cos(a), y) for a in angles for r, y, _ in prof]
    n = len(prof)
    faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1)
             for j in range(len(angles) - 1) for i in range(n - 1)]
    o = mesh.mesh_object("stadium", verts, faces, mats[keys[0]], smooth=False)
    for k in keys[1:]:
        o.data.materials.append(mats[k])
    seg_mat = [keys.index(prof[i + 1][2]) for i in range(n - 1)]
    for f, p in enumerate(o.data.polygons):
        p.material_index = seg_mat[f % (n - 1)]


# ---- bat ----

def _wood():
    B = LOOK["bat"]

    def build(g):
        co = g.coords()
        warp = g.noise(co, B["grainWarp"], 3)
        rings = g.node("ShaderNodeTexWave", {"Vector": co, "Scale": B["grainScale"], "Distortion": 6.0,
                                             "Detail": 2.0}, wave_type="RINGS", rings_direction="Z")
        g.set(rings, "Phase Offset", (warp, "Factor"))
        col = g.mix((g.ramp((rings, "Factor"), [(0.6, (0, 0, 0)), (0.95, (1, 1, 1))]), 0), B["wood"] + (1,), B["grain"] + (1,))
        return g.principled(Base_Color=col, Roughness=B["rough"], Coat_Weight=0.6)

    return material("bat wood", build)


def bat():
    """A wooden bat lying along +Z from its knob end, the origin (held at its handle)."""
    D, B = DIMENSIONS, LOOK["bat"]
    profile = [(f * D["batLengthM"], k * D["batBarrelM"] / 2) for f, k in B["profile"]]
    return mesh.lathe("bat", profile, B["segments"], _wood())


# ---- ball ----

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
    L = LOOK["ball"]
    m = bpy.data.meshes.new("ball")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=L["subdiv"], radius=1.0)
    bm.to_mesh(m)
    bm.free()
    co = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get("co", co)
    unit = co.reshape(-1, 3)
    dist = _seam_distance(unit, seam_points(L["seamSamples"], L["waist"]), radius)
    m.vertices.foreach_set("co", (unit * radius).ravel())
    m.attributes.new("seam", "FLOAT", "POINT").data.foreach_set("value", dist.astype(np.float32))
    for p in m.polygons:
        p.use_smooth = True
    m.materials.append(mat)
    return m


def _stitch_curve(radius, mat):
    """Chevron stitches: each stitch is two short threads from either side of the seam meeting
    on the centre line a little further along it."""
    L = LOOK["ball"]
    seam = seam_points(L["stitches"] * 2, L["waist"])
    curve = bpy.data.curves.new("stitches", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = L["threadM"]
    curve.bevel_resolution = 2
    r = radius + L["liftM"]
    for i in range(0, len(seam), 2):
        p, nxt = seam[i], seam[(i + 1) % len(seam)]
        tangent = (nxt - p) / np.linalg.norm(nxt - p)
        side = np.cross(p, tangent)
        for s in (-1, 1):
            start = p + side * s * L["stitchHalfWidthM"] / radius
            end = p + tangent * L["stitchRunM"] / radius
            spline = curve.splines.new("POLY")
            spline.points.add(2)
            for k, q in enumerate((start, (start + end) / 2, end)):
                q = q / np.linalg.norm(q) * (r + (L["threadM"] * 0.6 if k == 1 else 0))
                spline.points[k].co = (*q, 1.0)
    curve.materials.append(mat)
    return curve


def ball():
    """A regulation baseball (origin at its centre) with its stitches parented to it."""
    radius = DIMENSIONS["ballDiameterM"] / 2
    b = mesh.link(bpy.data.objects.new("ball", _leather_mesh(radius, materials.leather())))
    stitches = mesh.link(bpy.data.objects.new("stitches", _stitch_curve(radius, materials.plain("thread", "thread"))))
    stitches.parent = b
    return b
