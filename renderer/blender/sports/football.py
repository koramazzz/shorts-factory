"""American football kit: a pro field at true scale with every painted mark, the goalposts at both
ends, an empty stadium bowl round it, and a regulation ball with its laces. No league or team logo,
no end-zone name, no midfield emblem.

Coordinates: metres, Z up, the centre of the 50-yard line at the origin, the field's length along X
(+X is one end zone, -X the other), the sidelines at y = +-80 ft.

Sizes are the NFL's Official Playing Rules (Rule 1, The Field, and Rule 2, The Ball; the 2021 book
at operations.nfl.com, and its Field Markings list): a field 360 x 160 ft (120 x 53 1/3 yd) with
10-yard end zones, rimmed by a solid white border 6 ft wide; yard lines every 5 yards and lines
4 in wide, goal lines 8 in; inbounds (hash) marks 70 ft 9 in from each sideline and sideline marks
8 in inside the sideline, both 2 ft long at every yard; 1-yard marks 2 yards out from the middle of
each goal line; yard numbers (multiples of 10) 2 yards tall with their bottoms 12 yards from the
sideline, each with an arrow toward the nearer goal (not the 50) whose long sides are 36 in and
crossfield side 18 in, starting 15 in below the number's top and 6 in from its goal-line edge.
Goalposts: a crossbar 18 ft 6 in long, its top 10 ft above the ground, centred over the end line;
bright-gold single-standard posts offset behind the end line, uprights 3 to 4 in thick reaching
35 ft above the crossbar, a 4 x 42 in orange ribbon at the top of each. The ball: a prolate spheroid
11 to 11 1/4 in long, 28 to 28 1/2 in round the long way and 21 to 21 1/4 in the short way, of
pebble-grained, natural-tan leather (Rule 2, Section 1). Look values (the posts' offset, the
digits' width, the stadium) are in LOOK."""
import math

import bpy
import numpy as np
from mathutils import Quaternion, Vector

from lib import crowd, gear, lighting, materials, mesh, poses
from lib.figure import Figure
from lib.motion import ease, facing_deg, lerp3
from lib.nodes import material
from lib.timing import progress

FT, IN, YD = 0.3048, 0.0254, 0.9144

DIMENSIONS = {
    "halfLengthM": 60 * YD, "halfWidthM": 80 * FT, "endZoneM": 10 * YD, "yardM": YD,
    "borderM": 6 * FT, "lineM": 4 * IN, "goalLineM": 8 * IN,
    "hashFromSidelineM": 70 * FT + 9 * IN, "sidelineMarkInsetM": 8 * IN, "markM": 2 * FT,
    "patMarkFromGoalM": 2 * YD, "patMarkM": 1 * YD,
    "numberHeightM": 2 * YD, "numberFromSidelineM": 12 * YD,
    "arrowSideM": 36 * IN, "arrowBaseM": 18 * IN, "arrowBelowTopM": 15 * IN, "arrowGapM": 6 * IN,
    "crossbarM": 18 * FT + 6 * IN, "crossbarTopM": 10 * FT, "uprightAboveBarM": 35 * FT,
    "postDiameterM": 4 * IN, "ribbonM": (4 * IN, 42 * IN),
    "ballLengthM": 11.125 * IN, "ballLongCircM": 28.25 * IN, "ballShortCircM": 21.125 * IN,
}

SEATS = "seats"                       # the profile steps people sit on
LOOK = {
    "groundM": 500.0,
    "lift": {"paint": 0.004, "numbers": 0.005},
    "turf": {"stripeM": 5 * YD},                       # mowing stripes 5 yards wide, between the yard lines
    "paint": {"dirt": (0.02, 0.06, 0.012), "scuffScale": 25.0},
    "digit": {"gapM": 0.45, "offset": 0.012, "resolution": 6},
    "goalpost": {"color": (0.90, 0.55, 0.02), "rough": 0.32, "standBehindEndLineM": 6 * FT,
                 "standDiameterM": 0.17, "neckBendM": 0.55, "neckBelowBarM": 0.6, "tubeResolution": 4,
                 "pad": {"heightM": 1.6, "diameterM": 0.46, "color": (0.012, 0.014, 0.02), "rough": 0.75},
                 "ribbon": {"color": (1.0, 0.18, 0.01), "rough": 0.7, "tiltDeg": 18.0}},
    "stadium": {"sideClearM": 15.0, "endClearM": 11.0, "cornerM": 22.0, "cornerSegments": 16,
                "wallM": 2.4, "gapM": 3.0,
                "decks": [{"rows": 14, "depthM": 0.85, "riseM": 0.42}, {"rows": 12, "depthM": 0.85, "riseM": 0.58}],
                "suiteM": 3.4, "suiteDepthM": 4.0,
                "roofSetbackM": 2.0, "roofClearM": 3.5, "roofM": 1.6, "roofDepthM": 16.0},
    # a fixed roof (Allegiant Stadium, Las Vegas, is a domed stadium): its rise above the bowl's
    # rim, panels glowing faintly with daylight between dark ribs
    "dome": {"riseM": 22.0, "rings": 24, "ribM": 14.0, "ribShare": 0.96, "panel": (0.42, 0.43, 0.44),
             "rib": (0.03, 0.03, 0.035), "rough": 0.8, "glow": 0.35},
    "ball": {"rings": 96, "segments": 64, "panels": 4, "laceSeamDeg": 0.0,
             "laces": 8, "laceSpanM": 0.10, "laceLengthM": 0.025, "laceWidthM": 0.0032, "laceLiftM": 0.0012,
             "spineWidthM": 0.0045,
             "leather": {"white": (0.20, 0.072, 0.030), "scuff": (0.12, 0.043, 0.018),
                         "groove": (0.035, 0.014, 0.008), "grooveM": 0.0016, "grainScale": 900.0,
                         "scuffScale": 60.0, "rough": 0.55},
             "lace": {"color": (0.82, 0.80, 0.74), "rough": 0.7}},
}


# the players: a short-sleeved jersey standing out over shoulder pads, pants to the knee (lengths fractions of
# height); a helmet with its face mask (metres round the skull)
OUTFIT = {
    "jersey": {"from": 0.532, "sleeve": 0.3, "collarDrop": 0.016, "offset": 0.0162, "smooth": 160,
               "gap": 0.0038, "folds": (0.0024, 16.7), "solid": 0.0016,
               "pads": {"from": 0.70, "to": 0.80, "extra": 0.022}},
    "pants": {"top": 0.573, "hem": 0.27, "offset": 0.0141, "smooth": 50, "gap": 0.0054,
              "folds": (0.0032, 14.8), "solid": 0.0016},
}
# the same in the cold: big pads under a jersey that hangs loose, creased cloth
WINTER = {
    "jersey": {"from": 0.522, "sleeve": 0.46, "collarDrop": 0.004, "offset": 0.0195, "smooth": 300,
               "gap": 0.0050, "folds": (0.0062, 21.0), "solid": 0.0022,
               "pads": {"from": 0.72, "to": 0.80, "extra": 0.040, "neckX": (0.0, 0.09)},
               "loose": {"from": 0.55, "to": 0.735, "extra": 0.030}},
    "pants": {"top": 0.560, "hem": 0.262, "offset": 0.0175, "smooth": 40, "gap": 0.0060,
              "folds": (0.0050, 19.0), "solid": 0.0020},
}
# the dome's light: big soft lamps hung in a grid under the roof (see lighting.indoor_arena)
DOME_LIGHTS = {
    "world": (0.01, 0.01, 0.012), "worldStrength": 1.0,
    "lamps": {"grid": (5, 3), "spacingM": (24.0, 20.0), "heightM": 38.0, "sizeM": (8.0, 5.0), "watts": 9000.0},
    "color": (1.0, 0.95, 0.88),
}
# an afternoon game: the sun high enough to clear the bowl's upper deck
DAY = {**lighting.STADIUM_DAY, "skyStrength": 0.12,
       "floods": [{"azimuthDeg": 62, "elevationDeg": 58, "strength": 4.6}]}
# poses for the figure (lib/skeleton.py: joint angles in degrees): the kicker's stance, run-up
# strides, plant, contact and follow-through; the holder kneeling; a lineman blocking and set in his
# stance; an arm tucking the ball away, and hands up for a catch
POSES = {
    "stance": {"waist": (8, 0, 0), "shoulder_l": (0, -12, 0), "shoulder_r": (0, 12, 0), "elbow_l": (-15, 0, 0),
               "elbow_r": (-15, 0, 0), "knee_l": (8, 0, 0), "knee_r": (8, 0, 0), "hip_l": (-6, 0, 0), "hip_r": (-6, 0, 0)},
    "strideL": {"hip_l": (-35, 0, 0), "knee_l": (20, 0, 0), "hip_r": (25, 0, 0), "knee_r": (55, 0, 0),
                "waist": (12, 0, 0), "shoulder_l": (25, -20, 0), "shoulder_r": (-30, 20, 0), "elbow_l": (-30, 0, 0), "elbow_r": (-30, 0, 0)},
    "strideR": {"hip_r": (-35, 0, 0), "knee_r": (20, 0, 0), "hip_l": (25, 0, 0), "knee_l": (55, 0, 0),
                "waist": (12, 0, 0), "shoulder_l": (-30, -20, 0), "shoulder_r": (25, 20, 0), "elbow_l": (-30, 0, 0), "elbow_r": (-30, 0, 0)},
    "plant": {"hip_l": (-25, 0, 0), "knee_l": (25, 0, 0), "hip_r": (45, 0, 0), "knee_r": (115, 0, 0),
              "waist": (5, 0, 10), "shoulder_l": (0, -75, 0), "shoulder_r": (20, 45, 0), "elbow_l": (-10, 0, 0)},
    "contact": {"hip_l": (-15, 0, 0), "knee_l": (20, 0, 0), "hip_r": (-40, 0, 0), "knee_r": (15, 0, 0),
                "waist": (0, 0, -10), "shoulder_l": (0, -80, 0), "shoulder_r": (-10, 40, 0), "elbow_l": (-10, 0, 0)},
    "follow": {"hip_l": (-5, 0, 0), "knee_l": (10, 0, 0), "hip_r": (-105, 0, 0), "knee_r": (5, 0, 0),
               "waist": (-12, 0, -20), "shoulder_l": (-40, -60, 0), "shoulder_r": (40, 30, 0), "elbow_l": (-20, 0, 0)},
    "kneel": {"hip_r": (-90, 0, 0), "knee_r": (88, 0, 0), "hip_l": (8, 0, 0), "knee_l": (95, 0, 0), "ankle_l": (-60, 0, 0),
              "waist": (28, 0, 12), "neck": (15, 0, 10), "shoulder_r": (-45, 15, 0), "elbow_r": (-35, 0, 0),
              "fingers_l": (6, 25, 0), "fingers_r": (25, 15, 0)},
    "set": {"hip_l": (-95, -12, 0), "knee_l": (100, 0, 0), "hip_r": (-80, 12, 0), "knee_r": (105, 0, 0), "waist": (45, 0, 0),
            "neck": (-30, 0, 0), "shoulder_l": (-15, -10, 0), "elbow_l": (-70, 0, 0), "shoulder_r": (-55, 8, 0), "elbow_r": (-8, 0, 0)},
    "tuck": {"shoulder_l": (12, -8, 0), "elbow_l": (-108, 0, 0), "wrist_l": (-15, 0, 0), "fingers_l": (45, 25, 0)},
    "catch": {"shoulder_l": (-95, -4, 0), "elbow_l": (-38, 0, 0), "shoulder_r": (-95, 4, 0), "elbow_r": (-38, 0, 0),
              "fingers_l": (15, 25, 0), "fingers_r": (15, 25, 0), "neck": (-12, 0, 0)},
    "block": {"hip_l": (-45, 0, 0), "knee_l": (60, 0, 0), "hip_r": (-45, 0, 0), "knee_r": (60, 0, 0), "waist": (35, 0, 0),
              "shoulder_l": (-70, -10, 0), "shoulder_r": (-70, 10, 0), "elbow_l": (-50, 0, 0), "elbow_r": (-50, 0, 0)},
}
# a right-hander's throw, k 0 ready .. 1 the ball leaves his hand .. 1.5 the follow-through: the body
# and where his wrists are in his own frame (metres for a 1.88 m man, facing -Y)
THROW = {
    "keys": [
        {"k": 0.0, "body": {"knee_l": (12, 0, 0), "knee_r": (14, 0, 0), "hip_l": (-10, 0, 0), "hip_r": (-10, 0, 0), "waist": (4, 0, -20)},
         "hands": {"_r": (-0.10, -0.26, 1.38), "_l": (0.06, -0.28, 1.36)}},
        {"k": 0.6, "body": {"hip_l": (-28, 0, 0), "knee_l": (16, 0, 0), "hip_r": (12, 0, 0), "knee_r": (24, 0, 0), "waist": (-4, 0, -55)},
         "hands": {"_r": (-0.36, 0.16, 1.68), "_l": (0.34, -0.42, 1.52)}},
        {"k": 1.0, "body": {"hip_l": (-32, 0, 0), "knee_l": (28, 0, 0), "hip_r": (26, 0, 0), "knee_r": (28, 0, 0), "waist": (10, 0, 15)},
         "hands": {"_r": (-0.24, -0.42, 1.92), "_l": (0.36, 0.02, 1.25)}},
        {"k": 1.5, "body": {"hip_l": (-34, 0, 0), "knee_l": (30, 0, 0), "hip_r": (34, 0, 0), "knee_r": (40, 0, 0), "waist": (24, 0, 40)},
         "hands": {"_r": (0.12, -0.48, 1.12), "_l": (0.38, 0.12, 1.22)}},
    ],
    "poles": {"_r": (-1.0, 0.5, -0.2), "_l": (1.0, 0.2, -0.8)},
    "grip": (40, 30, 0), "heightM": 1.88,
}
BALL = {"tuckAt": 0.72, "tuckOut": 0.05,     # the tucked ball: along the forearm (0 elbow, 1 wrist), and above it
        "palmAt": 0.75}                      # a ball in the hand: from the wrist (0) to the fingertip (1)
# a place kick (metres and seconds): the run-up, the swing into the ball, the follow-through, and
# where the kicking man's other foot lands beside it
KICK = {"runUpM": 5.0, "runUpS": 0.9, "swingS": 0.22, "followS": 0.4, "sideM": 0.16, "behindM": 0.25, "gatherM": 1.5}
# the holder kneels at sideM to the right of the ball, his left index fingertip on its top tip
HOLDER = {"sideM": 0.5, "backM": 0.12, "elbowPole": (0.3, 0.6, -0.2), "tries": 4}
GEAR = {
    "helmet": {"pad": (0.026, 0.03, 0.024), "cut": [(0, 0.03), (45, 0.02), (70, -0.07), (100, -0.125), (150, -0.10),
                                                     (180, -0.095)],
               "brim": [(0, 0.008), (40, 0.0)], "rows": 24, "segments": 64, "thickM": 0.01},
    "mask": {"gap": 0.05, "side": 0.0, "barsZ": (-0.11, -0.075, -0.035), "barsDeg": (-24, 24), "spanDeg": 70,
             "spanZ": (-0.115, -0.03), "wire": 0.006},
}


def dress(fig):
    """Football gear on a figure dressed in OUTFIT (its jersey stands out over shoulder pads): a
    helmet and face mask in its accent."""
    G, accent = GEAR, fig.mats["accent"]
    _, centre, radii = gear.helmet(fig, "helmet", G["helmet"], accent)
    gear.cage(fig, "face mask", centre, radii, G["mask"], accent)


def _solid(name, color, rough):
    return material(name, lambda g: g.principled(Base_Color=tuple(color) + (1,), Roughness=rough))


# ---- field ----

def goal_line_x(end=1):
    """x of the goal line at the +X end (end=1) or the -X end (end=-1)."""
    D = DIMENSIONS
    return end * (D["halfLengthM"] - D["endZoneM"])


def end_line_x(end=1):
    return end * DIMENSIONS["halfLengthM"]


def yard_line_x(yards_from_goal, end=1):
    """x of the yard line that many yards out from the goal line at that end (50 is midfield)."""
    return goal_line_x(end) - end * yards_from_goal * DIMENSIONS["yardM"]


def field(dome=False, posts_on_goal_line=False):
    """Turf, every painted mark, both goalposts and the stadium bowl; with dome, a fixed roof over
    it (light it with lighting.indoor_arena(DOME_LIGHTS)); with posts_on_goal_line, the goalposts
    where the NFL had them until 1974."""
    L = LOOK
    turf = materials.grass(**L["turf"])
    paint = materials.chalk(**L["paint"])
    g = L["groundM"] / 2
    mesh.mesh_object("turf", [(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [(0, 1, 2, 3)], turf)
    _quads("markings", _marking_rects(), L["lift"]["paint"], paint)
    _numbers(paint)
    for end in (-1, 1):
        goalpost(end, goal_line_x(end) if posts_on_goal_line else end_line_x(end))
    _stadium()
    if dome:
        _dome()


def _marking_rects():
    """Every painted rectangle as (x0, x1, y0, y1): border, yard lines, goal lines, hash and
    sideline marks, and the 1-yard marks in front of each goal."""
    D = DIMENSIONS
    hx, hy, b, w, yd = D["halfLengthM"], D["halfWidthM"], D["borderM"], D["lineM"], D["yardM"]
    rects = [(-hx - b, hx + b, -hy - b, -hy), (-hx - b, hx + b, hy, hy + b),        # sideline borders
             (-hx - b, -hx, -hy, hy), (hx, hx + b, -hy, hy)]                           # end line borders
    for end in (-1, 1):
        gx = goal_line_x(end)                      # the goal line's width lies in its end zone
        rects.append((min(gx, gx + end * D["goalLineM"]), max(gx, gx + end * D["goalLineM"]), -hy, hy))
        px = gx - end * D["patMarkFromGoalM"]
        rects.append((px - w / 2, px + w / 2, -D["patMarkM"] / 2, D["patMarkM"] / 2))
    gx = goal_line_x(1)
    for k in range(1, 100):
        x = gx - k * yd
        if k % 5 == 0:
            rects.append((x - w / 2, x + w / 2, -hy, hy))
            continue
        for side in (-1, 1):
            hash_in = hy - D["hashFromSidelineM"]
            side_in = hy - D["sidelineMarkInsetM"]
            for inner in (hash_in, side_in - D["markM"]):
                y0, y1 = inner, inner + D["markM"]
                rects.append((x - w / 2, x + w / 2, *sorted((side * y0, side * y1))))
    return rects


def _quads(name, rects, z, mat):
    """One flat mesh of axis-aligned rectangles (x0, x1, y0, y1) at height z."""
    verts, faces = [], []
    for x0, x1, y0, y1 in rects:
        i = len(verts)
        verts += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        faces.append((i, i + 1, i + 2, i + 3))
    return mesh.mesh_object(name, verts, faces, mat, smooth=False)


def _numbers(mat):
    """The yard numbers 10 to 50 on both sides of the field, bottoms toward their sideline, with the
    arrows that point to the nearer goal."""
    D = DIMENSIONS
    arrows = []
    for yards in range(10, 100, 10):
        label = str(min(yards, 100 - yards))
        x = yard_line_x(yards)
        for side in (-1, 1):
            bottom = side * (D["halfWidthM"] - D["numberFromSidelineM"])
            outer = _yard_number(label, x, bottom, side, mat)
            if yards != 50:
                arrows.append(_arrow(outer, bottom, side, 1 if yards > 50 else -1))
    verts, faces = [], []
    for tri in arrows:
        faces.append(tuple(range(len(verts), len(verts) + 3)))
        verts += tri
    mesh.mesh_object("yard arrows", verts, faces, mat, smooth=False)


def _yard_number(label, x, bottom, side, mat):
    """Two digits either side of the yard line at x; returns the x span (left, right) they cover,
    for the arrow beside them."""
    L = LOOK["digit"]
    edges = []
    for k, ch in enumerate(label):
        on_left = (k == 0) == (side < 0)           # read from its own sideline, the first digit is on the left
        o = _digit(f"yard {label} {side} {k}", ch, mat)
        width = o.dimensions.x
        # seen from its sideline the digit's left is -X on the near side and +X on the far side
        reading_left = x - L["gapM"] - width if on_left else x + L["gapM"]
        if side < 0:
            o.location = (reading_left, bottom, LOOK["lift"]["numbers"])
        else:
            o.rotation_euler = (0.0, 0.0, math.pi)
            o.location = (reading_left + width, bottom, LOOK["lift"]["numbers"])
        edges.append((reading_left, reading_left + width))
    return min(e[0] for e in edges), max(e[1] for e in edges)


def _digit(name, ch, mat):
    """A flat digit of the built-in font, scaled so the glyph is exactly a number's height, with its
    left edge and baseline at the object's origin."""
    L = LOOK["digit"]
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = ch
    curve.offset = L["offset"]
    curve.resolution_u = L["resolution"]
    curve.materials.append(mat)
    o = mesh.link(bpy.data.objects.new(name, curve))
    bpy.context.view_layer.update()
    lo = np.min([list(c) for c in o.bound_box], axis=0)
    hi = np.max([list(c) for c in o.bound_box], axis=0)
    s = DIMENSIONS["numberHeightM"] / (hi[1] - lo[1])
    curve.size = s
    curve.offset_x, curve.offset_y = -lo[0] * s, -lo[1] * s
    bpy.context.view_layer.update()
    return o


def _arrow(number_span, bottom, side, goal):
    """The triangle beside a number's top, pointing (goal = +1 or -1) along X to the nearer goal."""
    D = DIMENSIONS
    top = bottom + side * D["numberHeightM"]
    base_x = (number_span[1] if goal > 0 else number_span[0]) + goal * D["arrowGapM"]
    y_hi = top - side * D["arrowBelowTopM"]
    y_lo = y_hi - side * D["arrowBaseM"]
    tip_len = math.sqrt(D["arrowSideM"] ** 2 - (D["arrowBaseM"] / 2) ** 2)
    z = LOOK["lift"]["numbers"]
    return [(base_x, y_hi, z), (base_x, y_lo, z), (base_x + goal * tip_len, (y_hi + y_lo) / 2, z)]


# ---- goalposts ----

def crossbar_top(end=1):
    """The middle of the top of the crossbar at that end: where a kick has to pass above."""
    return (end_line_x(end), 0.0, DIMENSIONS["crossbarTopM"])


def tube(name, points, radius, mat, resolution=None):
    """A round tube through points (a curve with a bevel), ends capped."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = resolution or LOOK["goalpost"]["tubeResolution"]
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, q in zip(spline.points, points):
        p.co = (*q, 1.0)
    curve.materials.append(mat)
    return mesh.link(bpy.data.objects.new(name, curve))


def _bend(a, corner, b, radius, steps=8):
    """Points rounding the corner of the path a -> corner -> b with this radius."""
    a, c, b = (np.array(v, float) for v in (a, corner, b))
    u, v = (a - c) / np.linalg.norm(a - c), (b - c) / np.linalg.norm(b - c)
    p0, p1 = c + u * radius, c + v * radius
    return [tuple((1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p1) for t in np.linspace(0, 1, steps)]


def goalpost(end, x):
    """A single-standard (gooseneck) goalpost at that end, its crossbar over the line at x."""
    D, L = DIMENSIONS, LOOK["goalpost"]
    gold = _solid(f"goalpost {end}", L["color"], L["rough"])
    top = D["crossbarTopM"]
    r = D["postDiameterM"] / 2
    bar_z = top - r
    half = D["crossbarM"] / 2
    tube(f"crossbar {end}", [(x, -half, bar_z), (x, half, bar_z)], r, gold)
    for s in (-1, 1):
        tube(f"upright {end} {s}", [(x, s * half, bar_z), (x, s * half, top + D["uprightAboveBarM"])], r, gold)
        _ribbon(end, s, x, s * half, top + D["uprightAboveBarM"])
    stand_x = x + end * L["standBehindEndLineM"]
    neck_z = bar_z - L["neckBelowBarM"]
    path = [(stand_x, 0, 0)] + _bend((stand_x, 0, 0), (stand_x, 0, neck_z), (x, 0, neck_z), L["neckBendM"]) \
        + _bend((stand_x, 0, neck_z), (x, 0, neck_z), (x, 0, bar_z), L["neckBelowBarM"] * 0.9) + [(x, 0, bar_z)]
    tube(f"gooseneck {end}", path, L["standDiameterM"] / 2, gold)
    P = L["pad"]
    tube(f"post pad {end}", [(stand_x, 0, 0), (stand_x, 0, P["heightM"])], P["diameterM"] / 2,
         _solid(f"post pad {end}", P["color"], P["rough"]))


def _ribbon(end, s, x, y, z):
    D, R = DIMENSIONS, LOOK["goalpost"]["ribbon"]
    w, length = D["ribbonM"]
    o = mesh.box(f"ribbon {end} {s}", (0, 0, -length / 2), (0.004, w, length), _solid("ribbon", R["color"], R["rough"]))
    o.location = (x, y, z)
    o.rotation_euler = (0.0, math.radians(R["tiltDeg"]) * end, 0.0)
    return o


# ---- stadium ----

def _stadium_profile(r0):
    """(distance out from the wall's foot, height, material of the face that ends here) up through
    the padded wall, two decks of seat rows with a band of suites between, and the roof's edge."""
    S = LOOK["stadium"]
    prof = [(r0, 0.0, None), (r0, S["wallM"], "padding"), (r0 + S["gapM"], S["wallM"], "stands")]
    for i, deck in enumerate(S["decks"]):
        if i:
            d, h, _ = prof[-1]
            prof += [(d, h + S["suiteM"], "suites"), (d + S["suiteDepthM"], h + S["suiteM"], "stands")]
        for _ in range(deck["rows"]):
            d, h, _ = prof[-1]
            prof += [(d, h + deck["riseM"], SEATS), (d + deck["depthM"], h + deck["riseM"], SEATS)]
    d, h, _ = prof[-1]
    return prof + [(d + S["roofSetbackM"], h + S["roofClearM"], "stands"),
                   (d + S["roofSetbackM"], h + S["roofClearM"] + S["roofM"], "lamps"),
                   (d + S["roofSetbackM"] + S["roofDepthM"], h + S["roofClearM"] + S["roofM"], "stands")]


def _bowl_path():
    """Points (core, outward normal) round a rounded rectangle: the wall's foot is core + normal * (corner
    radius + distance out)."""
    D, S = DIMENSIONS, LOOK["stadium"]
    hx = D["halfLengthM"] + D["borderM"] + S["endClearM"] - S["cornerM"]
    hy = D["halfWidthM"] + D["borderM"] + S["sideClearM"] - S["cornerM"]
    pts = []
    for cx, cy, a0 in ((hx, hy, 0), (-hx, hy, 90), (-hx, -hy, 180), (hx, -hy, 270)):
        for j in range(S["cornerSegments"] + 1):
            a = math.radians(a0 + 90 * j / S["cornerSegments"])
            pts.append(((cx, cy), (math.cos(a), math.sin(a))))
    return pts + [pts[0]]


def _stadium():
    """A full bowl of seats round the whole field: padded wall, decks, lit suites and a roof edge
    lined with floodlights."""
    S = LOOK["stadium"]
    mats = {"padding": materials.plain("padding", "padding"), "stands": materials.stands(), SEATS: materials.stands(),
            "suites": materials.plain("glass", "glass"), "lamps": materials.lamps()}
    prof = _stadium_profile(S["cornerM"])
    keys = sorted({k for _, _, k in prof[1:]})
    path = _bowl_path()
    verts = [(cx + nx * d, cy + ny * d, h) for (cx, cy), (nx, ny) in path for d, h, _ in prof]
    crowd.fill([([(cx + nx * d, cy + ny * d) for (cx, cy), (nx, ny) in path], h) for d, h in crowd.treads(prof, SEATS)])
    n = len(prof)
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
             for j in range(len(path) - 1) for i in range(n - 1)]
    o = mesh.mesh_object("stadium", verts, faces, mats[keys[0]], smooth=False)
    for k in keys[1:]:
        o.data.materials.append(mats[k])
    seg_mat = [keys.index(prof[i + 1][2]) for i in range(n - 1)]
    for f, p in enumerate(o.data.polygons):
        p.material_index = seg_mat[f % (n - 1)]


def _dome():
    """A shallow roof from the bowl's rim to a crown over midfield: light translucent panels
    between dark ribs that run out from the crown and round in rings."""
    S, R = LOOK["stadium"], LOOK["dome"]
    d, eave, _ = _stadium_profile(S["cornerM"])[-1]
    path = _bowl_path()
    verts = []
    for i in range(R["rings"] + 1):
        k = i / R["rings"]                                   # 0 at the rim, 1 at the crown
        for (cx, cy), (nx, ny) in path:
            out = (1 - k) * d
            verts.append(((cx + nx * out) * (1 - k), (cy + ny * out) * (1 - k), eave + R["riseM"] * (1 - (1 - k) ** 2)))
    n = len(path)
    faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
             for i in range(R["rings"]) for j in range(n - 1)]
    mesh.mesh_object("dome", verts, faces, _roof(), smooth=True)


def _roof():
    """Roof panels between ribs: bands of rib colour every ribM across both directions."""
    R = LOOK["dome"]

    def build(g):
        ribs = [g.node("ShaderNodeTexWave", {"Vector": g.coords(), "Scale": 1.0 / R["ribM"]},
                       wave_type="BANDS", bands_direction=axis) for axis in ("X", "Y")]
        lines = g.math("MAXIMUM", (g.math("GREATER_THAN", (ribs[0], "Factor"), R["ribShare"]), 0),
                       (g.math("GREATER_THAN", (ribs[1], "Factor"), R["ribShare"]), 0))
        col = g.mix((lines, 0), R["panel"] + (1,), R["rib"] + (1,))
        return g.principled(Base_Color=col, Roughness=R["rough"], Emission_Color=col,
                            Emission_Strength=R["glow"])

    return material("roof", build)


# ---- ball ----

def profile_power(length, long_circ, short_circ, samples=4001):
    """The exponent p of the ball's outline r(z) = R (1 - (2z/length)^2)^p that gives the rule's long
    circumference, R coming from the short one."""
    a, R = length / 2, short_circ / (2 * math.pi)
    z = np.linspace(-a, a, samples)

    def around(p):
        r = R * np.clip(1 - (z / a) ** 2, 0, 1) ** p
        return 2 * np.sum(np.hypot(np.diff(z), np.diff(r)))

    lo, hi = 0.2, 2.0                              # a fuller outline (smaller p) is longer round
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if around(mid) > long_circ else (lo, mid)
    return (lo + hi) / 2


def _ball_mesh(mat):
    """The leather: a lathe round the long axis (Z), with a 'seam' attribute: metres from the nearest
    of the panel seams that run tip to tip."""
    D, L = DIMENSIONS, LOOK["ball"]
    a, R = D["ballLengthM"] / 2, D["ballShortCircM"] / (2 * math.pi)
    p = profile_power(D["ballLengthM"], D["ballLongCircM"], D["ballShortCircM"])
    rings, seg = L["rings"], L["segments"]
    zs = -a * np.cos(np.linspace(0, math.pi, rings + 1))[1:-1]      # denser near the tips
    verts, seam = [(0, 0, -a)], [0.0]
    pitch = 2 * math.pi / L["panels"]
    for z in zs:
        r = R * max(0.0, 1 - (z / a) ** 2) ** p
        for j in range(seg):
            phi = 2 * math.pi * j / seg
            verts.append((r * math.cos(phi), r * math.sin(phi), z))
            off = (phi - math.radians(L["laceSeamDeg"])) % pitch
            seam.append(r * min(off, pitch - off))
    verts.append((0, 0, a))
    seam.append(0.0)
    top = len(verts) - 1
    faces = [(0, 1 + (j + 1) % seg, 1 + j) for j in range(seg)]
    for i in range(len(zs) - 1):
        o, n = 1 + i * seg, 1 + (i + 1) * seg
        faces += [(o + j, o + (j + 1) % seg, n + (j + 1) % seg, n + j) for j in range(seg)]
    last = 1 + (len(zs) - 1) * seg
    faces += [(last + j, last + (j + 1) % seg, top) for j in range(seg)]
    m = bpy.data.meshes.new("football")
    m.from_pydata(verts, [], faces)
    m.attributes.new("seam", "FLOAT", "POINT").data.foreach_set("value", np.array(seam, np.float32))
    for poly in m.polygons:
        poly.use_smooth = True
    m.materials.append(mat)
    return m, p


def _laces(p, mat):
    """The lace row over one seam: a spine along the seam and short cross laces over it."""
    D, L = DIMENSIONS, LOOK["ball"]
    a, R = D["ballLengthM"] / 2, D["ballShortCircM"] / (2 * math.pi)
    phi = math.radians(L["laceSeamDeg"])

    def surface(z, across):
        r = R * max(0.0, 1 - (z / a) ** 2) ** p + L["laceLiftM"]
        ang = phi + across / r
        return (r * math.cos(ang), r * math.sin(ang), z)

    curve = bpy.data.curves.new("laces", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = L["laceWidthM"] / 2
    curve.bevel_resolution = 2
    half = L["laceSpanM"] / 2
    spine = curve.splines.new("POLY")
    spine.points.add(15)
    for k, pt in enumerate(spine.points):
        pt.co = (*surface(-half * 1.15 + 2.3 * half * k / 15, 0.0), 1.0)
    for i in range(L["laces"]):
        z = -half + 2 * half * i / (L["laces"] - 1)
        s = curve.splines.new("POLY")
        s.points.add(4)
        for k, pt in enumerate(s.points):
            pt.co = (*surface(z, (k / 4 - 0.5) * L["laceLengthM"]), 1.0)
    curve.materials.append(mat)
    return curve


def ball(name="football"):
    """A regulation ball, origin at its centre, long axis along Z, laces on its +X side."""
    L = LOOK["ball"]
    data, p = _ball_mesh(materials.leather(**L["leather"]))
    b = mesh.link(bpy.data.objects.new(name, data))
    laces = mesh.link(bpy.data.objects.new(f"{name} laces", _laces(p, _solid("lace", L["lace"]["color"], L["lace"]["rough"]))))
    laces.parent = b
    return b


# ---- the players ----

class Player:
    """A faceless football player who stands, runs and handles the ball; directions are (x, y)."""

    def __init__(self, name, height, kit=None, accent=None, person=None, outfit=None):
        self.fig = Figure(name, height, kit, outfit=outfit or OUTFIT, accent=accent, person=person)
        dress(self.fig)

    def stand(self, xy, direction, pose):
        self.fig.place((*xy[:2], 0.0), facing_deg(direction))
        self.fig.pose(pose)
        self.fig.plant()

    def run(self, xy, direction, metres, tucked=0.0, amount=1.0, still=POSES["stance"]):
        """Running, metres into his run (so his feet match the ground he covers); tucked: how far the
        ball is put away in his left arm; amount: 0 standing still .. 1 at a sprint."""
        body = poses.mix(still, poses.sprint(metres / poses.STRIDE_M), amount)
        self.stand(xy, direction, poses.onto(body, POSES["tuck"], tucked))

    def throw(self, xy, direction, k):
        """His throw at k (THROW), both hands where its keys put them."""
        a, b, w = poses.between(THROW["keys"], k, "k")
        self.stand(xy, direction, {**poses.mix(a["body"], b["body"], w), "fingers_r": THROW["grip"]})
        frame, scale = self.fig.root.matrix_basis, self.fig.h / THROW["heightM"]
        for side, pole in THROW["poles"].items():
            hand = lerp3(a["hands"][side], b["hands"][side], w)
            self.fig.reach(side, frame @ (Vector(hand) * scale), frame.to_3x3() @ Vector(pole))

    def tucked_ball(self):
        """Where a ball tucked in his left arm is, and the direction of its long axis."""
        elbow, wrist = (Vector(self.fig.position(j)) for j in ("elbow_l", "wrist_l"))
        return elbow.lerp(wrist, BALL["tuckAt"]) + Vector((0.0, 0.0, BALL["tuckOut"])), wrist - elbow

    def held_ball(self):
        """Where a ball in his right hand is, and the direction of its long axis (across his fingers)."""
        elbow, wrist, tip = (Vector(p) for p in (self.fig.position("elbow_r"), self.fig.position("wrist_r"),
                                                 self.fig.fingertip("_r")))
        return wrist.lerp(tip, BALL["palmAt"]), (tip - wrist).cross(wrist - elbow)

    def targets(self):
        return self.fig.targets()


def holder(kit, height, spot, tip, direction, person=None, outfit=None):
    """The man who holds the ball for a place kick, facing the direction (x, y) of the kick: he kneels
    beside it, then his arm reaches until his fingertip (not his wrist) lands on its top tip."""
    H = HOLDER
    fig = Figure("holder", height, kit, facing_deg=facing_deg(direction), outfit=outfit or OUTFIT, person=person)
    dress(fig)
    turn = fig.root.matrix_basis.to_3x3()
    fig.place(Vector((spot[0], spot[1], 0.0)) - turn @ Vector((H["sideM"], -H["backM"], 0.0)))
    fig.pose(POSES["kneel"])
    fig.plant()
    wrist, pole = Vector(tip), turn @ Vector(H["elbowPole"])
    for _ in range(H["tries"]):
        fig.reach("_l", wrist, pole)
        wrist += Vector(tip) - Vector(fig.fingertip("_l"))
    return fig


class Kicker:
    """A man who kicks the ball off a tee (or out of a holder's hand) toward -X at second `hit` of the scene's own clock."""

    def __init__(self, kit, tee, hit, height=1.85, man=None):
        """man: a Player already made, to kick it instead of a new one."""
        self.man, self.tee, self.hit = man or Player("kicker", height, kit), tee, hit

    def update(self, tau):
        K, P, s, way = KICK, POSES, tau - self.hit, (-1.0, 0.0)
        plant = (self.tee[0] + K["behindM"], self.tee[1] - K["sideM"])
        run = K["runUpM"] * progress(s, -K["runUpS"] - K["swingS"], -K["swingS"])
        if s < -K["swingS"]:
            self.man.run((plant[0] + K["runUpM"] - run, plant[1]), way, run, amount=min(1.0, run / K["gatherM"]))
        elif s < 0:
            self.man.stand(plant, way, poses.mix(P["plant"], P["contact"], ease(progress(s, -K["swingS"], 0.0))))
        else:
            self.man.stand(plant, way, poses.mix(P["contact"], P["follow"], ease(progress(s, 0.0, K["followS"]))))


def point_ball(ball, at, axis, spin=0.0):
    """Put the ball at a point with its long axis along a direction, turned about it by spin (radians)."""
    ball.location = at
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(Vector(axis)) @ Quaternion((0.0, 0.0, 1.0), spin)
    ball.rotation_euler = turn.to_euler("XYZ")
