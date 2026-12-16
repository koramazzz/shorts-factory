"""Why a curveball curves: the pitch at true scale and true physics, from release to the plate.

The pitch's numbers (speed, spin, the Magnus drop, the swing) come from the topic's data, checked in
its sources; the flight follows them exactly (gravity, drag, the steady Magnus push), and its
"no-spin" twin, the ghost, shows where the ball seemed to be heading. Each scene of the script is
one or two shots; every action is timed to its word.

    hook  centre-field view: the batter swings where the ghost is heading and misses by a foot;
          then the spinning ball, tracked from the side in slow motion
    trip  from high above the mound: the 60 ft 6 in drawn on the field, the pitch at real speed
    spin  close-up just after release: topspin, its direction ring
    air   the ball in its own frame: air thrown up off the back, the push down
    drop  from behind the plate: the line of release, gravity's path, then the real one
    late  the same view: the second half of the real path lights up
    bat   over the batter's shoulder: the ball held where the swing starts, the rest still ahead
    loop  back to the centre-field view, the pitcher set, so the video runs into its hook again
"""
import math

import bpy
from mathutils import Vector

from lib import camera, lighting, mesh, rig
from lib.figure import Figure
from lib.motion import Flight, ease, lerp, lerp3
from lib.nodes import material
from lib.timing import progress
from sports import baseball

CFG = {
    "gravityMs2": 9.81,
    "mphToMs": 0.44704,
    "strike": (0.0, 0.43, 0.50),            # where the curveball crosses the front of the plate (knee high)
    "batterAt": (-0.98, 0.216, 0.004),      # a right-handed batter in the third-base box
    "catcherAt": (0.0, -1.05, -0.43),       # crouched: his origin (his feet) sinks as his knees bend
    "pitcher": {
        "height": 1.88,
        # the delivery: k 0 set, 1 release, then the finish; stride is how far the body has moved
        # toward the plate, as a share of the stride at release (which puts the hand where the
        # topic's extension says); drop lowers it (m); hands are wrist targets in the pitcher's own
        # frame (he faces -Y, his left is +X)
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
        "afterS": 0.25,                     # real seconds from release to the finish key (k 1.4)
    },
    "batter": {
        "height": 1.85,
        "legs": {"hip_l": (-12, -10, 0), "knee_l": (22, 0, 0), "hip_r": (-18, 10, 0), "knee_r": (30, 0, 0)},
        "lean": 12,                          # degrees the torso leans over the plate
        # the swing, s 0..1 (s "contact" is where the bat crosses the plate): hands in the batter's
        # frame (he faces -Y, the pitcher is at +X), the bat's direction from the hands, and the turn
        "keys": [
            {"s": 0.0, "hands": (-0.12, -0.25, 1.35), "dir": (-0.45, 0.25, 0.85), "waist": -10, "hips": 0},
            {"s": 0.5, "hands": (0.0, -0.30, 1.10), "dir": (-0.80, -0.45, 0.25), "waist": 30, "hips": 20},
            {"s": 0.75, "hands": None, "dir": None, "waist": 70, "hips": 45},
            {"s": 1.0, "hands": (0.25, -0.05, 1.35), "dir": (0.55, 0.60, 0.50), "waist": 110, "hips": 60},
        ],
        "contact": 0.75,
        "sweetSpotM": 0.70,                   # from the knob to where the bat should meet the ball
        "contactDir": (0.10, -0.97, -0.20),   # the bat's direction as it crosses the plate
        "grips": {"_l": 0.05, "_r": 0.14},    # each hand's place along the bat from the knob (m)
        "wristFromGripM": 0.07,
        "poles": {"_l": (0.3, 0.0, -1.0), "_r": (-0.5, -0.5, -1.0)},
        "headTurn": 75,                       # degrees the head turns to watch the pitcher
        "afterS": 0.06,                       # real seconds the follow-through takes after contact
    },
    "catcher": {
        "height": 1.83,
        "pose": {"hip_l": (-100, -25, 0), "knee_l": (125, 0, 0), "hip_r": (-100, 25, 0), "knee_r": (125, 0, 0),
                 "ankle_l": (-25, 0, 0), "ankle_r": (-25, 0, 0), "waist": (25, 0, 0), "head": (-15, 0, 0)},
        "mitt": (0.05, -0.45, 0.60), "free": (-0.30, -0.80, 0.55),      # world wrist targets
        "poles": {"_l": (1.0, 0.0, -0.5), "_r": (-1.0, 0.0, -0.5)},
    },
    "look": {
        "real": {"color": (1.0, 0.80, 0.25), "strength": 6.0, "alpha": 0.9, "radiusM": 0.006},
        "ghost": {"color": (0.35, 0.75, 1.0), "strength": 5.0, "alpha": 0.75, "radiusM": 0.006},
        "line": {"color": (0.9, 0.92, 0.95), "strength": 1.2, "alpha": 0.35, "radiusM": 0.003},
        "late": {"color": (1.0, 0.97, 0.85), "strength": 20.0, "alpha": 1.0, "radiusM": 0.016},
        "measure": {"color": (0.9, 0.92, 0.95), "strength": 4.0, "alpha": 0.9, "radiusM": 0.03},
        "ghostBall": {"color": (0.35, 0.75, 1.0), "strength": 3.0, "alpha": 0.45},
        "arrow": {"color": (1.0, 0.80, 0.25), "strength": 2.2, "alpha": 0.9},
        "air": {"color": (0.55, 0.80, 1.0), "strength": 3.0, "alpha": 0.55, "radiusM": 0.0012},
        "puff": {"color": (0.75, 0.90, 1.0), "strength": 3.0, "alpha": 0.7},
        "trailSamples": 160,
        "measureLiftM": (0.30, 0.03),         # the measuring line's height at the rubber and at the plate
    },
    "ring": {"radius": 1.5, "fromDeg": -20, "toDeg": 250, "tube": 0.05, "head": (0.55, 0.32)},  # x ball radius
    "arrow": {"gap": 1.35, "length": 2.6, "shaft": 0.12, "head": (0.9, 0.38)},                 # x ball radius
    "airFlow": {
        "offsets": [0.3, 0.75, 1.35, 2.2, -0.3, -0.75, -1.35, -2.2],    # streamline heights, x ball radius
        "spanR": (-7.0, 9.0),                 # streamlines run from 7 radii in front to 9 behind
        "aroundR": 1.15, "wakeR": 1.5, "wakeRiseR": 4.0, "wakeFadeR": 3.0, "underBoost": 0.6,
        "puffs": 26, "puffLenR": 0.8, "puffRadiusR": 0.035,
        "passesPerS": 0.45,                   # how often a puff runs the whole streamline (video)
    },
    "words": {
        "hook": {"release": "heading", "arrive": "foot", "macro": "But"},
        "trip": {"measure": ("60", "plate"), "release": "half"},
        "spin": {"ring": "topspin"},
        "air": {"push": "shoves"},
        "drop": {"gravity": ("Gravity", "feet"), "magnus": ("Magnus", "foot")},
        "late": {"late": "most"},
        "bat": {"swing": "starts", "ahead": "half"},
    },
    "timing": {
        "windupS": 1.6,                       # video seconds of wind-up before a release
        "tripWindupS": 1.4,
        "hookMacroTau": (0.06, 0.30),         # real seconds of flight the hook's tracking shot covers
        "spinTau": (0.0, 0.05), "airTau": (0.10, 0.16),
        "batLeadS": 0.4,                      # video seconds into the bat shot before the ball leaves
        "contactHoldS": 0.5,
    },
    "shots": {
        "centre": {"eye": (1.1, 46.0, 6.6), "aim": (-0.35, 0.3, 0.75), "fov": 7.2, "fstop": 5.6,
                   "push": {"eye": (1.0, 44.0, 6.4), "fov": 6.6}, "focus": (-0.4, 0.4, 1.0)},
        "macro": {"offset": (0.40, 0.22, 0.06), "aimAhead": (0.0, -0.015, 0.0), "fov": 24.0, "fstop": 4.0},
        "high": {"eye": (6.5, 31.0, 14.0), "aim": (-0.2, 8.0, 0.0), "fov": 46.0, "fstop": 11.0,
                 "push": {"eye": (5.8, 29.0, 12.5), "fov": 44.0}, "focus": (0.0, 9.0, 0.5)},
        "spin": {"offset": (0.36, 0.14, 0.03), "aimAhead": (0.0, 0.0, 0.0), "fov": 22.0, "fstop": 5.6,
                 "drift": (0.04, 0.02, 0.0)},
        "air": {"offset": (0.78, 0.18, 0.02), "aimAhead": (0.0, 0.025, 0.0), "fov": 24.0, "fstop": 8.0,
                "drift": (0.0, 0.04, 0.0)},
        "behind": {"eye": (1.2, -6.5, 1.55), "aim": (0.0, 6.0, 1.05), "fov": 34.0, "fstop": 8.0,
                   "push": {"eye": (1.05, -5.8, 1.5), "fov": 32.0}, "focus": (0.0, 2.0, 0.9)},
        "shoulder": {"eye": (-1.35, -4.1, 2.1), "aim": (0.1, 3.5, 0.75), "fov": 34.0, "fstop": 5.6,
                     "push": {"eye": (-1.3, -3.8, 2.05), "fov": 32.0}, "focus": (0.0, 1.0, 0.9)},
    },
    "hide": (0.0, 0.0, -50.0),               # where hidden props wait, under the field
}


# ---- the pitch ----

class Pitch:
    """The curveball and its twins from one release: `real` (gravity, drag and the Magnus push),
    `ghost` (the same throw without the spin's push: where it seemed to be heading) and `line`
    (the straight line it was thrown along). Times are real seconds of flight, 0..seconds."""

    def __init__(self, data, release):
        mps = data["releaseMph"] * CFG["mphToMs"]
        distance = release[1] - CFG["strike"][1]
        self.seconds = distance / (mps * (1 - data["speedLoss"] / 2))
        T = self.seconds
        drag = mps * data["speedLoss"] / T
        magnus = 2 * data["magnusDropM"] / T ** 2
        gravity = (0.0, drag, -CFG["gravityMs2"])
        self.real = Flight(release, CFG["strike"], (0.0, drag, -CFG["gravityMs2"] - magnus), T)
        ghost_end = [e + d for e, d in zip(CFG["strike"], (0.0, 0.0, data["magnusDropM"]))]
        self.ghost = Flight(release, ghost_end, gravity, T)
        line_end = [s + v * T for s, v in zip(release, self.real.v0)]
        self.line = Flight(release, line_end, (0.0, 0.0, 0.0), T)
        self.turns_per_second = data["spinRpm"] / 60

    def spin(self, tau):
        """Topspin angle (about +X: the top of the ball turns toward the plate) tau seconds in."""
        return 2 * math.pi * self.turns_per_second * tau


# ---- looks ----

def glow(name, look):
    """A see-through glowing material: drawn lines, arrows and the ghost ball."""
    def build(g):
        emit = g.node("ShaderNodeEmission", {"Color": tuple(look["color"]) + (1,), "Strength": look["strength"]})
        clear = g.node("ShaderNodeBsdfTransparent")
        mix = g.node("ShaderNodeMixShader", {"Factor": look["alpha"]})
        g.tree.links.new(clear.outputs[0], mix.inputs[1])
        g.tree.links.new(emit.outputs[0], mix.inputs[2])
        return mix

    return material(name, build)


def path_curve(name, points, radius, mat):
    """A tube along points, revealed by animating its bevel factors."""
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 3
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, q in zip(spline.points, points):
        p.co = (*q, 1.0)
    data.materials.append(mat)
    return mesh.link(bpy.data.objects.new(name, data))


def trail(name, flight, look_key, samples):
    L = CFG["look"][look_key]
    pts = [flight.at(flight.seconds * i / (samples - 1)) for i in range(samples)]
    return path_curve(name, pts, L["radiusM"], glow(name, L))


def sphere(name, radius, mat, rings=24, segments=32):
    profile = [(-radius * math.cos(math.pi * i / rings), radius * math.sin(math.pi * i / rings)) for i in range(rings + 1)]
    return mesh.lathe(name, profile, segments, mat)


def arrow(name, length, shaft, head, mat, segments=24):
    """An arrow along +Z from its tail (the origin): a shaft and a cone head (length, radius)."""
    h_len, h_r = head
    body = length - h_len
    return mesh.lathe(name, [(0, 0), (0, shaft), (body, shaft), (body, h_r), (length, 0)], segments, mat)


def spin_ring(radius_ball, mat):
    """A ring arrow round the ball's spin axis (X), pointing the way the topspin turns, parented to
    an empty that follows the ball."""
    C = CFG["ring"]
    r = C["radius"] * radius_ball
    a0, a1 = math.radians(C["fromDeg"]), math.radians(C["toDeg"])
    pts = [(0.0, r * math.cos(a), r * math.sin(a)) for a in (a0 + (a1 - a0) * i / 63 for i in range(64))]
    ring = path_curve("spin ring", pts, C["tube"] * radius_ball, mat)
    h_len, h_r = (x * radius_ball for x in C["head"])
    head = arrow("spin head", h_len, 0.0, (h_len, h_r), mat)
    tangent = Vector((0.0, -math.sin(a1), math.cos(a1)))
    head.location = pts[-1]
    head.rotation_euler = Vector((0, 0, 1)).rotation_difference(tangent).to_euler()
    head.parent = ring
    return ring


# ---- the air round the ball ----

def _smooth(e0, e1, x):
    k = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return k * k * (3 - 2 * k)


def airflow(s, height, R):
    """A point of the air going past a topspinning ball, in the ball's frame (the air flows +Y,
    away from the plate): s metres along the flow, height its height far in front. The air parts
    round the ball, and behind it the wake is thrown up, more by the air that went underneath."""
    A = CFG["airFlow"]
    around = math.copysign(math.sqrt(height * height + (A["aroundR"] * R) ** 2 * math.exp(-(s / (1.3 * R)) ** 2)), height)
    rise = A["wakeR"] * R * _smooth(-R, A["wakeRiseR"] * R, s) * math.exp(-(height / (A["wakeFadeR"] * R)) ** 2)
    rise *= 1 + A["underBoost"] * (height < 0)
    return Vector((0.0, s, around + rise))


class Air:
    """Streamlines past the ball and puffs of air riding them, all in the ball's frame."""

    def __init__(self, frame, R):
        A = CFG["airFlow"]
        self.R, self.frame = R, frame
        mat_line, mat_puff = glow("air", CFG["look"]["air"]), glow("air puff", CFG["look"]["puff"])
        s0, s1 = (x * R for x in A["spanR"])
        self.lines = []
        for i, h in enumerate(A["offsets"]):
            pts = [airflow(s0 + (s1 - s0) * j / 79, h * R, R) for j in range(80)]
            line = path_curve(f"air {i}", pts, CFG["look"]["air"]["radiusM"], mat_line)
            line.parent = frame
            self.lines.append(line)
        self.puffs = []
        for i in range(A["puffs"]):
            p = mesh.capsule(f"puff {i}", A["puffLenR"] * R, A["puffRadiusR"] * R, A["puffRadiusR"] * R, mat_puff, 12, 3)
            p.parent = frame
            p.rotation_mode = "QUATERNION"
            self.puffs.append(p)
        golden = (math.sqrt(5) - 1) / 2     # spreads the puffs evenly along their lines
        self.phase = [((i * golden) % 1.0, A["offsets"][i % len(A["offsets"])]) for i in range(A["puffs"])]

    def show(self, k, t):
        """k: 0 hidden .. 1 fully drawn; t: video seconds (moves the puffs)."""
        A, R = CFG["airFlow"], self.R
        s0, s1 = (x * R for x in A["spanR"])
        for line in self.lines:
            line.data.bevel_factor_end = k
            line.scale = (1, 1, 1) if k > 0 else (0, 0, 0)
        for p, (phase, h) in zip(self.puffs, self.phase):
            u = (phase + t * A["passesPerS"]) % 1.0
            s = s0 + (s1 - s0) * u
            here, ahead = airflow(s, h * R, R), airflow(s + 0.2 * R, h * R, R)
            p.location = here
            p.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(ahead - here)
            size = min(1.0, 3 * math.sin(math.pi * u)) if k > 0 and u <= k else 0.0
            p.scale = (size, size, size)

    def targets(self):
        return [(line.data, ("bevel_factor_end",)) for line in self.lines] + [(line, ("scale",)) for line in self.lines] + \
               [(p, ("location", "rotation_quaternion", "scale")) for p in self.puffs]


# ---- the people ----

def _blend(keys, x, field):
    """The keys either side of x (keys sorted by their field) and the eased share between them."""
    if x <= keys[0][field]:
        return keys[0], keys[0], 0.0
    for a, b in zip(keys, keys[1:]):
        if x <= b[field]:
            return a, b, ease((x - a[field]) / (b[field] - a[field]))
    return keys[-1], keys[-1], 0.0


def _angles(a, b, k):
    joints = {*a, *b}
    zero = (0.0, 0.0, 0.0)
    return {j: tuple(lerp(x, y, k) for x, y in zip(a.get(j, zero), b.get(j, zero))) for j in joints}


class Pitcher:
    """The faceless pitcher on the rubber; pose(k) sets his delivery, k 0 set, 1 release, FINISH."""

    def __init__(self, release_y):
        """release_y: where along the field (m from the plate) his hand lets the ball go."""
        self.fig = Figure("pitcher", height=CFG["pitcher"]["height"])
        self.home = Vector(baseball.rubber_front())
        self.stride = 0.0
        self.pose(1.0)
        self.stride = self.hand()[1] - release_y

    def pose(self, k):
        P = CFG["pitcher"]
        a, b, w = _blend(P["keys"], k, "k")
        fwd, drop = self.stride * lerp(a["stride"], b["stride"], w), lerp(a["drop"], b["drop"], w)
        self.fig.place(self.home + Vector((0.0, -fwd, -drop)))
        self.fig.pose(_angles(a["body"], b["body"], w))
        root = self.fig.root.matrix_basis
        for side in ("_r", "_l"):
            target = root @ Vector(lerp3(a["hands"][side], b["hands"][side], w))
            self.fig.reach(side, target, P["poles"][side])

    def hand(self):
        return self.fig.position("wrist_r")


class Batter:
    """A right-handed batter with his bat; pose(s) sets his swing, s 0 stance .. 1 finish."""

    def __init__(self, aim):
        """aim: where (world) the bat's sweet spot crosses the plate: where he thinks the ball goes."""
        B = CFG["batter"]
        self.fig = Figure("batter", height=B["height"], location=CFG["batterAt"], facing_deg=90.0)
        self.bat = baseball.bat()
        self.bat.parent = self.fig.root
        d = Vector(B["contactDir"]).normalized()
        hands = self.fig.root.matrix_basis.inverted() @ Vector(aim) - d * (B["sweetSpotM"] - B["wristFromGripM"])
        self.contact = {"hands": tuple(hands), "dir": tuple(d)}

    def _key(self, k):
        return {**k, **({"hands": self.contact["hands"], "dir": self.contact["dir"]} if k["hands"] is None else {})}

    def pose(self, s):
        B = CFG["batter"]
        keys = [self._key(k) for k in B["keys"]]
        a, b, w = _blend(keys, s, "s")
        waist = lerp(a["waist"], b["waist"], w)
        body = {**B["legs"], "waist": (B["lean"], 0.0, waist), "hips": (0.0, 0.0, lerp(a["hips"], b["hips"], w)),
                "head": (0.0, 0.0, B["headTurn"] - waist)}
        self.fig.pose(body)
        hands = Vector(lerp3(a["hands"], b["hands"], w))
        d = Vector(a["dir"]).normalized().slerp(Vector(b["dir"]).normalized(), w)
        self.bat.location = hands - d * B["wristFromGripM"]
        self.bat.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        root = self.fig.root.matrix_basis
        knob, along = root @ self.bat.location, root.to_3x3() @ d
        for side, at in B["grips"].items():
            grip = knob + along * at
            shoulder = Vector(self.fig.position(f"shoulder{side}"))
            self.fig.reach(side, grip + (shoulder - grip).normalized() * B["wristFromGripM"], root.to_3x3() @ Vector(B["poles"][side]))

    def targets(self):
        return self.fig.targets() + [(self.bat, ("location", "rotation_euler"))]


def catcher():
    C = CFG["catcher"]
    fig = Figure("catcher", height=C["height"], location=CFG["catcherAt"], facing_deg=180.0)
    fig.pose(C["pose"])
    fig.reach("_l", C["mitt"], C["poles"]["_l"])
    fig.reach("_r", C["free"], C["poles"]["_r"])
    return fig


# ---- the scene ----

def swing_progress(t, contact_t, swing_s, real_to_video):
    """The batter's swing s at video second t, the bat crossing the plate at contact_t; the swing's
    real seconds (swing_s) are stretched by real_to_video like the pitch."""
    B = CFG["batter"]
    start = contact_t - swing_s * real_to_video
    if t < contact_t:
        return B["contact"] * progress(t, start, contact_t) ** 1.6
    return lerp(B["contact"], 1.0, progress(t, contact_t, contact_t + B["afterS"] * real_to_video))


def build(timing):
    data = timing.timeline["data"]
    swing_s = data["swingS"]
    W, Tm, S, L = CFG["words"], CFG["timing"], CFG["shots"], CFG["look"]

    baseball.field()
    lighting.stadium_evening()
    R = baseball.DIMENSIONS["ballDiameterM"] / 2

    pitcher = Pitcher(data["rubberToPlateM"] - data["extensionM"])
    pitcher.pose(1.0)
    pitch = Pitch(data, pitcher.hand())
    T = pitch.seconds
    print(f"release {[round(c, 2) for c in pitcher.hand()]}, flight {T:.3f} s, "
          f"{pitch.turns_per_second * T:.1f} turns", flush=True)

    batter = Batter(pitch.ghost.at(T))
    catch = catcher()

    ball = baseball.ball()
    ball.rotation_mode = "XYZ"
    ghost = sphere("ghost ball", R, glow("ghost ball", L["ghostBall"]))
    n = L["trailSamples"]
    real_trail, ghost_trail = trail("real path", pitch.real, "real", n), trail("ghost path", pitch.ghost, "ghost", n)
    line_trail, late_trail = trail("line of release", pitch.line, "line", n), trail("late half", pitch.real, "late", n)
    rubber, plate = Vector(baseball.rubber_front()), Vector((0.0, 0.0, 0.0))
    lift = L["measureLiftM"]
    measure = path_curve("measure", [(0.0, rubber.y, lift[0]), (0.0, plate.y, lift[1])], L["measure"]["radiusM"],
                         glow("measure", L["measure"]))
    curves = [real_trail, ghost_trail, line_trail, late_trail, measure]

    frame = mesh.link(bpy.data.objects.new("ball frame", None))
    arrow_mat = glow("arrows", L["arrow"])
    ring = spin_ring(R, arrow_mat)
    ring.parent = frame
    A = CFG["arrow"]
    push = arrow("push", A["length"] * R, A["shaft"] * R, [x * R for x in A["head"]], arrow_mat)
    push.parent = frame
    push.rotation_euler = (math.pi, 0.0, 0.0)
    air = Air(frame, R)

    focus = mesh.link(bpy.data.objects.new("focus", None))
    cam = camera.create(focus=focus, fstop=S["centre"]["fstop"])

    # ---- when things happen (video seconds) ----
    hook0, hook1 = timing.scene("hook")
    h = W["hook"]
    h_release, h_arrive = timing.at(h["release"], "hook", end=True), timing.at(h["arrive"], "hook")
    h_macro = timing.at(h["macro"], "hook")
    h_slow = (h_arrive - h_release) / T                     # video seconds per real second
    trip0, trip1 = timing.scene("trip")
    t_measure = (timing.at(W["trip"]["measure"][0], "trip"), timing.at(W["trip"]["measure"][1], "trip", end=True))
    t_release = timing.at(W["trip"]["release"], "trip")
    spin0, spin1 = timing.scene("spin")
    t_ring = timing.at(W["spin"]["ring"], "spin")
    air0, air1 = timing.scene("air")
    t_push = timing.at(W["air"]["push"], "air")
    drop0, drop1 = timing.scene("drop")
    d_grav = (timing.at(W["drop"]["gravity"][0], "drop"), timing.at(W["drop"]["gravity"][1], "drop", end=True))
    d_mag = (timing.at(W["drop"]["magnus"][0], "drop"), timing.at(W["drop"]["magnus"][1], "drop", end=True))
    late0, late1 = timing.scene("late")
    t_late = timing.at(W["late"]["late"], "late")
    bat0, bat1 = timing.scene("bat")
    b_swing, b_ahead = timing.at(W["bat"]["swing"], "bat"), timing.at(W["bat"]["ahead"], "bat")
    loop0, loop1 = timing.scene("loop")
    cuts = [h_macro, trip0, spin0, air0, drop0, bat0, loop0]

    finish = CFG["pitcher"]["keys"][-1]["k"]

    def after_release(tau):
        """The pitcher's k tau real seconds after he let the ball go."""
        return lerp(1.0, finish, min(1.0, tau / CFG["pitcher"]["afterS"]))

    def delivery(t, release_t, windup_s, real_to_video):
        """The pitcher's k at video second t for a release at release_t."""
        if t < release_t:
            return progress(t, release_t - windup_s, release_t)
        return after_release((t - release_t) / real_to_video)

    def fixed_shot(name, t, t0, t1):
        s = S[name]
        k = ease(progress(t, t0, t1))
        eye = lerp3(s["eye"], s["push"]["eye"], k)
        camera.aim(cam, eye, s["aim"], lerp(s["fov"], s["push"]["fov"], k))
        cam.data.dof.aperture_fstop = s["fstop"]
        focus.location = s["focus"]

    def tracking_shot(name, t, t0, t1, at):
        s = S[name]
        k = progress(t, t0, t1)
        offset = Vector(s["offset"]) + Vector(s.get("drift", (0, 0, 0))) * k
        camera.aim(cam, Vector(at) + offset, Vector(at) + Vector(s["aimAhead"]), s["fov"])
        cam.data.dof.aperture_fstop = s["fstop"]
        focus.location = at

    def reveal(obj, start, end):
        obj.data.bevel_factor_start, obj.data.bevel_factor_end = start, max(end, start)
        obj.scale = (1, 1, 1) if end > start else (0, 0, 0)

    def ball_at(flight, tau):
        ball.location = flight.at(tau)
        ball.rotation_euler = (pitch.spin(tau), 0.0, 0.0)

    def reset():
        for c in curves:
            reveal(c, 0.0, 0.0)
        ghost.location, ghost.scale = CFG["hide"], (0, 0, 0)
        ring.scale = push.scale = (0, 0, 0)
        frame.location = CFG["hide"]
        air.show(0.0, 0.0)
        pitcher.pose(0.0)
        batter.pose(0.0)
        catch.root.scale = (1, 1, 1)

    def pitch_shot(t, release_t, windup_s, real_to_video, show_ghost):
        """The pitch from the wind-up to the plate; the ball sits in the hand until release."""
        pitcher.pose(delivery(t, release_t, windup_s, real_to_video))
        if t < release_t:
            ball.location, ball.rotation_euler = pitcher.hand(), (0.0, 0.0, 0.0)
            return 0.0
        tau = min(T, (t - release_t) / real_to_video)
        ball_at(pitch.real, tau)
        if show_ghost:
            ghost.location, ghost.scale = pitch.ghost.at(tau), (1, 1, 1)
        return tau

    def update(t):
        reset()
        if t < h_macro:                                       # hook: the miss, from centre field
            fixed_shot("centre", t, hook0, h_macro)
            tau = pitch_shot(t, h_release, Tm["windupS"], h_slow, True)
            reveal(real_trail, 0.0, tau / T)
            reveal(ghost_trail, 0.0, tau / T)
            batter.pose(swing_progress(t, h_arrive, swing_s, h_slow))
        elif t < trip0:                                       # hook: the spinning ball, tracked
            tau = lerp(*Tm["hookMacroTau"], progress(t, h_macro, hook1))
            pitcher.pose(after_release(tau))
            ball_at(pitch.real, tau)
            tracking_shot("macro", t, h_macro, hook1, ball.location)
        elif t < spin0:                                       # trip: 60 ft 6 in, at real speed
            fixed_shot("high", t, trip0, trip1)
            reveal(measure, 0.0, ease(progress(t, *t_measure)))
            tau = pitch_shot(t, t_release, Tm["tripWindupS"], 1.0, False)
            reveal(real_trail, 0.0, tau / T)
        elif t < air0:                                        # spin: topspin and its ring
            tau = lerp(*Tm["spinTau"], progress(t, spin0, spin1))
            pitcher.pose(after_release(tau))
            ball_at(pitch.real, tau)
            frame.location = ball.location
            ring.scale = [ease(progress(t, t_ring, t_ring + 0.4))] * 3
            tracking_shot("spin", t, spin0, spin1, ball.location)
        elif t < drop0:                                       # air: thrown up behind, the ball pushed down
            tau = lerp(*Tm["airTau"], progress(t, air0, air1))
            pitcher.pose(finish)
            ball_at(pitch.real, tau)
            frame.location = ball.location
            air.show(ease(progress(t, air0, air0 + 1.0)), t)
            push.scale = [ease(progress(t, t_push, t_push + 0.35))] * 3
            push.location = (0.0, 0.0, -CFG["arrow"]["gap"] * R)
            tracking_shot("air", t, air0, air1, ball.location)
        elif t < bat0:                                        # drop and late: the three paths
            fixed_shot("behind", t, drop0, late1)
            catch.root.scale = (0, 0, 0)                      # he would hide where the paths arrive
            pitcher.pose(finish)
            reveal(line_trail, 0.0, 1.0)
            reveal(ghost_trail, 0.0, ease(progress(t, *d_grav)))
            reveal(real_trail, 0.0, ease(progress(t, *d_mag)))
            ghost.location, ghost.scale = pitch.ghost.at(T), [ease(progress(t, *d_grav))] * 3
            ball_at(pitch.real, T * ease(progress(t, *d_mag)))
            if t < d_mag[0]:
                ball.location = CFG["hide"]
            if t >= late0:
                reveal(late_trail, 0.5, lerp(0.5, 1.0, ease(progress(t, t_late, t_late + 0.8))))
        elif t < loop0:                                       # bat: the swing starts, half the foot ahead
            fixed_shot("shoulder", t, bat0, bat1)
            pitcher.pose(finish)
            start = bat0 + Tm["batLeadS"]
            hold = T - swing_s
            if t < b_swing:
                tau = hold * progress(t, start, b_swing)
            elif t < b_ahead:
                tau = hold
            else:
                tau = lerp(hold, T, progress(t, b_ahead, bat1 - Tm["contactHoldS"]))
            ball_at(pitch.real, tau)
            ghost.location, ghost.scale = pitch.ghost.at(tau), (1, 1, 1)
            reveal(real_trail, tau / T, 1.0)
            reveal(ghost_trail, tau / T, 1.0)
            contact = bat1 - Tm["contactHoldS"]
            batter.pose(swing_progress(t, contact, swing_s, (contact - b_ahead) / swing_s) if t >= b_ahead else 0.0)
        else:                                                 # loop: back to the opening frame
            fixed_shot("centre", t, loop1, loop1 + 1.0)
            ball.location = pitcher.hand()

    targets = [(ball, ("location", "rotation_euler")), (ghost, ("location", "scale")), (frame, ("location",)),
               (ring, ("scale",)), (push, ("location", "scale")), (focus, ("location",)), cam,
               (cam.data, ("lens", "dof.aperture_fstop"))]
    targets += [(c.data, ("bevel_factor_start", "bevel_factor_end")) for c in curves] + [(c, ("scale",)) for c in curves]
    targets += air.targets() + pitcher.fig.targets() + batter.targets() + [(catch.root, ("scale",))]
    rig.bake(timing, update, targets, cuts)
