"""Hockey kit: an NHL rink at true scale inside an empty arena (ice with its painted markings under
scuffs and skate scratches, white boards with the yellow kick plate, the glass, seat bowls and the
light banks with their lamps), the goals with their nets and goal lamps, a puck, sticks, and the skater's kit (helmet,
gloves and skates, and its outfit) for the generic figure. No logos anywhere: the centre circle is bare.

Coordinates: metres, Z up, centre ice at the origin, the rink's length along Y (the goals toward
-Y and +Y) and its width along X.

Sizes are the NHL Official Rules 2024-25 (media.nhl.com/site/asset/public/ext/2024-25/2024-25Rules.pdf):
rule 1.2, 200 x 85 ft with corners of 28 ft radius; 1.3, boards 42 in (40 to 48) above the ice,
white with a light yellow kick plate, glass 8 ft above the boards at the ends and at least 6 ft
along the sides; 1.5, goal lines 2 in wide, 11 ft from each end, blue lines 12 in wide, 64 ft from
the goal lines, centre red line 12 in; 1.7, goal crease of 6 ft radius with 4 ft 6 in crease lines
(1 ft outside the posts), referee's crease 10 ft radius; 1.8, the trapezoid 8 ft from each post at the
goal line and 11 ft at the end boards; 1.9, centre spot 12 in and circle 15 ft radius (blue), end
zone spots 2 ft across, 20 ft from the goal line and 22 ft either side of centre, circles 15 ft
radius, hash marks 2 ft long and 5 ft 7 in apart, neutral zone spots 5 ft from the blue lines and
44 ft apart; rule 2, goal 72 x 48 in inside, posts of 2 3/8 in pipe, 40 in deep, red posts and
crossbar and white frame, white nylon net; rule 10, sticks at most 63 in with a blade of 12.5 in
by 2 to 3 in; rule 13, the puck 3 in across and 1 in thick, black vulcanised rubber."""
import math

import bpy
import numpy as np
from mathutils import Vector

from lib import crowd, lighting, materials, mesh
from lib import gear, poses
from lib.figure import Figure, body
from lib.motion import ease, facing_deg, lerp, lerp3
from lib.nodes import material
from lib.timing import progress

FT, IN = 0.3048, 0.0254

DIMENSIONS = {
    "lengthM": 200 * FT, "widthM": 85 * FT, "cornerRadiusM": 28 * FT,
    "boardsM": 42 * IN, "glassEndM": 8 * FT, "glassSideM": 6 * FT,
    "goalLineFromEndM": 11 * FT, "goalLineM": 2 * IN, "blueFromGoalLineM": 64 * FT, "wideLineM": 12 * IN,
    "thinLineM": 2 * IN, "circleRadiusM": 15 * FT, "centreSpotM": 12 * IN, "spotM": 2 * FT,
    "endSpotFromGoalLineM": 20 * FT, "endSpotSideM": 22 * FT, "hashM": 2 * FT, "hashApartM": 5 * FT + 7 * IN,
    "neutralSpotFromBlueM": 5 * FT, "neutralSpotsApartM": 44 * FT,
    "creaseRadiusM": 6 * FT, "creaseLineM": 4.5 * FT, "creaseOutsidePostM": 1 * FT, "refereeCreaseM": 10 * FT,
    "trapezoidGoalLineM": 8 * FT, "trapezoidEndM": 11 * FT,
    "goalWidthM": 72 * IN, "goalHeightM": 48 * IN, "goalDepthM": 40 * IN, "postM": 2.375 * IN,
    "stickM": 63 * IN, "bladeM": (12.5 * IN, 2.5 * IN), "puckM": (3 * IN, 1 * IN),
}

SEATS = "seats"                       # the profile steps people sit on
LOOK = {
    "cornerSegments": 18, "panelM": 1.5, "lineSegments": 160,
    "lift": {"paint": 0.0008, "line": 0.0012},
    "ice": {"color": (0.70, 0.75, 0.80), "snow": (0.86, 0.88, 0.90), "cloudScale": 0.12, "snowEdge": (0.5, 0.8),
            "scratchScale": 3.0, "scratchStretch": 22.0, "scratchColor": (0.92, 0.94, 0.96), "scratchBand": 0.012, "scratchMix": 0.55,
            "roughClean": 0.06, "roughScuffed": 0.42, "bump": 0.05, "frost": 0.06},
    "paint": {"red": (0.62, 0.010, 0.025), "blue": (0.015, 0.07, 0.30), "creaseFill": (0.22, 0.45, 0.70)},
    "boards": {"color": (0.78, 0.78, 0.76), "kick": (0.80, 0.66, 0.18), "kickM": 0.25, "capM": 0.10,
               "cap": (0.62, 0.63, 0.64), "markScale": 9.0, "mark": (0.22, 0.22, 0.23), "rough": 0.32},
    "glass": {"tint": (0.85, 0.92, 0.95), "rough": 0.03, "ior": 1.5, "seamM": 0.012, "seam": (0.55, 0.58, 0.6)},
    "stands": {"frontM": 2.2, "wallM": 2.4, "decks": [{"rows": 16, "depthM": 0.85, "riseM": 0.42},
                                                       {"rows": 12, "depthM": 0.85, "riseM": 0.58}],
               "concourseM": (0.6, 3.5), "suiteM": (3.0, 2.0), "fasciaM": 5.0,
               "wall": (0.02, 0.02, 0.022),
               "suites": (1.0, 0.86, 0.66), "suitesStrength": 0.9, "suiteWindowM": (2.6, 1.1), "rough": 0.7},
    "lightBanks": {"heightM": 24.0, "grid": (5, 12), "spacingM": (5.0, 5.5), "sizeM": (1.0, 0.6),
                   "color": (1.0, 0.97, 0.92), "strength": 30.0, "watts": 200.0, "belowM": 0.05},
    "goal": {"red": (0.6, 0.02, 0.025), "white": (0.8, 0.8, 0.8), "topDepthM": 0.45, "rings": 10, "arc": 28,
             "cellM": 0.06, "cordM": 0.006, "net": (0.85, 0.85, 0.83)},
    "lamp": {"radiusM": 0.13, "aboveGlassM": 0.35, "off": (0.18, 0.02, 0.02), "on": (1.0, 0.02, 0.01),
             "strength": 6.0, "lightW": 400.0, "lightM": 0.3},
    "puck": {"color": (0.012, 0.012, 0.013), "rough": 0.55, "segments": 48},
    "stick": {"shaftM": (0.032, 0.021), "shaft": (0.03, 0.03, 0.032), "tape": (0.75, 0.74, 0.70),
              "bladeThickM": 0.011, "curveM": 0.75 * IN, "bladeSegments": 12, "rough": 0.45},
    # the skater: long sleeves over padded shoulders and elbows, bulky padded pants to above the
    # knee (lengths fractions of height); helmet (metres round the skull), gauntlet gloves, skates
    "outfit": {
        "jersey": {"from": 0.532, "sleeve": 0.97, "collarDrop": 0.016, "offset": 0.0216, "smooth": 160,
                   "gap": 0.0054, "folds": (0.0030, 14.0), "solid": 0.0016},
        "pants": {"top": 0.60, "hem": 0.36, "offset": 0.0297, "smooth": 80, "gap": 0.016,
                  "folds": (0.0024, 10.0), "solid": 0.0022},
    },
    "kit": {"helmet": {"pad": (0.02, 0.024, 0.02), "cut": [(0, 0.045), (50, 0.035), (75, -0.06), (110, -0.07),
                                                             (180, -0.075)],
                       "brim": [(0, 0.012), (40, 0.008), (60, 0.0)], "rows": 24, "segments": 64, "thickM": 0.009},
            "glove": {"lengthM": 0.25, "radii": (0.068, 0.07), "backM": 0.08},
            # the goalkeeper's: leg pads (11 in wide, up to 38 in tall, NHL Rule 11), a cage, a catching
            # glove and a blocker on the back of the stick hand
            "pads": {"sizeM": (11 * IN, 0.13, 0.84), "aheadM": 0.11, "fromM": 0.03, "bevelM": 0.045},
            "cage": {"gap": 0.04, "side": 0.01, "barsZ": (-0.115, -0.08, -0.045, -0.01, 0.025),
                     "barsDeg": (-50, -28, -9, 9, 28, 50), "spanDeg": 64, "spanZ": (-0.125, 0.04), "wire": 0.0048},
            "catcher": {"size": (0.30, 0.33, 0.13), "along": 0.08, "out": 0.04, "rim": 0.011},
            "blocker": {"sizeM": (8 * IN, 0.06, 15 * IN), "outM": 0.07, "bevelM": 0.02},
            "steel": (0.7, 0.72, 0.74), "bladeM": (0.004, 0.29, 0.045), "holderM": (0.018, 0.26, 0.035)},
}


# poses for the figure (lib/skeleton.py: joint angles in degrees): skating with the puck (carry,
# and push_l: the left leg's push, mirrored for the right), a wrist shot (windup, follow) and gliding
POSES = {
    "carry": {"hips": (25, 0, 0), "waist": (28, 0, 8), "neck": (-35, 0, 0), "hip_l": (-73, 0, 0), "knee_l": (72, 0, 0),
              "ankle_l": (-22, 0, 0), "hip_r": (-73, 0, 0), "knee_r": (72, 0, 0), "ankle_r": (-22, 0, 0),
              "shoulder_r": (-35, 0, -25), "elbow_r": (-55, 0, 0), "shoulder_l": (-55, 0, 10), "elbow_l": (-25, 0, 0),
              "fingers_l": (70, 40, 0), "fingers_r": (70, 40, 0)},
    "push_l": {"hip_l": (-45, -24, 0), "knee_l": (42, 0, 0), "ankle_l": (-5, 0, 0)},
    "windup": {"waist": (25, 0, 40), "shoulder_r": (-20, 0, -10), "elbow_r": (-70, 0, 0),
               "shoulder_l": (-10, 0, 45), "elbow_l": (-20, 0, 0)},
    "follow": {"waist": (20, 0, -35), "shoulder_r": (-70, 0, -30), "elbow_r": (-20, 0, 0),
               "shoulder_l": (-85, 0, -10), "elbow_l": (-5, 0, 0)},
    # the goalkeeper square to the puck, knees bent and wide
    "ready": {"hips": (18, 0, 0), "waist": (30, 0, 0), "neck": (-32, 0, 0), "hip_l": (-68, -16, 0), "knee_l": (70, 0, 0),
              "ankle_l": (-20, 0, 0), "hip_r": (-68, 16, 0), "knee_r": (70, 0, 0), "ankle_r": (-20, 0, 0),
              "fingers_l": (20, 20, 0), "fingers_r": (70, 40, 0)},
    "glide": {"hips": (18, 0, 0), "waist": (22, 0, 0), "neck": (-28, 0, 0), "hip_l": (-55, 0, 0), "knee_l": (55, 0, 0),
              "ankle_l": (-18, 0, 0), "hip_r": (-55, 0, 0), "knee_r": (55, 0, 0), "ankle_r": (-18, 0, 0),
              "shoulder_r": (-60, 0, -20), "elbow_r": (-40, 0, 0), "shoulder_l": (-70, 0, 15), "elbow_l": (-15, 0, 0),
              "fingers_l": (70, 40, 0), "fingers_r": (70, 40, 0)},
    # the referee upright on his skates, and with an arm up: a penalty is coming
    "upright": {"hips": (6, 0, 0), "waist": (6, 0, 0), "neck": (-6, 0, 0), "hip_l": (-14, -4, 0), "knee_l": (18, 0, 0), "ankle_l": (-6, 0, 0), "hip_r": (-14, 4, 0), "knee_r": (18, 0, 0), "ankle_r": (-6, 0, 0),
                "shoulder_l": (4, -10, 0), "elbow_l": (-20, 0, 0), "shoulder_r": (4, 10, 0), "elbow_r": (-20, 0, 0)},
    "armUp": {"shoulder_r": (-174, 6, 0), "elbow_r": (-6, 0, 0)},
    "sit": {"waist": (26, 0, 0), "neck": (-14, 0, 0), "hip_l": (-88, -8, 0), "knee_l": (84, 0, 0), "hip_r": (-88, 8, 0), "knee_r": (84, 0, 0),
            "shoulder_l": (-34, -6, 0), "elbow_l": (-52, 0, 0), "shoulder_r": (-40, 8, 0), "elbow_r": (-60, 0, 0), "fingers_l": (40, 20, 0), "fingers_r": (70, 40, 0)},
}
# the penalty box, set against the +X boards: its bench, the low wall in front of it and how a man sits
# there (hipM: his hip joints over the bench; the stick stands by his right knee, in his own frame)
BOX = {"lengthM": 3.2, "benchM": (0.40, 0.46), "gapM": 0.12, "wallM": (0.08, 0.72), "wallOutM": 1.35, "capM": 0.05, "hipM": 0.13,
       "bench": (0.30, 0.17, 0.08), "wall": (0.80, 0.81, 0.82), "cap": (0.62, 0.05, 0.04), "stick": {"x": -0.34, "y": -0.50, "grip": 0.92}}
# a man skating in for a wrist shot: his speed and his glide after it (m/s, s), the puck's speed and how it settles in the net
RUSH = {"ms": 7.0, "puckMs": 21.0, "windupS": 0.42, "followS": 0.6, "glideShare": 0.35, "glideS": 1.0, "settleS": 0.5, "restM": 0.55, "strideHz": 1.5}


# how a skater holds his stick and the puck: the left hand's place down the shaft (0 top, 1 heel) and
# where its elbow points (out to his left, and down); the blade's forehand side, from its toe, and
# the puck centre's gap to it
# GUARD: the goalkeeper's hands and his stick's heel in his own frame, facing -Y.
# SHOT: the wrist shot's blade angles (left of facing) and the share of it that is the wind-up
GUARD = {"_l": (0.46, -0.34, 0.78), "_r": (-0.44, -0.40, 0.70), "poles": {"_l": (1.0, 0.4, -0.6), "_r": (-1.0, 0.4, -0.6)},
         "heel": (-0.14, -0.72)}
SHOT = {"carryDeg": 28.0, "windupDeg": 105.0, "releaseDeg": 15.0, "windupShare": 0.6}
HOLD = {"lowerGrip": 0.36, "elbowPole": (0.8, -0.6), "forehandDeg": -90.0, "puckGapM": 0.045}


# ---- the rink's shape ----

def half_length():
    return DIMENSIONS["lengthM"] / 2


def goal_line_y():
    """Distance of each goal line from centre ice."""
    return half_length() - DIMENSIONS["goalLineFromEndM"]


def _corner_centres():
    D = DIMENSIONS
    return D["widthM"] / 2 - D["cornerRadiusM"], D["lengthM"] / 2 - D["cornerRadiusM"]


def half_width(y):
    """Half the ice's width at y (narrower round the corners)."""
    cx, cy = _corner_centres()
    r, over = DIMENSIONS["cornerRadiusM"], abs(y) - cy
    return cx + r if over <= 0 else cx + math.sqrt(max(0.0, r * r - over * over))


def outline(offset=0.0):
    """(x, y) points counter-clockwise round the boards, pushed out by offset metres: arcs in the
    corners and straight runs cut into glass-panel lengths (same count for every offset)."""
    L = LOOK
    cx, cy = _corner_centres()
    r = DIMENSIONS["cornerRadiusM"] + offset
    signs = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    pts = []
    for i, (sx, sy) in enumerate(signs):
        a0 = i * math.pi / 2
        pts += [(sx * cx + r * math.cos(a0 + math.pi / 2 * j / L["cornerSegments"]),
                 sy * cy + r * math.sin(a0 + math.pi / 2 * j / L["cornerSegments"])) for j in range(L["cornerSegments"])]
        nx, ny = signs[(i + 1) % 4]
        a1 = a0 + math.pi / 2
        start = (sx * cx + r * math.cos(a1), sy * cy + r * math.sin(a1))
        end = (nx * cx + r * math.cos(a1), ny * cy + r * math.sin(a1))
        n = max(1, round(math.dist(start, end) / L["panelM"]))
        pts += [(start[0] + (end[0] - start[0]) * k / n, start[1] + (end[1] - start[1]) * k / n) for k in range(n)]
    return pts


# ---- materials ----

def _ice_finish(g, color):
    """Rink ice over a colour: snowy patches, crossing skate scratches, glossy where clean."""
    L = LOOK["ice"]
    co = g.coords()
    cloud = g.noise(co, L["cloudScale"], 4, 0.5)
    snow = g.ramp((cloud, "Factor"), [(L["snowEdge"][0], (0, 0, 0)), (L["snowEdge"][1], (1, 1, 1))])
    col = g.mix((snow, 0), tuple(color) + (1,), L["snow"] + (1,))
    scratches = None
    for stretch in ((L["scratchStretch"], 1, 1), (1, L["scratchStretch"], 1), (0.7 * L["scratchStretch"], 0.7 * L["scratchStretch"], 1)):
        mapped = g.node("ShaderNodeMapping", {"Vector": co, "Scale": stretch})
        n = g.noise((mapped, "Vector"), L["scratchScale"], 3, 0.6)
        b = L["scratchBand"]
        line = g.ramp((n, "Factor"), [(0.5 - b, (0, 0, 0)), (0.5, (1, 1, 1)), (0.5 + b, (0, 0, 0))])
        scratches = line if scratches is None else g.math("MAXIMUM", (scratches, 0), (line, 0))
    col = g.mix((g.math("MULTIPLY", (scratches, 0), L["scratchMix"]), 0), col, L["scratchColor"] + (1,))
    wear = g.math("MAXIMUM", (snow, 0), (scratches, 0))
    rough = g.node("ShaderNodeMapRange", {"Value": (wear, 0), "To Min": L["roughClean"], "To Max": L["roughScuffed"]})
    bump = g.bump((scratches, 0), L["bump"], 0.0005)
    return g.principled(Base_Color=col, Roughness=(rough, 0), Normal=(bump, "Normal"))


def ice():
    return material("ice", lambda g: _ice_finish(g, LOOK["ice"]["color"]))


def paint(name, color):
    """Paint under the ice: the colour a little frosted, with the ice's scratches over it."""
    f = LOOK["ice"]["frost"]
    frosted = tuple(c + (w - c) * f for c, w in zip(color, LOOK["ice"]["color"]))
    return material(name, lambda g: _ice_finish(g, frosted))


def plain(name, color, rough, **extra):
    return material(name, lambda g: g.principled(Base_Color=tuple(color) + (1,), Roughness=rough, **extra))


def boards():
    """White board panels with dark puck marks."""
    L = LOOK["boards"]

    def build(g):
        marks = g.noise(g.coords(), L["markScale"], 6, 0.6)
        col = g.mix((g.ramp((marks, "Factor"), [(0.68, (0, 0, 0)), (0.75, (1, 1, 1))]), 0), L["color"] + (1,), L["mark"] + (1,))
        return g.principled(Base_Color=col, Roughness=L["rough"])

    return material("boards", build)


def glass():
    """Clear acrylic: see-through with a fresnel reflection (no refraction, so it costs no
    transmission bounces)."""
    L = LOOK["glass"]

    def build(g):
        see = g.node("ShaderNodeBsdfTransparent", {"Color": L["tint"] + (1,)})
        shine = g.node("ShaderNodeBsdfGlossy", {"Roughness": L["rough"]})
        fresnel = g.node("ShaderNodeFresnel", {"IOR": L["ior"]})
        mix = g.node("ShaderNodeMixShader")
        g.tree.links.new(fresnel.outputs[0], mix.inputs[0])
        g.tree.links.new(see.outputs[0], mix.inputs[1])
        g.tree.links.new(shine.outputs[0], mix.inputs[2])
        return mix

    return material("glass", build)


def suites():
    """The suites' windows: warm lit panes in dark frames round the arena."""
    L = LOOK["stands"]

    def build(g):
        xyz = g.node("ShaderNodeSeparateXYZ", {"Vector": g.coords()})
        uv = g.node("ShaderNodeCombineXYZ", {"X": (g.math("ADD", (xyz, "X"), (xyz, "Y")), 0), "Y": (xyz, "Z")})
        grid = g.node("ShaderNodeTexBrick", {"Vector": (uv, "Vector"), "Scale": 1.0, "Color1": L["suites"] + (1,),
                                             "Color2": tuple(c * 0.55 for c in L["suites"]) + (1,), "Mortar": (0, 0, 0, 1),
                                             "Mortar Size": 0.18, "Brick Width": L["suiteWindowM"][0],
                                             "Row Height": L["suiteWindowM"][1]}, offset=0.0)
        return g.node("ShaderNodeEmission", {"Color": (grid, "Color"), "Strength": L["suitesStrength"]})

    return material("suites", build)


def emitter(name, color, strength):
    return material(name, lambda g: g.node("ShaderNodeEmission", {"Color": tuple(color) + (1,), "Strength": strength}))


def net():
    """White nylon cord in a square mesh; the holes are see-through."""
    L = LOOK["goal"]

    def build(g):
        xyz = g.node("ShaderNodeSeparateXYZ", {"Vector": g.coords()})
        cord = None
        for axis in ("X", "Y", "Z"):
            cell = g.math("FRACT", (g.math("DIVIDE", (xyz, axis), L["cellM"]), 0))
            line = g.math("LESS_THAN", (cell, 0), L["cordM"] / L["cellM"])
            cord = line if cord is None else g.math("MAXIMUM", (cord, 0), (line, 0))
        hole = g.node("ShaderNodeBsdfTransparent")
        nylon = g.principled(Base_Color=L["net"] + (1,), Roughness=0.8, Sheen_Weight=0.3)
        mix = g.node("ShaderNodeMixShader")
        g.tree.links.new(cord.outputs[0], mix.inputs[0])
        g.tree.links.new(hole.outputs[0], mix.inputs[1])
        g.tree.links.new(nylon.outputs[0], mix.inputs[2])
        return mix

    return material("net", build)


# ---- mesh helpers ----

def _band(name, pts, z0, z1, mat):
    """A closed vertical wall along pts from height z0 to z1 (numbers, or functions of (x, y))."""
    def h(z, p):
        return z(*p) if callable(z) else z
    verts = [v for p in pts for v in ((p[0], p[1], h(z0, p)), (p[0], p[1], h(z1, p)))]
    n = len(pts)
    faces = [(2 * i, 2 * ((i + 1) % n), 2 * ((i + 1) % n) + 1, 2 * i + 1) for i in range(n)]
    return mesh.mesh_object(name, verts, faces, mat, smooth=False)


def _loft(name, profile, mats):
    """Rings of the board outline at (offset, height) steps, each face with the material named by
    the step it rises to: the arena bowl."""
    rings = [outline(off) for off, _, _ in profile]
    n = len(rings[0])
    verts = [(x, y, z) for ring, (_, z, _) in zip(rings, profile) for x, y in ring]
    faces, index = [], []
    keys = sorted({k for _, _, k in profile[1:]})
    for r in range(len(profile) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i))
            index.append(keys.index(profile[r + 1][2]))
    o = mesh.mesh_object(name, verts, faces, mats[keys[0]], smooth=False)
    for k in keys[1:]:
        o.data.materials.append(mats[k])
    for p, k in zip(o.data.polygons, index):
        p.material_index = k
    return o


def _circle(name, centre, radius, mat):
    """A painted 2 in circle outline."""
    mesh.arc(name, centre, radius, 0, 360, DIMENSIONS["thinLineM"], LOOK["lift"]["line"], mat, LOOK["lineSegments"])


def _spot(name, centre, diameter, z, mat):
    return mesh.disc(name, centre, diameter / 2, lambda r: z, 48, 1, mat)


def _tube(name, points, radius, mat):
    """A round tube along a polyline of (x, y, z) points."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, q in zip(spline.points, points):
        p.co = (*q, 1.0)
    curve.materials.append(mat)
    return mesh.link(bpy.data.objects.new(name, curve))


# ---- the rink ----

def rink():
    """The ice with its markings, boards, glass, the arena bowl and the light banks."""
    mats = {"ice": ice(), "red": paint("red paint", LOOK["paint"]["red"]), "blue": paint("blue paint", LOOK["paint"]["blue"]),
            "crease": paint("crease paint", LOOK["paint"]["creaseFill"])}
    mesh.mesh_object("ice", [(x, y, 0.0) for x, y in outline()], [tuple(range(len(outline())))], mats["ice"])
    _markings(mats)
    _boards_and_glass()
    _arena()


def _across(name, y, width, mat):
    w = half_width(y)
    mesh.strip(name, (-w, y), (w, y), width, LOOK["lift"]["line"], mat)


def _markings(m):
    D, z = DIMENSIONS, LOOK["lift"]["line"]
    gl, blue = goal_line_y(), goal_line_y() - D["blueFromGoalLineM"]
    _across("centre line", 0.0, D["wideLineM"], m["red"])
    _circle("centre circle", (0, 0), D["circleRadiusM"], m["blue"])
    _spot("centre spot", (0, 0), D["centreSpotM"], z + 0.0002, m["blue"])
    mesh.arc("referee crease", (-D["widthM"] / 2, 0), D["refereeCreaseM"], -90, 90, D["thinLineM"], z, m["red"],
             LOOK["lineSegments"])
    for end in (-1, 1):
        _across(f"blue line {end}", end * blue, D["wideLineM"], m["blue"])
        _across(f"goal line {end}", end * gl, D["goalLineM"], m["red"])
        for side in (-1, 1):
            spot = (side * D["neutralSpotsApartM"] / 2, end * (blue - D["neutralSpotFromBlueM"]))
            _spot(f"neutral spot {end} {side}", spot, D["spotM"], z, m["red"])
            _faceoff_circle(f"circle {end} {side}", (side * D["endSpotSideM"], end * (gl - D["endSpotFromGoalLineM"])), m["red"])
            post = D["goalWidthM"] / 2
            a = (side * (post + D["trapezoidGoalLineM"]), end * gl)
            b = (side * (post + D["trapezoidEndM"]), end * half_length())
            mesh.strip(f"trapezoid {end} {side}", a, b, D["thinLineM"], z, m["red"])
        _crease(end, m)


def _faceoff_circle(name, centre, mat):
    D, z = DIMENSIONS, LOOK["lift"]["line"]
    r = D["circleRadiusM"]
    _circle(name, centre, r, mat)
    _spot(f"{name} spot", centre, D["spotM"], z, mat)
    cx, cy = centre
    for side in (-1, 1):
        for row in (-1, 1):
            y = cy + row * D["hashApartM"] / 2
            x0 = cx + side * math.sqrt(r * r - (y - cy) ** 2)
            mesh.strip(f"{name} hash {side} {row}", (x0, y), (x0 + side * D["hashM"], y), D["thinLineM"], z, mat)


def _crease(end, m):
    """The goal crease: a 6 ft arc cut off by the crease lines, filled light blue, edged in red."""
    D, L = DIMENSIONS, LOOK
    gl, r = end * goal_line_y(), D["creaseRadiusM"]
    x = D["goalWidthM"] / 2 + D["creaseOutsidePostM"]
    a = math.asin(x / r)
    arc = [(r * math.sin(t), gl - end * r * math.cos(t)) for t in np.linspace(-a, a, 40)]
    edge = [(-x, gl)] + arc + [(x, gl)]
    if end < 0:
        edge = edge[::-1]
    mesh.mesh_object(f"crease {end}", [(px, py, L["lift"]["paint"]) for px, py in edge], [tuple(range(len(edge)))], m["crease"])
    for i, (p, q) in enumerate(zip(edge, edge[1:])):
        mesh.strip(f"crease edge {end} {i}", p, q, D["thinLineM"], L["lift"]["line"], m["red"])


def _boards_and_glass():
    D, B, G = DIMENSIONS, LOOK["boards"], LOOK["glass"]
    pts, h = outline(), D["boardsM"]
    _band("kick plate", pts, 0.0, B["kickM"], plain("kick plate", B["kick"], B["rough"]))
    _band("boards", pts, B["kickM"], h, boards())
    cap = outline(B["capM"])
    verts = [(x, y, h) for x, y in pts] + [(x, y, h) for x, y in cap]
    n = len(pts)
    mesh.mesh_object("board cap", verts, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
                     plain("board cap", B["cap"], B["rough"]), smooth=False)
    _band("board backs", cap, 0.0, h, plain("board backs", B["cap"], B["rough"]))
    _, cy = _corner_centres()

    def top(x, y):
        return h + (D["glassEndM"] if abs(y) > cy else D["glassSideM"])

    rim = outline(B["capM"] / 2)
    _band("glass", rim, h, top, glass())
    seam = plain("glass seams", G["seam"], 0.3)
    for i, (x, y) in enumerate(rim):
        _tube(f"seam {i}", [(x, y, h), (x, y, top(x, y))], G["seamM"], seam)


def _stands_profile():
    """(offset from the boards, height, material) up the lower bowl, the concourse and suites,
    the upper bowl and the fascia under the roof."""
    S = LOOK["stands"]
    prof = [(S["frontM"], 0.0, None), (S["frontM"], S["wallM"], "wall")]
    for i, deck in enumerate(S["decks"]):
        if i:
            d, z, _ = prof[-1]
            up, across = S["concourseM"]
            sh, sd = S["suiteM"]
            prof += [(d, z + up, "wall"), (d + across, z + up, "wall"), (d + across, z + up + sh, "suites"),
                     (d + across + sd, z + up + sh, "wall")]
        for _ in range(deck["rows"]):
            d, z, _ = prof[-1]
            prof += [(d, z + deck["riseM"], SEATS), (d + deck["depthM"], z + deck["riseM"], SEATS)]
    d, z, _ = prof[-1]
    return prof + [(d, z + S["fasciaM"], "wall")]


def _arena():
    S, Lb = LOOK["stands"], LOOK["lightBanks"]
    mats = {SEATS: materials.stands(), "wall": plain("arena walls", S["wall"], S["rough"]),
            "suites": suites()}
    prof = _stands_profile()
    _loft("arena", prof, mats)
    crowd.fill([(outline(d), z) for d, z in crowd.treads(prof, SEATS)], closed=True)
    lamp = emitter("light banks", Lb["color"], Lb["strength"])
    cols, rows = Lb["grid"]
    sx, sy = Lb["sizeM"]
    for i in range(cols):
        for j in range(rows):
            x, y = (i - (cols - 1) / 2) * Lb["spacingM"][0], (j - (rows - 1) / 2) * Lb["spacingM"][1]
            z = Lb["heightM"]
            mesh.mesh_object(f"light bank {i} {j}", [(x - sx / 2, y - sy / 2, z), (x - sx / 2, y + sy / 2, z),
                                                     (x + sx / 2, y + sy / 2, z), (x + sx / 2, y - sy / 2, z)],
                             [(0, 1, 2, 3)], lamp, smooth=False)


def seat_at(row, x):
    """A place in the stands behind the -Y end's boards: a seat row (0 the front one) and how far along
    it (x); returns the point on the floor there. The rink is toward +Y."""
    d, z = crowd.treads(_stands_profile(), SEATS)[row]
    return (x, -(half_length() + d), z)


def lights():
    """The arena's light: the shared indoor rig with a lamp just under every light bank."""
    B = LOOK["lightBanks"]
    lamps = {"grid": B["grid"], "spacingM": B["spacingM"], "heightM": B["heightM"] - B["belowM"], "sizeM": B["sizeM"],
             "watts": B["watts"]}
    return lighting.indoor_arena({**lighting.INDOOR_ARENA, "lamps": lamps, "color": B["color"]})


# ---- goals ----

def goal(end):
    """The goal on the +Y (end=1) or -Y (end=-1) goal line, opening toward centre ice. Returns the
    point at the middle of the back of the net, just above the ice, where a goal ends up."""
    D, L = DIMENSIONS, LOOK["goal"]
    gl, r = end * goal_line_y(), D["postM"] / 2
    x0, hgt, depth = D["goalWidthM"] / 2 + r, D["goalHeightM"], D["goalDepthM"]
    red, white = plain("goal red", L["red"], 0.35), plain("goal white", L["white"], 0.4)
    _tube(f"goal frame {end}", [(-x0, gl, 0.0), (-x0, gl, hgt + r), (x0, gl, hgt + r), (x0, gl, 0.0)], r, red)

    def back_depth(z):
        return depth + (L["topDepthM"] - depth) * z / hgt

    def at(t, z):
        """Net point: t in 0..pi round the back from one post to the other, at height z."""
        return (-x0 * math.cos(t), gl + end * back_depth(z) * math.sin(t), z)

    arc = np.linspace(0.0, math.pi, L["arc"])
    _tube(f"goal base {end}", [at(t, r) for t in arc], r, white)
    _tube(f"goal top {end}", [at(t, hgt) for t in arc], r * 0.8, white)
    rings = [hgt * k / L["rings"] for k in range(L["rings"] + 1)]
    verts = [at(t, z) for z in rings for t in arc] + [(0.0, gl, hgt)]
    n = len(arc)
    faces = [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n - 1)]
    top = len(verts) - 1
    faces += [((len(rings) - 1) * n + i, (len(rings) - 1) * n + i + 1, top) for i in range(n - 1)]
    mesh.mesh_object(f"net {end}", verts, faces, net(), smooth=True)
    return (0.0, gl + end * depth * 0.8, D["puckM"][1] / 2)


def goal_lamp(end):
    """The red goal lamp on top of the glass behind a goal: (lit dome, unlit dome, light). Key the
    domes' hide_render and the light's energy to switch it."""
    D, L = DIMENSIONS, LOOK["lamp"]
    z = D["boardsM"] + D["glassEndM"] + L["aboveGlassM"]
    y = end * (half_length() + LOOK["boards"]["capM"] / 2)
    domes = []
    for name, mat in (("lit", emitter("goal lamp lit", L["on"], L["strength"])),
                      ("unlit", plain("goal lamp unlit", L["off"], 0.2))):
        d = mesh.disc(f"goal lamp {name} {end}", (0.0, y), L["radiusM"],
                      lambda r, R=L["radiusM"]: z + math.sqrt(max(0.0, R * R - r * r)), 32, 8, mat)
        domes.append(d)
    light = bpy.data.lights.new(f"goal lamp light {end}", "POINT")
    light.color, light.shadow_soft_size = L["on"], L["lightM"]
    obj = mesh.link(bpy.data.objects.new(light.name, light))
    obj.location = (0.0, y - end * 0.4, z + L["radiusM"])
    return domes[0], domes[1], light


# ---- puck and stick ----

def puck():
    """A regulation puck, origin at its centre."""
    D, L = DIMENSIONS, LOOK["puck"]
    r, h = D["puckM"][0] / 2, D["puckM"][1] / 2
    return mesh.lathe("puck", [(-h, 0.0), (-h, r), (h, r), (h, 0.0)], L["segments"], plain("puck rubber", L["color"], L["rough"]))


class Stick:
    """A stick: a shaft from the top hand down to the heel of a taped blade lying on the ice."""

    def __init__(self, name, mat=None):
        """mat: the shaft's material (a figure's accent, so the gear matches), or plain black."""
        D, L = DIMENSIONS, LOOK["stick"]
        w, d = L["shaftM"]
        self.shaft = mesh.box(f"{name} shaft", (0.0, 0.0, -0.5), (w, d, 1.0),
                              mat or plain(f"{name} shaft", L["shaft"], L["rough"]))
        self.blade = self._blade(name)
        self.length = D["stickM"]

    @staticmethod
    def _blade(name):
        D, L = DIMENSIONS, LOOK["stick"]
        length, height = D["bladeM"]
        t, n = L["bladeThickM"], L["bladeSegments"]
        verts = []
        for i in range(n + 1):
            k = i / n
            bow = L["curveM"] * 4 * k * (1 - k)
            for y in (bow - t / 2, bow + t / 2):
                verts += [(length * k, y, 0.0), (length * k, y, height)]
        faces = []
        for i in range(n):
            a, b = 4 * i, 4 * (i + 1)
            faces += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a + 1, b + 1, b + 3, a + 3), (a, a + 2, b + 2, b)]
        faces += [(0, 1, 3, 2), (4 * n, 4 * n + 2, 4 * n + 3, 4 * n + 1)]
        return mesh.mesh_object(f"{name} blade", verts, faces, plain(f"{name} tape", L["tape"], 0.85), smooth=False)

    def hold(self, top, heel, toe):
        """Shaft from top (x, y, z) to heel (x, y, 0); the blade lies along toe, a unit (x, y)."""
        top, heel = Vector(top), Vector(heel)
        self.shaft.location = top
        self.shaft.rotation_euler = (heel - top).to_track_quat("-Z", "Y").to_euler()
        self.shaft.scale = (1.0, 1.0, (heel - top).length)
        self.blade.location = heel
        self.blade.rotation_euler = (0.0, 0.0, math.atan2(toe[1], toe[0]))

    def heel_toward(self, top, direction):
        """The point on the ice a shaft from top reaches when it leans along direction (unit x, y)."""
        reach = math.sqrt(max(0.0, self.length ** 2 - top[2] ** 2))
        return (top[0] + direction[0] * reach, top[1] + direction[1] * reach, 0.0)

    def blade_middle(self, heel, toe):
        half = DIMENSIONS["bladeM"][0] / 2
        return (heel[0] + toe[0] * half, heel[1] + toe[1] * half)

    def targets(self):
        return [(self.shaft, ("location", "rotation_euler", "scale")), (self.blade, ("location", "rotation_euler"))]


# ---- the skater's kit ----

def skate_height():
    """How far skates lift a figure: its soles sit this high above the ice."""
    return LOOK["kit"]["holderM"][2] + LOOK["kit"]["bladeM"][2]


def dress(fig, helmet=True, gloves=True):
    """Hockey gear on a figure dressed in LOOK["outfit"]: helmet (none in the early NHL), gauntlet gloves
    (officials wear none) and skates (a holder and a steel blade under each boot), all in its accent but the steel."""
    K, accent = LOOK["kit"], fig.mats["accent"]
    if helmet:
        gear.helmet(fig, "helmet", K["helmet"], accent)
    steel = plain(f"{fig.name} steel", K["steel"], 0.2, Metallic=1.0)
    d = body()
    for side, S in (("_l", ".L"), ("_r", ".R")):
        if gloves:
            gear.hand_pad(fig, side, "glove", K["glove"], accent)
        foot = d["verts"][d["regions"]["foot"] & (np.sign(d["verts"][:, 0]) == (1 if side == "_l" else -1))] * fig.h
        mid = (foot.min(axis=0) + foot.max(axis=0)) / 2
        z = foot[:, 2].min()
        for part, size, mat in (("holder", K["holderM"], accent), ("blade", K["bladeM"], steel)):
            z -= size[2]
            box = mesh.box(f"{fig.name} skate {part}{side}", (mid[0], mid[1], z + size[2] / 2), size, mat)
            fig.hang(box, f"foot{S}")


# ---- skating ----

def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def _turn(v, deg):
    a = math.radians(deg)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def hold_stick(f, stick, xy, heading, pose, stick_deg):
    """Stand a figure at xy facing heading (unit x, y) in pose; the stick, held at its top by the
    right hand, leans stick_deg left of heading and the left hand grips it lower down. Returns the
    blade's (heel, toe direction)."""
    f.place((xy[0], xy[1], 0.0), facing_deg(heading))
    f.pose(pose)
    f.plant(skate_height())
    top = f.position("wrist_r")
    lean = _turn(heading, stick_deg)
    heel = stick.heel_toward(top, lean)
    stick.hold(top, heel, lean)
    grip = Vector(top).lerp(Vector(heel), HOLD["lowerGrip"])
    out, down = HOLD["elbowPole"]
    left = _turn(heading, 90.0)
    f.reach("_l", grip, (left[0] * out, left[1] * out, down))
    return heel, lean


def puck_spot(stick, heel, toe_direction):
    """Where the puck's centre lies on the ice against a blade's forehand face."""
    mid = stick.blade_middle(heel, toe_direction)
    fore = _turn(toe_direction, HOLD["forehandDeg"])
    return (mid[0] + fore[0] * HOLD["puckGapM"], mid[1] + fore[1] * HOLD["puckGapM"], DIMENSIONS["puckM"][1] / 2)


class Skater:
    """A dressed figure with a stick, skating a route; its root height follows its bent legs."""

    def __init__(self, name, height, kit, helmet=True):
        self.fig = Figure(name, height=height, kit=kit, outfit=LOOK["outfit"])
        dress(self.fig, helmet)
        self.stick = Stick(name, self.fig.mats["accent"])

    def set(self, xy, heading, pose, stick_deg):
        """hold_stick for this skater."""
        return hold_stick(self.fig, self.stick, xy, heading, pose, stick_deg)

    def targets(self):
        return self.fig.targets() + self.stick.targets()

    def puck_spot(self, heel, toe_direction):
        """puck_spot on this skater's blade."""
        return puck_spot(self.stick, heel, toe_direction)


def stride(base, t, hz, amount=1.0):
    """The skating stride over a base pose: each leg in turn pushes out and back."""
    s = math.sin(2 * math.pi * hz * t) * amount
    push_l = POSES["push_l"]
    pose = poses.mix(base, {**base, **push_l}, max(0.0, s))
    return poses.mix(pose, {**pose, **poses.mirror(push_l)}, max(0.0, -s))


def wrist_shot(k):
    """The wrist shot at k (0 the puck on his blade .. 1 it leaves): the pose and the blade's angle."""
    P, S = POSES, SHOT
    wind = ease(min(1.0, k / S["windupShare"]))
    sweep = ease(max(0.0, (k - S["windupShare"]) / (1 - S["windupShare"])))
    pose = poses.onto(poses.onto(P["carry"], P["windup"], wind), P["follow"], sweep)
    return pose, lerp(lerp(S["carryDeg"], S["windupDeg"], wind), S["releaseDeg"], sweep)


class Rush:
    """A man skating in from start to where he lets a wrist shot go at a target in a net; play(tau)
    moves him, tau seconds after the puck leaves his blade, and returns where the puck is."""

    def __init__(self, man, start, at, target, ms=RUSH["ms"]):
        self.man, self.start, self.at, self.target, self.ms = man, start, at, target, ms
        self.way, self.toward = _unit(start, at), _unit(at, target)
        self.origin = self._carry(0.0)
        self.seconds = math.dist(self.origin, target) / RUSH["puckMs"]              # the puck's time in the air
        end = math.copysign(1.0, target[1])
        self.rest = (target[0] * 0.8, target[1] + end * RUSH["restM"], DIMENSIONS["puckM"][1] / 2)

    def _carry(self, tau):
        R = RUSH
        gone = self.ms * tau if tau < 0 else self.ms * R["glideShare"] * R["glideS"] * (1 - math.exp(-tau / R["glideS"]))
        xy = (self.at[0] + self.way[0] * gone, self.at[1] + self.way[1] * gone)
        k = progress(tau, -R["windupS"], 0.0)
        if k <= 0:
            return self.man.puck_spot(*self.man.set(xy, self.way, stride(POSES["carry"], tau, R["strideHz"], 0.9), SHOT["carryDeg"]))
        back = ease(progress(tau, R["followS"], 2 * R["followS"]))
        turn = ease(k) * (1 - back)
        pose, deg = wrist_shot(k)
        return self.man.puck_spot(*self.man.set(xy, _unit((0, 0), [lerp(a, b, turn) for a, b in zip(self.way, self.toward)]),
                                                poses.mix(pose, POSES["glide"], back), lerp(deg, SHOT["carryDeg"], back)))

    def play(self, tau):
        held = self._carry(tau)
        if tau < 0:
            return held
        if tau < self.seconds:
            return lerp3(self.origin, self.target, tau / self.seconds)
        return lerp3(self.target, self.rest, ease(progress(tau, self.seconds, self.seconds + RUSH["settleS"])))


class PenaltyBox:
    """A bench against the +X boards behind a low wall, y metres along the rink; seat(man) sits a skater there."""

    def __init__(self, y):
        B, x = BOX, half_width(y)
        (deep, high), (thick, tall), long = B["benchM"], B["wallM"], B["lengthM"]
        self.at = (x - B["gapM"] - deep / 2, y)
        wall = x - B["wallOutM"]
        mesh.box("penalty bench", (self.at[0], y, high - 0.03), (deep, long, 0.06), plain("bench", B["bench"], 0.4))
        mesh.box("penalty bench legs", (self.at[0], y, high / 2 - 0.03), (deep * 0.6, long * 0.9, high - 0.06), plain("bench legs", B["bench"], 0.6))
        mesh.box("penalty wall", (wall, y, tall / 2), (thick, long, tall), plain("box wall", B["wall"], 0.35))
        mesh.box("penalty wall cap", (wall, y, tall + B["capM"] / 2), (thick * 1.6, long, B["capM"]), plain("box cap", B["cap"], 0.35))

    def seat(self, man, rise=0.0, pose=POSES["glide"], turn_deg=0.0):
        """Sit him on the bench facing the ice; rise 1 has him on his feet in pose, turn_deg turns his head."""
        f, S, facing = man.fig, BOX["stick"], (-1.0, 0.0)
        f.place((*self.at, 0.0), facing_deg(facing))
        f.pose({**poses.mix(POSES["sit"], pose, rise), "head": (0.0, 0.0, turn_deg)})
        f.root.location.z += BOX["benchM"][1] + BOX["hipM"] - f.position("hip_l")[2]
        seated = f.root.location.z
        f.root.location.z = 0.0
        f.plant(skate_height())
        f.root.location.z = lerp(seated, f.root.location.z, rise)
        frame = f.root.matrix_basis.copy()
        frame.translation.z = 0.0
        heel = frame @ Vector((S["x"], S["y"], 0.0))
        if rise < 1:
            f.reach("_r", heel + Vector((0.0, 0.0, S["grip"])), frame.to_3x3() @ Vector((-1.0, 0.3, -0.6)))
        man.stick.hold(heel + Vector((0.0, 0.0, man.stick.length)), heel, facing)


class Goalie:
    """A goalkeeper: pads on his shins, a helmet with a cage (bare: neither), a catching glove, and a
    blocker over his stick."""

    def __init__(self, name, height, kit, bare=False):
        self.fig = Figure(name, height=height, kit=kit, outfit=LOOK["outfit"])
        f, K = self.fig, LOOK["kit"]
        dress(f, helmet=False)
        if not bare:
            _, centre, radii = gear.helmet(f, "mask", K["helmet"], f.mats["accent"])
            gear.cage(f, "cage", centre, radii, K["cage"], f.mats["accent"])
        gear.mitt(f, "_l", K["catcher"], f.mats["accent"])
        P, B = K["pads"], K["blocker"]
        for side, S in (("_l", ".L"), ("_r", ".R")):
            shin = f.rest(f"knee{side}")
            z = skate_height() * -1 + P["fromM"] + P["sizeM"][2] / 2
            self._pad(f"pad{side}", (shin[0], shin[1] - P["aheadM"], z), P, f"lowerleg01{S}", f.mats["kit"])
        wrist, along, palm = f.hand("_r")
        back = Vector(wrist) - Vector(palm) * B["outM"]
        self._pad("blocker", back, B, "wrist.R", f.mats["accent"])
        self.stick = Stick(name, f.mats["accent"])

    def _pad(self, name, centre, spec, bone, mat):
        pad = mesh.box(f"{self.fig.name} {name}", centre, spec["sizeM"], mat)
        soft = pad.modifiers.new("soft", "BEVEL")
        soft.width, soft.segments = spec["bevelM"], 4
        self.fig.hang(pad, bone)

    def set(self, xy, heading, reach=None):
        """In the crease at xy facing heading; reach: how far each hand ("_l", "_r") is stretched
        toward a save (his frame)."""
        f, G = self.fig, GUARD
        f.place((xy[0], xy[1], 0.0), facing_deg(heading))
        f.pose(POSES["ready"])
        f.plant(skate_height())
        frame = f.root.matrix_basis.copy()
        frame.translation.z = 0.0
        turn = frame.to_3x3()
        for hand in ("_l", "_r"):
            at = Vector(G[hand]) + Vector((reach or {}).get(hand, (0.0, 0.0, 0.0)))
            f.reach(hand, frame @ at, turn @ Vector(G["poles"][hand]))
        heel = frame @ Vector((*G["heel"], 0.0))
        toe = turn @ Vector((1.0, 0.0, 0.0))
        self.stick.hold(f.position("wrist_r"), heel, (toe.x, toe.y))

    def play(self, xy, heading, pose, stick_deg):
        """Out of the crease with the puck like a skater, both hands on the stick; returns where the
        puck lies on his blade."""
        return puck_spot(self.stick, *hold_stick(self.fig, self.stick, xy, heading, pose, stick_deg))

    def targets(self):
        return self.fig.targets() + self.stick.targets()
