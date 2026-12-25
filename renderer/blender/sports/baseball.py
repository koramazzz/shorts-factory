"""Baseball kit: the infield (mound, home circle, bases, the skinned dirt and its grass) at true
scale, a full stadium behind the plate, and a regulation ball with its seam groove and red double stitching.

Coordinates: metres, Z up, the tip of home plate at the origin, the pitcher's mound toward +Y
(fair territory is +Y, the backstop is -Y). Sizes are MLB's Official Baseball Rules (rule 2.01 and
appendix 2.01: 60 ft 6 in rubber to plate, 90 ft between bases, 18 in bases, the infield's grass line
95 ft from the rubber, 18 ft mound circle 10 in high, 13 ft home circle, 17 in
plate, 4 x 6 ft batter's boxes 6 in from the plate, 3 in chalk lines, 60 ft backstop; rule 3.01:
the ball's 9 to 9 1/4 in circumference, 108 double stitches; rule 3.02: a round wooden bat at most
2.61 in thick and 42 in long, made as a common 34 in, 2.5 in barrel, about 15/16 in handle)."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from lib import crowd, draw, gear, materials, mesh, poses
from lib.figure import Figure, body
from lib.motion import Flight, lerp, lerp3
from lib.nodes import material
from lib.timing import progress

DIMENSIONS = {
    "rubberToPlateM": 18.44, "moundDiameterM": 5.49, "moundHeightM": 0.254, "rubberBehindMoundCenterM": 0.457,
    "moundPlateauM": 1.52, "rubberM": (0.61, 0.15), "plateWidthM": 0.432, "homeCircleRadiusM": 3.96,
    "boxM": (1.22, 1.83), "boxGapM": 0.152, "chalkM": 0.076, "backstopBehindPlateM": 18.3, "ballDiameterM": 0.074,
    "batLengthM": 0.864, "batBarrelM": 0.0635, "basePathM": 27.43, "baseM": 0.457, "dirtRadiusM": 28.96,
}

SEATS = "seats"                       # the profile steps people sit on
LOOK = {
    "groundM": 400.0,
    "lift": {"dirt": 0.0015, "infield": 0.003, "clay": 0.004, "chalk": 0.007, "foul": 0.006},
    # the dirt runs this far outside the foul lines and the infield grass starts this far inside the
    # base paths; the dirt's round edge is cut into this many pieces
    "pathOutM": 0.9, "pathInM": 1.0, "dirtSegments": 72, "baseThickM": 0.09,
    "moundRings": 60, "moundSegments": 160, "homeSegments": 160,
    "foulLineM": 120.0, "foulStartM": 1.65,
    "plateThickM": 0.02, "rubberThickM": 0.03,
    "stadium": {"wallM": 2.6, "gapM": 3.0, "arcDeg": 160, "segments": 120,
                "decks": [{"rows": 10, "depthM": 0.85, "riseM": 0.40}, {"rows": 8, "depthM": 0.85, "riseM": 0.55}],
                "suiteM": 3.2, "suiteDepthM": 4.0,
                "roofSetbackM": 2.0, "roofClearM": 3.5, "roofM": 1.4, "roofDepthM": 14.0},
    "outfield": {"wallM": 108.0, "heightM": 2.6, "gapM": 1.5, "rows": 22, "depthM": 0.85, "riseM": 0.42, "arcDeg": 92,
                 "segments": 72},
    "ball": {"subdiv": 6, "waist": 0.36, "seamSamples": 4000, "stitches": 108, "stitchHalfWidthM": 0.0034,
             "stitchRunM": 0.0016, "threadM": 0.00055, "liftM": 0.00025},
    # the bat's turned profile: (fraction of its length from the knob, fraction of the barrel's
    # diameter: handle 0.38, knob 0.57); its wood: pale ash with darker grain lines along the bat, under clear lacquer
    "bat": {"profile": [(0.0, 0.0), (0.0, 0.50), (0.015, 0.57), (0.03, 0.44), (0.05, 0.38), (0.30, 0.39),
                        (0.45, 0.50), (0.60, 0.80), (0.70, 0.97), (0.95, 1.0), (0.985, 0.92), (1.0, 0.0)],
            "segments": 48, "wood": (0.55, 0.38, 0.20), "grain": (0.33, 0.20, 0.09), "grainScale": 90.0,
            "grainWarp": 4.0, "rough": 0.28},
}

# a wool uniform of the 1950s: a jersey and pants that hang loose, creased, the pants down to the calf
FLANNEL = {
    "jersey": {"from": 0.546, "sleeve": 0.50, "collarDrop": 0.006, "offset": 0.0180, "smooth": 200, "gap": 0.0050,
               "folds": (0.0085, 19.0), "solid": 0.0020, "loose": {"from": 0.555, "to": 0.76, "extra": 0.034}},
    "pants": {"top": 0.560, "hem": 0.215, "offset": 0.0300, "smooth": 90, "gap": 0.0070, "folds": (0.0110, 15.0), "solid": 0.0020},
}
BELT = {"from": 0.534, "to": 0.560, "offset": 0.0600, "smooth": 120, "gap": 0.005, "solid": 0.0030}

# the players' gear round the figure (metres round its skull and hand; pads as fractions of height)
GEAR = {
    "batHelmet": {"pad": (0.017, 0.019, 0.016), "cut": [(0, 0.012), (40, 0.008), (62, -0.045), (90, -0.085),
                                                         (125, -0.075), (180, -0.06)],
                  "brim": [(0, 0.075), (45, 0.055), (70, 0.0)], "rows": 24, "segments": 64, "thickM": 0.007},
    # a wool cap, sized for a man of capForM; it goes over his hair
    "cap": {"pad": (0.013, 0.014, 0.010), "cut": [(0, 0.030), (60, 0.026), (100, 0.012), (180, -0.012)],
            "brim": [(0, 0.078), (30, 0.066), (58, 0.004), (180, 0.002)], "rows": 24, "segments": 64, "thickM": 0.004, "full": 0.80},
    "capForM": 1.85, "capHairM": 0.034,                  # hair shows up to here above the eyes
    "capSeams": {"count": 6, "radiusM": 0.0011, "buttonM": 0.0075},
    "catHelmet": {"pad": (0.02, 0.022, 0.018), "cut": [(0, 0.055), (55, 0.045), (75, -0.10), (180, -0.11)],
                  "brim": [(0, 0.0)], "rows": 24, "segments": 64, "thickM": 0.007},
    "cage": {"gap": 0.04, "side": 0.01, "barsZ": (-0.115, -0.08, -0.045, -0.01, 0.025),
             "barsDeg": (-50, -28, -9, 9, 28, 50), "spanDeg": 64, "spanZ": (-0.125, 0.04), "wire": 0.0048},
    "chest": {"offset": 0.0243, "smooth": 30, "gap": 0.0162, "solid": 0.0065, "halfWidth": (0.070, 0.092),
              "from": 0.551, "belowNeck": 0.011, "front": -0.15},
    "shins": {"offset": 0.0162, "smooth": 30, "gap": 0.0108, "solid": 0.0043, "from": 0.07, "to": 0.33, "front": -0.15},
    "mitt": {"size": (0.29, 0.31, 0.14), "along": 0.07, "out": 0.04, "rim": 0.011},
    "glove": {"size": (0.21, 0.27, 0.08), "along": 0.08, "out": 0.03, "rim": 0.008},
}

# poses for the figure (see lib/skeleton.py: joint angles in degrees; positions in metres in the
# player's own frame, facing -Y with his left at +X)
POSES = {
    "pitch": {
        # the delivery: k 0 set, 1 release, then the finish; stride is how far the body has moved
        # toward the plate, as a share of the stride at release (the scene sets that stride);
        # drop lowers him (m); hands are wrist targets in his own frame
        "keys": [
            {"k": 0.0, "stride": 0.0, "drop": 0.0, "body": {"head": (5, 0, 0)},
             "hands": {"_r": (-0.06, -0.27, 1.22), "_l": (0.06, -0.27, 1.22)}},
            {"k": 0.45, "stride": 0.05, "drop": 0.0, "body": {"hip_l": (-80, 0, 0), "knee_l": (95, 0, 0), "waist": (0, 0, -25)},
             "hands": {"_r": (-0.04, -0.22, 1.30), "_l": (0.08, -0.22, 1.30)}},
            {"k": 0.75, "stride": 0.65, "drop": 0.08, "body": {"hip_l": (-50, 0, 0), "knee_l": (45, 0, 0), "hip_r": (25, 0, 0),
                                                         "knee_r": (30, 0, 0), "waist": (5, 0, -30)},
             "hands": {"_r": (-0.55, 0.35, 1.50), "_l": (0.45, -0.40, 1.35)}},
            {"k": 1.0, "stride": 1.0, "drop": 0.14, "body": {"hip_l": (-45, 0, 0), "knee_l": (35, 0, 0), "hip_r": (45, 0, 0),
                                                          "knee_r": (45, 0, 0), "waist": (30, 0, 15)},
             "hands": {"_r": (-0.28, -0.75, 1.55), "_l": (0.25, -0.15, 1.05)}},
            {"k": 1.4, "stride": 1.12, "drop": 0.22, "body": {"hip_l": (-50, 0, 0), "knee_l": (55, 0, 0), "hip_r": (55, 0, 0),
                                                          "knee_r": (75, 0, 0), "waist": (45, 0, 35)},
             "hands": {"_r": (0.35, -0.55, 0.70), "_l": (0.30, 0.0, 1.00)}},
        ],
        "poles": {"_r": (-1.0, 0.3, -0.4), "_l": (1.0, 0.0, -0.6)},
        "grip": (45, 30, 0),                # the throwing hand's fingers round the ball
    },
    "swing": {
        "legs": {"hip_l": (-12, -10, 0), "knee_l": (22, 0, 0), "hip_r": (-18, 10, 0), "knee_r": (30, 0, 0)},
        "grip": (75, 45, 0),                  # finger curl and thumb round the handle
        # the swing, s 0..1 (s "contact" is where the bat crosses the plate, its hands and direction
        # set by the scene): hands in the batter's frame (the pitcher is at +X), the bat's direction
        # from the hands, the turn, the lean over the plate and how far he sinks into his legs
        "keys": [
            {"s": 0.0, "hands": (-0.17, -0.12, 1.36), "dir": (-0.30, 0.45, 0.84), "waist": -10, "hips": 0, "lean": 15, "sink": 8},
            {"s": 0.5, "hands": (-0.02, -0.32, 1.12), "dir": (-0.80, -0.45, 0.25), "waist": 30, "hips": 20, "lean": 20, "sink": 14},
            {"s": 0.75, "hands": None, "dir": None, "waist": 70, "hips": 45, "lean": 28, "sink": 20},
            {"s": 1.0, "hands": (0.25, -0.05, 1.35), "dir": (0.55, 0.60, 0.50), "waist": 110, "hips": 60, "lean": 12, "sink": 10},
        ],
        "contact": 0.75,
        "grips": {"_l": 0.05, "_r": 0.14},    # each hand's place along the bat from the knob (m)
        "wristFromGripM": 0.07,
        "poles": {"_l": (0.3, 0.0, -1.0), "_r": (-0.5, -0.5, -1.0)},
        "headTurn": 75,                       # degrees the head turns to watch the pitcher
    },
    # a runner's lead: low, his weight even, facing the next base
    "lead": {"hip_l": (-55, -14, 0), "knee_l": (68, 0, 0), "ankle_l": (-16, 0, 0), "hip_r": (-55, 14, 0), "knee_r": (68, 0, 0),
             "ankle_r": (-16, 0, 0), "waist": (32, 0, 0), "neck": (-22, 0, 0), "shoulder_l": (-25, -18, 0), "elbow_l": (-35, 0, 0),
             "shoulder_r": (-25, 18, 0), "elbow_r": (-35, 0, 0)},
    # the catcher's crouch, on his heels with his knees wide, a fist for the free hand
    "catcher": {"hip_l": (-100, -25, 0), "knee_l": (125, 0, 0), "hip_r": (-100, 25, 0), "knee_r": (125, 0, 0),
                "ankle_l": (-25, 0, 0), "ankle_r": (-25, 0, 0), "waist": (25, 0, 0), "head": (-15, 0, 0),
                "fingers_r": (80, 50, 0)},
}


# where the players stand and how they meet the ball (metres on the field; seconds are real ones)
PLAYERS = {
    "pitcher": {"height": 1.88, "finishS": 0.25},     # from release to the finish of his delivery
    "batter": {"height": 1.85, "at": (-0.98, 0.216, 0.004), "facingDeg": 90.0,   # right-handed, in the third-base box
               "sweetSpotM": 0.70,                     # from the knob to where the bat should meet the ball
               "contactDir": (0.10, -0.90, -0.42),     # the bat's direction as it crosses the plate
               "afterS": 0.06},                        # the follow-through after contact
    "catcher": {"height": 1.83, "at": (0.0, -1.05, 0.004),        # on the clay, behind the plate
                "mitt": (0.05, -0.45, 0.60), "free": (-0.30, -0.80, 0.55),      # world wrist targets
                "poles": {"_l": (1.0, 0.0, -0.5), "_r": (-1.0, 0.0, -0.5)}},
}


def dress(fig, role):
    """A figure's gear for its role: "batter" (batting helmet), "catcher" (helmet with face cage,
    chest protector, shin guards and the mitt on his left hand) or "pitcher" (a glove on his left)."""
    G, accent = GEAR, fig.mats["accent"]
    if role == "batter":
        gear.helmet(fig, "helmet", G["batHelmet"], accent)
    elif role == "catcher":
        _, centre, radii = gear.helmet(fig, "helmet", G["catHelmet"], accent)
        gear.cage(fig, "cage", centre, radii, G["cage"], accent)
        fig.shell("chest protector", _chest(), G["chest"], accent)
        fig.shell("shin guards", _shins(), G["shins"], accent)
        gear.mitt(fig, "_l", G["mitt"], accent)
    elif role == "pitcher":
        gear.mitt(fig, "_l", G["glove"], accent)
    else:
        raise KeyError(f"no baseball role {role!r}")


def cap(fig, mat, name="cap", turn=1.0):
    """A wool cap on his head, scaled to him; turn -1: back to front, as a catcher wears it under his mask."""
    k, spec = fig.h / GEAR["capForM"], GEAR["cap"]
    size = {"pad": tuple(k * p for p in spec["pad"]), "thickM": k * spec["thickM"],
            "cut": sorted((a if turn > 0 else 180 - a, k * z) for a, z in spec["cut"]),
            "brim": sorted((a if turn > 0 else 180 - a, k * out) for a, out in spec["brim"])}
    if fig.person and "hair" in fig.person.parts:
        _under_cap(fig.person.parts["hair"].data, fig.skull()[0][2] + k * GEAR["capHairM"])
    shell, centre, radii = gear.helmet(fig, name, {**spec, **size}, mat)
    _seams(fig, centre, radii, spec["full"], k, mat)
    return shell


def _seams(fig, centre, radii, full, k, mat):
    """The six panels of a cap, sewn together up to its button."""
    S = GEAR["capSeams"]
    for i in range(S["count"]):
        a = 2 * math.pi * (i + 0.5) / S["count"]
        curve = [(math.cos(e) ** full, math.sin(e) ** full) for e in (math.radians(d) for d in range(24, 90, 3))]
        points = [(centre[0] + math.sin(a) * radii[0] * r, centre[1] - math.cos(a) * radii[1] * r, centre[2] + radii[2] * z) for r, z in curve]
        fig.hang(draw.tube(f"{fig.name} seam {i}", points, k * S["radiusM"], mat), "head")
    button = draw.sphere(f"{fig.name} button", k * S["buttonM"], mat, 8, 12)
    button.location, button.scale = (centre[0], centre[1], centre[2] + radii[2]), (1.0, 1.0, 0.5)
    fig.hang(button, "head")


def _under_cap(hair, top):
    """Cut away the hair a cap would press flat: everything above top."""
    bm = bmesh.new(); bm.from_mesh(hair)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > top], context="VERTS")
    bm.to_mesh(hair); bm.free()


def belt(fig, mat):
    """The belt between a flannel jersey and its pants."""
    d = body(); z = d["verts"][:, 2]
    return fig.shell("belt", d["regions"]["torso"] & (z > BELT["from"]) & (z < BELT["to"]), BELT, mat)


def _chest():
    """The body under a catcher's chest protector: the front of the torso from the belt to below
    the neck, narrowing toward the belt."""
    C, d = GEAR["chest"], body()
    v, z = d["verts"], d["verts"][:, 2]
    lo, hi = C["from"], d["bone_head"][d["bone_names"].index("neck01")][2] - C["belowNeck"]
    k = np.clip((z - lo) / (hi - lo), 0.0, 1.0)
    w0, w1 = C["halfWidth"]
    half = w0 + (w1 - w0) * np.sqrt(k) * (1 - 0.6 * k ** 6)
    return d["regions"]["torso"] & (d["normals"][:, 1] < C["front"]) & (z > lo) & (z < hi) & (np.abs(v[:, 0]) < half)


def _shins():
    C, d = GEAR["shins"], body()
    z = d["verts"][:, 2]
    return d["regions"]["leg"] & (d["normals"][:, 1] < C["front"]) & (z > C["from"]) & (z < C["to"])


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
    _infield(mats)
    _chalk(mats["chalk"])
    _stadium(mats)


def base_at(n):
    """The middle of a base on the ground: 1 first (+X side), 2 second, 3 third."""
    half = DIMENSIONS["basePathM"] / math.sqrt(2)
    return {1: (half, half), 2: (0.0, 2 * half), 3: (-half, half)}[n]


def _infield(mats):
    """The skinned dirt from foul line to foul line, the grass square inside it, and the bases."""
    D, L = DIMENSIONS, LOOK
    centre, out = D["rubberToPlateM"], L["pathOutM"] * math.sqrt(2)
    # the arc round the rubber, from where it meets the first-base side's edge (x = y + out) to the third-base side's
    ends = []
    for side in (1, -1):
        b = -out - centre                                # the edge y = side * x - out, met by x^2 + (y - centre)^2 = r^2
        x = (-b + math.sqrt(2 * D["dirtRadiusM"] ** 2 - b * b)) / 2
        ends.append(math.atan2(x - out - centre, side * x))
    n, (a0, a1) = L["dirtSegments"], ends
    arc = [(D["dirtRadiusM"] * math.cos(a), centre + D["dirtRadiusM"] * math.sin(a)) for a in
           (a0 + (a1 - a0) * i / n for i in range(n + 1))]
    rim = [(0.0, -out), *arc]
    mesh.mesh_object("dirt", [(x, y, L["lift"]["dirt"]) for x, y in rim], [tuple(range(len(rim)))], mats["clay"], smooth=False)
    inset, side = L["pathInM"] * math.sqrt(2), D["basePathM"] / math.sqrt(2)
    square = [(0.0, inset), (side - inset, side), (0.0, 2 * side - inset), (inset - side, side)]
    mesh.mesh_object("infield grass", [(x, y, L["lift"]["infield"]) for x, y in square], [(0, 1, 2, 3)], mats["grass"], smooth=False)
    for i in (1, 2, 3):
        x, y = base_at(i)
        bag = mesh.box(f"base {i}", (0.0, 0.0, 0.0), (D["baseM"], D["baseM"], L["baseThickM"]), mats["rubber"])
        bag.location, bag.rotation_euler = (x, y, L["baseThickM"] / 2), (0.0, 0.0, math.pi / 4)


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
            prof += [(d, h + deck["riseM"], SEATS), (d + deck["depthM"], h + deck["riseM"], SEATS)]
    d, h, _ = prof[-1]
    return prof + [(d + S["roofSetbackM"], h + S["roofClearM"], "stands"),
                   (d + S["roofSetbackM"], h + S["roofClearM"] + S["roofM"], "lamps"),
                   (d + S["roofSetbackM"] + S["roofDepthM"], h + S["roofClearM"] + S["roofM"], "stands")]


def _tiers(name, prof, angles, mats):
    """A stands profile swept round the plate through angles (0: straight behind it), its seats full."""
    mats = {**mats, SEATS: mats["stands"]}
    keys = sorted({k for _, _, k in prof[1:]})
    verts = [(r * math.sin(a), -r * math.cos(a), y) for a in angles for r, y, _ in prof]
    crowd.fill([([(r * math.sin(a), -r * math.cos(a)) for a in angles], h) for r, h in crowd.treads(prof, SEATS)])
    n = len(prof)
    faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1)
             for j in range(len(angles) - 1) for i in range(n - 1)]
    o = mesh.mesh_object(name, verts, faces, mats[keys[0]], smooth=False)
    for k in keys[1:]:
        o.data.materials.append(mats[k])
    seg_mat = [keys.index(prof[i + 1][2]) for i in range(n - 1)]
    for f, p in enumerate(o.data.polygons):
        p.material_index = seg_mat[f % (n - 1)]


def _angles(middle_deg, arc_deg, segments):
    return [math.radians(middle_deg - arc_deg / 2 + arc_deg * j / segments) for j in range(segments + 1)]


def _stadium(mats):
    """A full stadium on an arc behind the plate: padded backstop wall, seat decks, lit suites
    and a roof edge lined with floodlights."""
    S = LOOK["stadium"]
    _tiers("stadium", _stadium_profile(DIMENSIONS["backstopBehindPlateM"]), _angles(0.0, S["arcDeg"], S["segments"]), mats)


def outfield_stands():
    """The outfield wall from foul pole to foul pole and one bank of seats behind it."""
    S = LOOK["outfield"]
    prof = [(S["wallM"], 0.0, None), (S["wallM"], S["heightM"], "padding"), (S["wallM"] + S["gapM"], S["heightM"], "stands")]
    for _ in range(S["rows"]):
        d, h, _ = prof[-1]
        prof += [(d, h + S["riseM"], SEATS), (d + S["depthM"], h + S["riseM"], SEATS)]
    mats = {"padding": materials.plain("outfield wall", "padding"), "stands": materials.stands()}
    _tiers("outfield stands", prof, _angles(180.0, S["arcDeg"], S["segments"]), mats)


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


def bat(mat=None):
    """A bat lying along +Z from its knob end, the origin (held at its handle): wood, or mat (a
    figure's accent, so the gear matches)."""
    D, B = DIMENSIONS, LOOK["bat"]
    profile = [(f * D["batLengthM"], k * D["batBarrelM"] / 2) for f, k in B["profile"]]
    return mesh.lathe("bat", profile, B["segments"], mat or _wood())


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


# ---- the players ----

class Pitcher:
    """The faceless pitcher on the rubber; pose(k) sets his delivery, k 0 set, 1 release, FINISH."""

    def __init__(self, release_y, kit=None, fig=None):
        """release_y: where along the field (m from the plate) his hand lets the ball go; fig: a figure already dressed."""
        self.fig = fig or Figure("pitcher", height=PLAYERS["pitcher"]["height"], kit=kit)
        if fig is None:
            dress(self.fig, "pitcher")
        self.home = Vector(rubber_front())
        self.stride = 0.0
        self.pose(1.0)
        self.stride = self.hand()[1] - release_y

    def pose(self, k):
        P = POSES["pitch"]
        a, b, w = poses.between(P["keys"], k, "k")
        fwd, drop = self.stride * lerp(a["stride"], b["stride"], w), lerp(a["drop"], b["drop"], w)
        self.fig.place(self.home + Vector((0.0, -fwd, -drop)))
        self.fig.pose({**poses.mix(a["body"], b["body"], w), "fingers_r": P["grip"]})
        root = self.fig.root.matrix_basis
        for side in ("_r", "_l"):
            target = root @ Vector(lerp3(a["hands"][side], b["hands"][side], w))
            self.fig.reach(side, target, P["poles"][side])

    def pose_at(self, tau, windup_s):
        """Pose him tau real seconds after he let the ball go (before it: his wind-up)."""
        finish = POSES["pitch"]["keys"][-1]["k"]
        if tau < 0:
            self.pose(max(0.0, 1.0 + tau / windup_s))
        else:
            self.pose(lerp(1.0, finish, min(1.0, tau / PLAYERS["pitcher"]["finishS"])))

    def hand(self):
        return self.fig.position("wrist_r")


class Hitter:
    """A right-handed batter of any height with his bat, standing or crouched, or carrying it."""
    # upright and as low as he can: his body, his hands (his own frame, facing -Y, for a man of 1.85 m) and the bat's direction
    STANCE = {
        "forM": 1.85,
        "up": {"body": {"hip_l": (-14, -10, 0), "knee_l": (26, 0, 0), "hip_r": (-14, 10, 0), "knee_r": (26, 0, 0), "waist": (12, 0, -8)},
               "hands": (-0.20, -0.20, 1.33), "bat": (-0.30, 0.42, 0.86)},
        "low": {"body": {"hip_l": (-102, -14, 0), "knee_l": (112, 0, 0), "hip_r": (-102, 14, 0), "knee_r": (112, 0, 0), "ankle_l": (-24, 0, 0),
                         "ankle_r": (-24, 0, 0), "waist": (48, 0, -8), "neck": (-22, 0, 0)},
                "hands": (-0.18, -0.52, 0.98), "bat": (-0.35, 0.40, 0.85)},
        "grip": (75, 45, 0), "grips": {"_l": 0.05, "_r": 0.14}, "wristFromGripM": 0.07,
        "poles": {"_l": (0.3, 0.0, -1.0), "_r": (-0.6, -0.4, -1.0)},
        "shoulder": {"hand": (-0.17, -0.27, 1.20), "bat": (-0.16, 0.62, 0.77)},        # one-handed on his right shoulder
    }

    def __init__(self, fig, mat=None):
        self.fig, self.k = fig, fig.h / self.STANCE["forM"]
        self.bat = bat(mat)
        self.bat.scale = [self.k] * 3

    def bat_up(self, xy, facing, crouch=0.0, head=72.0):
        """In his stance at xy, crouch 0 upright .. 1 as low as he can, his head turned (degrees) to the pitcher."""
        S = self.STANCE
        a, b = S["up"], S["low"]
        body_pose = poses.mix(a["body"], b["body"], crouch)
        neck = body_pose.get("neck", (0.0, 0.0, 0.0))
        self.fig.place((*xy, 0.0), facing)
        self.fig.pose({**body_pose, "neck": (neck[0], neck[1], neck[2] + 0.45 * head), "head": (0.0, 0.0, 0.55 * head), "fingers_l": S["grip"], "fingers_r": S["grip"]})
        self.fig.plant()
        turn, ground = self.fig.root.matrix_basis.to_3x3(), Vector((*xy, 0.0))
        along = (turn @ Vector(lerp3(a["bat"], b["bat"], crouch))).normalized()
        self._hold(ground + turn @ (self.k * Vector(lerp3(a["hands"], b["hands"], crouch))) - along * S["wristFromGripM"] * self.k, along, turn, S["grips"])

    def on_shoulder(self):
        """The bat on his right shoulder, one hand on it. Pose and place him first."""
        S = self.STANCE
        turn, ground = self.fig.root.matrix_basis.to_3x3(), Vector((*self.fig.root.location.xy, self.fig.root.location.z))
        along = (turn @ Vector(S["shoulder"]["bat"])).normalized()
        self._hold(ground + turn @ (self.k * Vector(S["shoulder"]["hand"])), along, turn, {"_r": S["grips"]["_l"]})

    def _hold(self, knob, along, turn, grips):
        S = self.STANCE
        self.bat.location = knob
        self.bat.rotation_euler = Vector((0, 0, 1)).rotation_difference(along).to_euler()
        for side, at in grips.items():
            grip = knob + along * at * self.k
            shoulder = Vector(self.fig.position(f"shoulder{side}"))
            self.fig.reach(side, grip + (shoulder - grip).normalized() * S["wristFromGripM"] * self.k, turn @ Vector(S["poles"][side]))

    def lay_bat(self, at, turn_deg):
        self.bat.location, self.bat.rotation_euler = at, (math.pi / 2, 0.0, math.radians(turn_deg))

    def targets(self):
        return [(self.bat, ("location", "rotation_euler"))]


class Batter:
    """A batter with his bat; pose(s) sets his swing, s 0 stance .. 1 finish. He is posed as a
    right-hander; a left-hander is his mirror image across the plate."""

    def __init__(self, aim, left_handed=False, kit=None):
        """aim: where (world) the bat's sweet spot crosses the plate: where he thinks the ball goes."""
        B = PLAYERS["batter"]
        aim = (-aim[0], *aim[1:]) if left_handed else aim
        self.fig = Figure("batter", height=B["height"], kit=kit, location=B["at"], facing_deg=B["facingDeg"])
        dress(self.fig, "batter")
        self.bat = bat(self.fig.mats["accent"])
        self.box = self.fig.root.matrix_basis.copy()        # his frame in the box (he sinks; it does not)
        d = Vector(B["contactDir"]).normalized()
        hands = self.box.inverted() @ Vector(aim) - d * (B["sweetSpotM"] - POSES["swing"]["wristFromGripM"])
        self.contact = {"hands": tuple(hands), "dir": tuple(d)}
        if left_handed:
            mirror = mesh.link(bpy.data.objects.new("mirror", None))
            mirror.scale = (-1.0, 1.0, 1.0)
            self.fig.root.parent = self.bat.parent = mirror

    def _key(self, k):
        return {**k, **({"hands": self.contact["hands"], "dir": self.contact["dir"]} if k["hands"] is None else {})}

    def pose(self, s):
        B = POSES["swing"]
        keys = [self._key(k) for k in B["keys"]]
        a, b, w = poses.between(keys, s, "s")
        waist, sink = lerp(a["waist"], b["waist"], w), lerp(a["sink"], b["sink"], w)
        legs = {j: (x - sink if j.startswith("hip") else x + 2 * sink, y, z) for j, (x, y, z) in B["legs"].items()}
        body = {**legs, "waist": (lerp(a["lean"], b["lean"], w), 0.0, waist),
                "hips": (0.0, 0.0, lerp(a["hips"], b["hips"], w)), "head": (0.0, 0.0, B["headTurn"] - waist),
                "fingers_l": B["grip"], "fingers_r": B["grip"]}
        self.fig.place(PLAYERS["batter"]["at"])
        self.fig.pose(body)
        self.fig.plant(PLAYERS["batter"]["at"][2])
        hands = Vector(lerp3(a["hands"], b["hands"], w))
        d = Vector(a["dir"]).normalized().slerp(Vector(b["dir"]).normalized(), w)
        turn = self.box.to_3x3()
        knob, along = self.box @ (hands - d * B["wristFromGripM"]), turn @ d
        self.bat.location = knob
        self.bat.rotation_euler = Vector((0, 0, 1)).rotation_difference(along).to_euler()
        for side, at in B["grips"].items():
            grip = knob + along * at
            shoulder = Vector(self.fig.position(f"shoulder{side}"))
            self.fig.reach(side, grip + (shoulder - grip).normalized() * B["wristFromGripM"], turn @ Vector(B["poles"][side]))

    def targets(self):
        return self.fig.targets() + [(self.bat, ("location", "rotation_euler"))]


def catcher(kit=None):
    C = PLAYERS["catcher"]
    fig = Figure("catcher", height=C["height"], kit=kit, location=C["at"], facing_deg=180.0)
    dress(fig, "catcher")
    fig.pose(POSES["catcher"])
    fig.plant(C["at"][2])
    fig.reach("_l", C["mitt"], C["poles"]["_l"])
    fig.reach("_r", C["free"], C["poles"]["_r"])
    return fig


class AtBat:
    """The pitcher, the batter and the ball in one clock: `tau` real seconds from the hit, negative
    while the pitch is on its way. The scene says where the ball goes once it is hit."""

    def __init__(self, pitcher, batter, contact, pitch_ms, windup_s, swing_s, gravity=9.81):
        self.pitcher, self.batter, self.windup_s, self.swing_s = pitcher, batter, windup_s, swing_s
        pitcher.pose(1.0)
        release = pitcher.hand()
        self.pitch_s = (Vector(contact) - Vector(release)).length / pitch_ms
        self.pitch = Flight(release, contact, (0.0, 0.0, -gravity), self.pitch_s)

    def pose(self, tau):
        """Pose both at tau; returns where the ball is while it has not been hit, else None."""
        since = self.pitch_s + tau
        self.pitcher.pose_at(since, self.windup_s)
        self.batter.pose(swing_progress(tau, 0.0, self.swing_s, 1.0))
        if since < 0:
            return self.pitcher.hand()
        return self.pitch.at(since) if tau < 0 else None

    def targets(self):
        return [*self.pitcher.fig.targets(), *self.batter.targets()]


def swing_progress(t, contact_t, swing_s, real_to_video):
    """The batter's swing s at video second t, the bat crossing the plate at contact_t; the swing's
    real seconds (swing_s) are stretched by real_to_video like the pitch."""
    contact = POSES["swing"]["contact"]
    start = contact_t - swing_s * real_to_video
    if t < contact_t:
        return contact * progress(t, start, contact_t) ** 1.6
    return lerp(contact, 1.0, progress(t, contact_t, contact_t + PLAYERS["batter"]["afterS"] * real_to_video))
