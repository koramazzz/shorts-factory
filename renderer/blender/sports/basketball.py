"""Basketball kit: an indoor court at true scale (maple floor, painted lines, both baskets with
backboard, rim and net on padded stanchions), tiered stands round it, and a regulation ball with its
black channels. No logos, no team marks.

Coordinates: metres, Z up, the centre of the court at the origin, the court's length along Y with a
basket at each end (end=+1 is the +Y basket), its width along X.

Sizes are the NBA's (Official Rules, rule 1: free-throw line 15 ft from the backboard's face, 2 in
lines, three-point line 3 ft in from the sidelines meeting an arc 23 ft 9 in from the middle of the
basket, restricted-area arc 4 ft from it, backboard 6 x 3.5 ft with a 24 x 18 in inner rectangle,
ring 18 in inside diameter with its upper edge 10 ft up and its inside edge 6 in from the board,
net 18 in long). The court is 94 x 50 ft with a 12 ft centre circle and a 16 ft lane, the
free-throw circle has a 6 ft radius and the backboard's face is 4 ft in from the end line
(Wikipedia, Basketball court; Key (basketball)). The board's lower edge sits 150 mm below the
ring's top (FIBA Basketball Equipment 2018), and the ball is 29.5 in round (NBA standard; Wikipedia,
Basketball (ball)).

Rules change the markings: RULES["nba1962"] is the court before 1964-65, when the lane was 12 ft
(widened to 16 ft that season, NBA.com 1964-65 season recap) and before the three-point line
(1979-80) and the restricted area; RULES["nba1950"] is the 6 ft lane before 1951-52 (doubled that
season because of George Mikan, Wikipedia, Key (basketball))."""
import math

import bmesh
import bpy
import numpy as np

from lib import crowd, materials, mesh, poses
from lib.motion import ease, facing_deg
from lib.nodes import material
from lib.timing import progress

FT, IN = 0.3048, 0.0254

DIMENSIONS = {
    "courtM": (50 * FT, 94 * FT), "lineM": 2 * IN, "centerCircleRadiusM": 6 * FT,
    "boardFromBaselineM": 4 * FT, "freeThrowFromBoardM": 15 * FT, "freeThrowCircleRadiusM": 6 * FT,
    "threePointArcM": 23.75 * FT, "threePointSideM": 3 * FT, "restrictedArcM": 4 * FT,
    "boardM": (6 * FT, 3.5 * FT), "boardBelowRimM": 0.150, "innerRectM": (24 * IN, 18 * IN),
    "rimTopM": 10 * FT, "rimInnerDiameterM": 18 * IN, "rimFromBoardM": 6 * IN, "netM": 18 * IN,
    "ballDiameterM": 29.5 * IN / math.pi,
}

RULES = {
    "nba": {"laneWidthM": 16 * FT, "threePoint": True, "restrictedArea": True},
    "nba1950": {"laneWidthM": 6 * FT, "threePoint": False, "restrictedArea": False},
    "nba1962": {"laneWidthM": 12 * FT, "threePoint": False, "restrictedArea": False},
}

LOOK = {
    "apronM": 3.2, "lineLiftM": 0.0006, "arcSegments": 96, "dash": {"count": 14, "duty": 0.55},
    "floor": {"plankM": (1.6, 0.057), "seamM": 0.0005, "light": (0.62, 0.36, 0.16), "dark": (0.42, 0.21, 0.085),
              "bias": 0.0, "grainScale": 38.0, "grainDistortion": 6.0, "grainGain": 0.18, "toneScale": 0.6,
              "rough": 0.22, "coat": 0.7, "coatRough": 0.04, "bump": 0.08},
    "paint": {"color": (0.80, 0.79, 0.75), "rough": 0.25, "coat": 0.7},
    "surround": {"color": (0.035, 0.034, 0.033), "rough": 0.6},
    "rim": {"color": (0.60, 0.11, 0.02), "rough": 0.35, "metallic": 0.6, "tubeM": 0.0085, "segments": 64,
            "sides": 16, "bracketM": (0.11, 0.06, 0.03)},
    "glass": {"color": (0.55, 0.62, 0.62), "alpha": 0.16, "rough": 0.04, "thickM": 0.03, "frameM": 0.05,
              "markM": 2 * IN},
    "net": {"loops": 12, "rows": 6, "bottomRadiusM": 0.14, "cordM": 0.0028, "sag": 0.012,
            "color": (0.82, 0.82, 0.80), "rough": 0.8},
    "stanchion": {"behindBaselineM": 2.2, "baseM": (1.4, 1.9, 0.95), "postM": 0.2, "armM": 0.16,
                  "padding": (0.05, 0.055, 0.06), "steel": (0.18, 0.18, 0.19),
                  "vinylScale": 60.0, "vinylRough": 0.45},
    "stands": {"fromCourtM": 4.2, "rows": 14, "depthM": 0.85, "riseM": 0.42, "wallM": 1.1},
    "ball": {"subdiv": 6, "leather": (0.42, 0.085, 0.018), "worn": (0.30, 0.07, 0.02), "channel": (0.012, 0.010, 0.009),
             "channelHalfM": 0.0032, "curveDeg": 52.0, "pebbleScale": 420.0, "pebbleM": 0.00035,
             "scuffScale": 18.0, "rough": 0.55},
}


# ---- where things are ----

# the players' outfit: a sleeveless jersey and shorts to mid-thigh, as in 1962 (fractions of height)
OUTFIT = {
    "jersey": {"from": 0.532, "sleeve": 0.0, "armhole": 0.092, "collarDrop": 0.03, "offset": 0.0108, "smooth": 160,
               "gap": 0.0032, "folds": (0.0020, 16.7), "solid": 0.0014},
    "pants": {"top": 0.573, "hem": 0.42, "offset": 0.0162, "smooth": 50, "gap": 0.0054,
              "folds": (0.0032, 14.8), "solid": 0.0016},
}
# poses for the figure (lib/skeleton.py: joint angles in degrees): holding the ball, a jump shot
# (load, release), an underhand free throw (low, release), a dribble, and defence (guard,
# contesting a shot, blocking one and swatting it away, waiting on the lane during a free throw)
POSES = {
    "hold": {"shoulder_l": (-35, 0, 0), "shoulder_r": (-35, 0, 0), "elbow_l": (-85, 0, 0), "elbow_r": (-85, 0, 0),
             "fingers_l": (30, 20, 0), "fingers_r": (30, 20, 0),
             "hip_l": (-8, 0, 0), "hip_r": (-8, 0, 0), "knee_l": (14, 0, 0), "knee_r": (14, 0, 0)},
    "load": {"shoulder_l": (-60, 0, 0), "shoulder_r": (-60, 0, 0), "elbow_l": (-105, 0, 0), "elbow_r": (-105, 0, 0),
             "hip_l": (-45, 0, 0), "hip_r": (-45, 0, 0), "knee_l": (75, 0, 0), "knee_r": (75, 0, 0),
             "ankle_l": (-28, 0, 0), "ankle_r": (-28, 0, 0), "waist": (18, 0, 0)},
    "release": {"shoulder_l": (-150, -10, 0), "shoulder_r": (-172, 0, 0), "elbow_l": (-35, 0, 0),
                "elbow_r": (-12, 0, 0), "ankle_l": (35, 0, 0), "ankle_r": (35, 0, 0)},
    "underLow": {"shoulder_l": (-12, 0, 0), "shoulder_r": (-12, 0, 0), "elbow_l": (-12, 0, 0), "elbow_r": (-12, 0, 0),
                 "hip_l": (-50, 0, 0), "hip_r": (-50, 0, 0), "knee_l": (70, 0, 0), "knee_r": (70, 0, 0),
                 "ankle_l": (-20, 0, 0), "ankle_r": (-20, 0, 0), "waist": (32, 0, 0), "neck": (-20, 0, 0)},
    "underRelease": {"shoulder_l": (-125, 0, 0), "shoulder_r": (-125, 0, 0), "elbow_l": (-8, 0, 0),
                     "elbow_r": (-8, 0, 0), "ankle_l": (25, 0, 0), "ankle_r": (25, 0, 0)},
    "guard": {"shoulder_l": (-30, -55, 0), "shoulder_r": (-30, 55, 0), "elbow_l": (-40, 0, 0), "elbow_r": (-40, 0, 0),
              "hip_l": (-30, 0, 0), "hip_r": (-30, 0, 0), "knee_l": (50, 0, 0), "knee_r": (50, 0, 0),
              "ankle_l": (-18, 0, 0), "ankle_r": (-18, 0, 0), "waist": (14, 0, 0)},
    "contest": {"shoulder_l": (-175, -5, 0), "shoulder_r": (-160, 10, 0), "elbow_l": (-10, 0, 0),
                "elbow_r": (-20, 0, 0), "ankle_l": (20, 0, 0), "ankle_r": (20, 0, 0)},
    "lane": {"shoulder_l": (-20, -12, 0), "shoulder_r": (-20, 12, 0), "elbow_l": (-50, 0, 0), "elbow_r": (-50, 0, 0),
             "hip_l": (-22, 0, 0), "hip_r": (-22, 0, 0), "knee_l": (38, 0, 0), "knee_r": (38, 0, 0),
             "ankle_l": (-14, 0, 0), "ankle_r": (-14, 0, 0), "waist": (12, 0, 0)},
    "block": {"shoulder_l": (-55, -30, 0), "elbow_l": (-60, 0, 0), "shoulder_r": (-172, 0, 0), "elbow_r": (-6, 0, 0),
              "fingers_r": (6, 0, 0), "ankle_l": (30, 0, 0), "ankle_r": (30, 0, 0), "knee_l": (22, 0, 0)},
    "swat": {"shoulder_l": (-40, -30, 0), "elbow_l": (-60, 0, 0), "shoulder_r": (-95, -10, 0), "elbow_r": (-15, 0, 0),
             "waist": (18, 0, -14), "ankle_l": (20, 0, 0), "ankle_r": (20, 0, 0)},
    "dribble": {"hips": (10, 0, 0), "waist": (18, 0, 0), "neck": (-15, 0, 0), "hip_l": (-30, 0, 0), "knee_l": (45, 0, 0),
                "hip_r": (-20, 0, 0), "knee_r": (35, 0, 0), "ankle_l": (-10, 0, 0), "shoulder_r": (-20, 12, 0),
                "elbow_r": (-55, 0, 0), "wrist_r": (30, 0, 0), "shoulder_l": (-25, -15, 0), "elbow_l": (-60, 0, 0),
                "fingers_r": (15, 10, 0)},
}


def baseline_y(end=1):
    return end * DIMENSIONS["courtM"][1] / 2


def basket_center(end=1):
    """Centre of the ring at the height of its upper edge: where a made shot passes through."""
    D = DIMENSIONS
    from_baseline = D["boardFromBaselineM"] + D["rimFromBoardM"] + D["rimInnerDiameterM"] / 2
    return (0.0, end * (D["courtM"][1] / 2 - from_baseline), D["rimTopM"])


def free_throw_spot(end=1):
    """The middle of the free-throw line on the floor (the shooter stands just behind it)."""
    D = DIMENSIONS
    return (0.0, end * (D["courtM"][1] / 2 - D["boardFromBaselineM"] - D["freeThrowFromBoardM"]), 0.0)


# ---- court ----

def court(rules="nba"):
    """The floor, its markings for these rules, both baskets and the stands. Returns the nets by end
    ({1: net, -1: net}) so a scene can make them swing when a shot drops."""
    R = RULES[rules]
    mats = {"floor": hardwood(), "paint": _gloss("paint", LOOK["paint"]),
            "surround": _plain("surround", LOOK["surround"]),
            "stands": materials.stands(), "padding": _vinyl()}
    _floor(mats)
    _markings(R, mats["paint"])
    _stands(mats)
    return {end: _basket(end, mats) for end in (1, -1)}


def _floor(mats):
    w, l = DIMENSIONS["courtM"]
    a = LOOK["apronM"]
    hw, hl = w / 2 + a, l / 2 + a
    mesh.mesh_object("floor", [(-hw, -hl, 0), (hw, -hl, 0), (hw, hl, 0), (-hw, hl, 0)], [(0, 1, 2, 3)], mats["floor"])
    g = 200.0
    mesh.mesh_object("surround", [(-g, -g, -0.002), (g, -g, -0.002), (g, g, -0.002), (-g, g, -0.002)], [(0, 1, 2, 3)],
                     mats["surround"])


def _markings(rules, mat):
    D, L = DIMENSIONS, LOOK
    w, l = D["courtM"]
    lw, z = D["lineM"], L["lineLiftM"]
    x0, x1, y0, y1 = -w / 2 + lw / 2, w / 2 - lw / 2, -l / 2 + lw / 2, l / 2 - lw / 2
    for i, (a, b) in enumerate([((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))]):
        mesh.strip(f"boundary {i}", a, b, lw, z, mat)
    mesh.strip("midcourt", (x0, 0), (x1, 0), lw, z, mat)
    mesh.arc("centre circle", (0, 0), D["centerCircleRadiusM"] - lw / 2, 0, 360, lw, z, mat, L["arcSegments"])
    for end in (1, -1):
        _end_markings(end, rules, mat)


def _end_markings(end, rules, mat):
    D, L = DIMENSIONS, LOOK
    lw, z, seg = D["lineM"], L["lineLiftM"], L["arcSegments"]
    base = baseline_y(end) - end * lw / 2
    ft_y = free_throw_spot(end)[1]
    half = rules["laneWidthM"] / 2 - lw / 2
    for s in (-1, 1):
        mesh.strip(f"lane {end} {s}", (s * half, base), (s * half, ft_y), lw, z, mat)
    mesh.strip(f"free throw {end}", (-half, ft_y), (half, ft_y), lw, z, mat)
    r = D["freeThrowCircleRadiusM"] - lw / 2
    out = 0 if end == -1 else 180            # the half circle away from the basket is solid
    mesh.arc(f"free throw circle {end}", (0, ft_y), r, out, out + 180, lw, z, mat, seg // 2)
    n, duty = L["dash"]["count"], L["dash"]["duty"]
    step = 180 / n
    for i in range(n):
        a0 = out + 180 + i * step + step * (1 - duty) / 2
        mesh.arc(f"free throw dash {end} {i}", (0, ft_y), r, a0, a0 + step * duty, lw, z, mat, 4)
    cx, cy, _ = basket_center(end)
    facing = -90 * end                        # the angle pointing from the basket toward mid-court
    if rules["threePoint"]:
        side = D["courtM"][0] / 2 - D["threePointSideM"] + lw / 2
        ra = D["threePointArcM"] - lw / 2
        meet = math.degrees(math.acos(side / ra))
        for s in (-1, 1):
            mesh.strip(f"corner three {end} {s}", (s * side, base), (s * side, cy - end * ra * math.sin(math.radians(meet))),
                       lw, z, mat)
        mesh.arc(f"three-point arc {end}", (cx, cy), ra, facing - (90 - meet), facing + (90 - meet), lw, z, mat, seg)
    if rules["restrictedArea"]:
        mesh.arc(f"restricted area {end}", (cx, cy), D["restrictedArcM"] - lw / 2, facing - 90, facing + 90, lw, z, mat,
                 seg // 2)


def _basket(end, mats):
    """Backboard, ring and net over the end line, on a padded stanchion behind it; returns the net."""
    D, L = DIMENSIONS, LOOK
    cx, cy, rim_top = basket_center(end)
    G, S = L["glass"], L["stanchion"]
    bw, bh = D["boardM"]
    face = baseline_y(end) - end * D["boardFromBaselineM"]
    bottom = rim_top - D["boardBelowRimM"]
    glass = mesh.box(f"backboard {end}", (0, face + end * G["thickM"] / 2, bottom + bh / 2), (bw, G["thickM"], bh),
                     _glass())
    glass.display_type = "SOLID"
    white = _gloss("board marks", LOOK["paint"])
    f, m = G["frameM"], G["markM"]
    front = face - end * 0.002
    _frame(f"board frame {end}", (0, front, bottom + bh / 2), bw, bh, f, white)
    iw, ih = D["innerRectM"]
    _frame(f"inner rectangle {end}", (0, front, rim_top + ih / 2 - m), iw, ih, m, white)

    rim_mat = _metal("rim", L["rim"])
    rr = D["rimInnerDiameterM"] / 2 + L["rim"]["tubeM"]
    _torus(f"rim {end}", (cx, cy, rim_top - L["rim"]["tubeM"]), rr, L["rim"]["tubeM"], rim_mat)
    bx, by, bz = L["rim"]["bracketM"]
    mesh.box(f"rim bracket {end}", (0, face - end * by / 2, rim_top - bz), (bx, by, bz * 2), rim_mat)
    net = _net(f"net {end}", (cx, cy, rim_top - L["rim"]["tubeM"] * 2), rr)

    steel = _metal("stanchion steel", {"color": S["steel"], "rough": 0.45, "metallic": 0.8})
    post_y = baseline_y(end) + end * S["behindBaselineM"]
    sx, sy, sz = S["baseM"]
    mesh.box(f"stanchion base {end}", (0, post_y + end * sy / 2 - end * 0.3, sz / 2), (sx, sy, sz), mats["padding"])
    top = bottom + bh * 0.55
    p = S["postM"]
    mesh.box(f"stanchion post {end}", (0, post_y, (sz + top) / 2), (p, p, top - sz), steel)
    arm_len = abs(post_y - (face + end * G["thickM"]))
    mesh.box(f"stanchion arm {end}", (0, (post_y + face + end * G["thickM"]) / 2, top), (S["armM"], arm_len, S["armM"]), steel)
    pad = 0.06
    mesh.box(f"board padding {end}", (0, face + end * G["thickM"] / 2, bottom - pad / 2), (bw + pad, G["thickM"] + pad, pad),
             mats["padding"])
    return net


def _frame(name, center, w, h, band, mat):
    """A painted rectangle outline (band wide) on the face of the board, facing along Y."""
    cx, cy, cz = center
    for i, (dx, dz, sx, sz) in enumerate([(0, (h - band) / 2, w, band), (0, -(h - band) / 2, w, band),
                                          ((w - band) / 2, 0, band, h), (-(w - band) / 2, 0, band, h)]):
        mesh.box(f"{name} {i}", (cx + dx, cy, cz + dz), (sx, 0.002, sz), mat)


def _torus(name, center, major, minor, mat):
    L = LOOK["rim"]
    m = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n, k = L["segments"], L["sides"]
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ring = []
        for j in range(k):
            b = 2 * math.pi * j / k
            r = major + minor * math.cos(b)
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(b))))
        rings.append(ring)
    for i in range(n):
        for j in range(k):
            a, b = rings[i], rings[(i + 1) % n]
            bm.faces.new((a[j], b[j], b[(j + 1) % k], a[(j + 1) % k]))
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True
    m.materials.append(mat)
    obj = mesh.link(bpy.data.objects.new(name, m))
    obj.location = center
    return obj


def _net(name, top_center, top_radius):
    """A diamond-mesh net of cords hanging from the ring's loops, narrowing toward the bottom. Its
    origin is at the ring, so scaling it makes the whole net swing from there."""
    D, N = DIMENSIONS, LOOK["net"]
    loops, rows = N["loops"], N["rows"]

    def node(r, j):
        k = r / rows
        radius = top_radius + (N["bottomRadiusM"] - top_radius) * (1 - (1 - k) ** 1.6)
        a = 2 * math.pi * (j + 0.5 * (r % 2)) / loops
        z = -D["netM"] * k - N["sag"] * math.sin(math.pi * k)
        return (radius * math.cos(a), radius * math.sin(a), z)

    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = N["cordM"] / 2
    curve.bevel_resolution = 1
    for j in range(loops):
        for step in (0, -1):                # each loop's two cords zig-zag down, crossing their neighbours'
            spline = curve.splines.new("POLY")
            pts = [node(0, j)]
            col = j
            for r in range(1, rows + 1):
                col = col + (step if r % 2 else step + 1)
                pts.append(node(r, col))
            spline.points.add(len(pts) - 1)
            for i, p in enumerate(pts):
                spline.points[i].co = (*p, 1.0)
    curve.materials.append(_plain("net", N))
    obj = mesh.link(bpy.data.objects.new(name, curve))
    obj.location = top_center
    return obj


def _stands(mats):
    """Four banks of tiered seating round the court, behind a low wall."""
    D, S = DIMENSIONS, LOOK["stands"]
    w, l = D["courtM"]
    hx, hy = w / 2 + S["fromCourtM"], l / 2 + S["fromCourtM"]
    prof = [(0.0, 0.0), (0.0, S["wallM"])]
    for _ in range(S["rows"]):
        d, h = prof[-1]
        prof += [(d, h + S["riseM"]), (d + S["depthM"], h + S["riseM"])]
    rows = []
    for name, (ox, oy), (ax, ay), (nx, ny), half in [
            ("east", (hx, 0), (0, 1), (1, 0), hy), ("west", (-hx, 0), (0, -1), (-1, 0), hy),
            ("north", (0, hy), (-1, 0), (0, 1), hx + prof[-1][0]), ("south", (0, -hy), (1, 0), (0, -1), hx + prof[-1][0])]:
        verts = [(ox + ax * s * half + nx * d, oy + ay * s * half + ny * d, h) for s in (-1, 1) for d, h in prof]
        n = len(prof)
        faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
        o = mesh.mesh_object(f"stands {name}", verts, faces, mats["stands"], smooth=False)
        o.data.materials.append(mats["padding"])
        o.data.polygons[0].material_index = 1
        rows += [([(ox + ax * s * half + nx * (d - S["depthM"] / 2), oy + ay * s * half + ny * (d - S["depthM"] / 2)) for s in (-1, 1)], h)
                 for d, h in prof[3::2]]
    crowd.fill(rows)


# ---- materials ----

def _plain(name, look):
    return material(name, lambda g: g.principled(Base_Color=tuple(look["color"]) + (1,), Roughness=look["rough"]))


def _gloss(name, look):
    return material(name, lambda g: g.principled(Base_Color=tuple(look["color"]) + (1,), Roughness=look["rough"],
                                                 Coat_Weight=look["coat"], Coat_Roughness=LOOK["floor"]["coatRough"]))


def _metal(name, look):
    return material(name, lambda g: g.principled(Base_Color=tuple(look["color"]) + (1,), Roughness=look["rough"],
                                                 Metallic=look["metallic"]))


def _vinyl():
    """The padding's vinyl cover: a soft sheen and a faint leathery texture."""
    S = LOOK["stanchion"]

    def build(g):
        grain = g.noise(g.coords(), S["vinylScale"], 4, 0.6)
        return g.principled(Base_Color=S["padding"] + (1,), Roughness=S["vinylRough"], Sheen_Weight=0.3,
                            Normal=(g.bump((grain, "Factor"), 0.25, 0.001), "Normal"))

    return material("padding", build)


def _glass():
    G = LOOK["glass"]
    return material("backboard glass", lambda g: g.principled(Base_Color=G["color"] + (1,), Roughness=G["rough"],
                                                              Alpha=G["alpha"], Coat_Weight=1.0, Coat_Roughness=0.02))


def hardwood():
    """A varnished maple floor: boards running the length of the court, each its own tone, with
    grain along the board, fine seams between them and a glossy coat that mirrors the lights."""
    L = LOOK["floor"]

    def build(g):
        xyz = g.node("ShaderNodeSeparateXYZ", {"Vector": g.coords()})
        along = g.node("ShaderNodeCombineXYZ", {"X": (xyz, "Y"), "Y": (xyz, "X")})
        plank_len, plank_w = L["plankM"]
        boards = g.node("ShaderNodeTexBrick", {"Vector": (along, "Vector"), "Scale": 1.0, "Color1": L["light"] + (1,),
                                               "Color2": L["dark"] + (1,), "Mortar": (0.02, 0.012, 0.006, 1),
                                               "Mortar Size": L["seamM"], "Mortar Smooth": 0.3, "Bias": L["bias"],
                                               "Brick Width": plank_len, "Row Height": plank_w},
                        offset=0.37, offset_frequency=3)
        warp = g.noise((along, "Vector"), 3.0, 3, 0.5)
        grain = g.node("ShaderNodeTexWave", {"Vector": (along, "Vector"), "Scale": L["grainScale"],
                                             "Distortion": L["grainDistortion"], "Detail": 4.0, "Detail Scale": 2.0,
                                             "Phase Offset": (warp, "Factor")}, wave_type="BANDS", bands_direction="Y")
        streak = g.ramp((grain, "Factor"), [(0.2, (1 - L["grainGain"],) * 3), (0.9, (1.0, 1.0, 1.0))])
        col = g.multiply((boards, "Color"), (streak, 0))
        tone = g.noise(g.coords(), L["toneScale"], 3, 0.5)
        col = g.multiply(col, (g.ramp((tone, "Factor"), [(0.3, (0.88, 0.88, 0.88)), (0.7, (1.06, 1.04, 1.02))]), 0))
        bump = g.bump((grain, "Factor"), L["bump"], 0.0004)
        return g.principled(Base_Color=col, Roughness=L["rough"], Normal=(bump, "Normal"), Coat_Weight=L["coat"],
                            Coat_Roughness=L["coatRough"])

    return material("hardwood", build)


def leather():
    """Pebbled orange leather; the mesh's 'channel' attribute (metres from the nearest channel's
    centre line) paints the black channels and sinks them a little."""
    L = LOOK["ball"]

    def build(g):
        co = g.coords()
        channel = g.node("ShaderNodeAttribute", attribute_name="channel")
        groove = g.node("ShaderNodeMapRange", {"Value": (channel, "Factor"), "From Min": L["channelHalfM"] * 0.8,
                                               "From Max": L["channelHalfM"] * 1.25, "To Min": 0.0, "To Max": 1.0})
        scuff = g.noise(co, L["scuffScale"], 5, 0.6)
        skin = g.ramp((scuff, "Factor"), [(0.35, L["worn"]), (0.65, L["leather"])])
        col = g.mix((groove, 0), L["channel"] + (1,), (skin, 0))
        pebbles = g.node("ShaderNodeTexVoronoi", {"Vector": co, "Scale": L["pebbleScale"]}, feature="SMOOTH_F1")
        height = g.math("ADD", (g.math("MULTIPLY", (groove, 0), 1.0), 0), (g.math("MULTIPLY", (pebbles, "Distance"), 0.25), 0))
        bump = g.bump((height, 0), 0.5, L["pebbleM"])
        return g.principled(Base_Color=col, Roughness=L["rough"], Normal=(bump, "Normal"), Sheen_Weight=0.1)

    return material("basketball leather", build)


# ---- ball ----

def channel_distance(unit, curve_deg):
    """Distance (in radians on the unit sphere) from each unit vector to the nearest of the ball's
    channels: two great circles at right angles (z = 0 and x = 0) and two small circles round the
    +x and -x axes, curve_deg from them, that split each half into four panels."""
    x, z = unit[:, 0], unit[:, 2]
    great = np.minimum(np.abs(np.arcsin(np.clip(z, -1, 1))), np.abs(np.arcsin(np.clip(x, -1, 1))))
    small = np.abs(np.arccos(np.clip(np.abs(x), -1, 1)) - math.radians(curve_deg))
    return np.minimum(great, small)


def ball():
    """A regulation basketball, origin at its centre."""
    L = LOOK["ball"]
    radius = DIMENSIONS["ballDiameterM"] / 2
    m = bpy.data.meshes.new("basketball")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=L["subdiv"], radius=1.0)
    bm.to_mesh(m)
    bm.free()
    co = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get("co", co)
    unit = co.reshape(-1, 3)
    m.vertices.foreach_set("co", (unit * radius).ravel())
    dist = channel_distance(unit, L["curveDeg"]) * radius
    m.attributes.new("channel", "FLOAT", "POINT").data.foreach_set("value", dist.astype(np.float32))
    for p in m.polygons:
        p.use_smooth = True
    m.materials.append(leather())
    return mesh.link(bpy.data.objects.new("basketball", m))


# ---- the jump shot ----

# When each part of a jump shot starts and ends (s; 0 = the ball leaves his hands), how high the man
# guarding it jumps (a share of the shooter's jump) and how far past his wrists the ball sits; then
# how fast the ball drops out of the net, and how the net swings.
SHOT = {"load": (-0.8, -0.35), "rise": (-0.35, -0.02), "air": (-0.25, 0.42), "down": (0.35, 0.8),
        "guardRise": (-0.3, 0.05), "guardAir": (-0.12, 0.52), "guardShare": 0.85, "holdReachM": 0.17}
SWISH = {"dropMs": 1.6, "gravityMs2": 9.81, "squeeze": 0.22, "stretch": 0.18, "decayS": 0.35, "hz": 2.6}


def stand(fig, xy, way, pose, lift=0.0):
    """A player in pose at xy, turned to way (x, y), his feet lift metres off the floor."""
    fig.place((*xy[:2], 0.0), facing_deg(way))
    fig.pose(pose)
    fig.plant(lift)


def in_hands(fig, reach=SHOT["holdReachM"]):
    """The ball's place between a player's hands: reach metres past his wrists, along his forearms."""
    hands, elbows = ([(a + b) / 2 for a, b in zip(fig.position(f"{j}_l"), fig.position(f"{j}_r"))] for j in ("wrist", "elbow"))
    way = [h - e for h, e in zip(hands, elbows)]
    n = math.hypot(*way) or 1.0
    return [h + w / n * reach for h, w in zip(hands, way)]


def _beat(name, tau):
    return ease(progress(tau, *SHOT[name]))


def _airborne(name, tau):
    return math.sin(math.pi * progress(tau, *SHOT[name]))


def jump_shot(fig, xy, way, tau, jump_m):
    """A player at tau of his jump shot from xy; returns where his hands hold the ball."""
    P = POSES
    pose = poses.mix(poses.mix(P["hold"], P["load"], _beat("load", tau)), P["release"], _beat("rise", tau))
    stand(fig, xy, way, poses.mix(pose, poses.STAND, _beat("down", tau)), jump_m * _airborne("air", tau))
    return in_hands(fig)


def guard_shot(fig, xy, way, tau, jump_m):
    """The man guarding that shot, going up with it a moment late."""
    stand(fig, xy, way, poses.mix(POSES["guard"], POSES["contest"], _beat("guardRise", tau)),
          SHOT["guardShare"] * jump_m * _airborne("guardAir", tau))


def through_net(end, since):
    """The ball's place since seconds after it passed the ring, falling to the floor."""
    x, y, z = basket_center(end)
    return (x, y, max(DIMENSIONS["ballDiameterM"] / 2, z - SWISH["dropMs"] * since - 0.5 * SWISH["gravityMs2"] * since ** 2))


def swing(net, since):
    """The net since seconds after a ball went through it (None: hanging still)."""
    W = SWISH
    k = math.exp(-since / W["decayS"]) * math.cos(2 * math.pi * W["hz"] * since) if since is not None else 0.0
    net.scale = (1 - W["squeeze"] * k, 1 - W["squeeze"] * k, 1 + W["stretch"] * k)
