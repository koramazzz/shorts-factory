"""The longest field goal in NFL history at true scale: snapped at midfield, held 8 yards behind it,
flown through the end zone to posts on the end line, 68 yards in all.

The field goal unit lines up at midfield (faceless figures in a neutral kit), glowing strips measure
the snap-to-hold 8 yards, the 50 to the goal line and the end zone's 10, the camera visits the posts,
and on "kick" the kicker strikes and the ball flies a ballistic arc (traced behind it) over the bar.
Every move is timed to the narration's words."""
import math

import bpy

from lib import camera, lighting, mesh, rig
from lib.figure import Figure
from lib.motion import Flight, ease, lerp, lerp3
from lib.nodes import material
from lib.poses import mix
from lib.timing import progress
from sports import football

CFG = {
    "snapYards": 50,                  # yards from the goal the ball is snapped
    "holdBackYards": 8,               # the hold, behind the snap: 50 + 8 + 10 end zone = 68
    "ballTiltDeg": 12.0,              # the held ball leans back toward the kicker
    "flight": {"seconds": 3.3, "barClearM": 5.0, "afterS": 0.5, "spinRevS": 2.5, "trailSamples": 120},
    "gravity": 9.81,
    "glow": {"color": (1.0, 0.69, 0.075), "strength": 5.0, "widthM": 0.5, "lineM": 0.35, "liftM": 0.012,
             "growS": 0.6},
    "trail": {"radiusM": 0.045, "color": (1.0, 0.86, 0.55), "strength": 6.0, "startS": 0.35},
    "kit": (0.05, 0.055, 0.07),
    "heightM": 1.85,
    "kicker": {"stanceBackM": 2.3, "stanceSideM": 1.5, "plantBackM": 0.32, "plantSideM": 0.3,
               "backswingS": 0.16, "followS": 0.35},
    "holder": {"sideM": 0.55, "wristAboveTipM": 0.05,
               "search": {"waist": (15, 55, 9), "shoulderX": (-70, 10, 9), "shoulderY": (-50, 0, 6)}},
    "line": {"count": 7, "spacingM": 0.95, "backM": 0.55, "wingBackM": 1.3, "wingOutM": 1.0},
    "poses": {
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
                  "shoulder_r": (-55, 15, 0), "elbow_r": (-20, 0, 0)},
        "block": {"hip_l": (-45, 0, 0), "knee_l": (60, 0, 0), "hip_r": (-45, 0, 0), "knee_r": (60, 0, 0), "waist": (35, 0, 0),
                  "shoulder_l": (-70, -10, 0), "shoulder_r": (-70, 10, 0), "elbow_l": (-50, 0, 0), "elbow_r": (-50, 0, 0)},
    },
    "kneelRootDropM": 0.475,          # the kneeling holder's root sits this far below the ground
    "blockRootDropM": 0.22,
    "fStop": 4.0,
    # Camera keys: when (see _when), eye, look (a point, or "ball"), vertical fov; "cut" jumps to the
    # key instead of gliding into it.
    # Eyes and looks are metres from the hold spot (x downfield), so they follow the kit's field.
    "camera": [
        {"when": ("scene", "hook"), "eye": (-5.5, 0.6, 1.05), "look": (4, -0.2, 0.55), "fov": 38},
        {"when": ("scene", "moment"), "eye": (-4.4, 0.5, 0.95), "look": (4, -0.2, 0.6), "fov": 36},
        {"when": ("scene", "snap"), "eye": (-15, 7.5, 10), "look": (3.5, 0, 0), "fov": 42},
        {"when": ("word", "hold,", "snap"), "eye": (-14, 6.0, 8.5), "look": (2.0, 0, 0), "fov": 42},
        {"when": ("scene", "endzone"), "eye": (18, 30, 30), "look": (42, 0, 0), "fov": 50, "cut": True},
        {"when": ("word", "posts", "endzone"), "eye": (44, 16, 13), "look": (61, 0, 1), "fov": 46},
        {"when": ("scene", "total"), "eye": (-18, -6, 24), "look": (34, 0, 0), "fov": 52, "cut": True},
        {"when": ("scene", "target"), "eye": (-15, -5, 27), "look": (35, 0, 0), "fov": 52},
        {"when": ("word", "target:", "target"), "eye": (55.5, -6.5, 1.5), "look": (62.2, 0.0, 4.0), "fov": 52, "cut": True},
        {"when": ("word", "posts", "target"), "eye": (48.0, -1.5, 1.6), "look": (62.2, 0.0, 7.0), "fov": 58},
        {"when": ("scene", "kick"), "eye": (-5.6, 1.4, 1.2), "look": (3, 0.0, 0.6), "fov": 40, "cut": True},
        {"when": ("word", "kick", "kick"), "eye": (-6.0, 1.2, 1.4), "look": (20, 0.0, 5.0), "fov": 44},
        {"when": ("end", "comfortably.", "kick"), "eye": (-3.0, 0.8, 2.5), "look": (55, 0.0, 8.0), "fov": 30},
        {"when": ("scene", "close"), "eye": (74, -4, 16), "look": (28, 0, 2), "fov": 54, "cut": True},
        {"when": ("end", "more.", "close"), "eye": (75, -7, 19), "look": (26, 0, 1), "fov": 56},
    ],
    "glows": {                        # when each measuring strip appears
        "fifty": ("end", "50.", "snap"), "hold": ("word", "hold,", "snap"), "field": ("word", "end zone.", "endzone"),
        "endZone": ("word", "10", "endzone"),
    },
    "kickWords": {"approach": ("end", "apart.", "target"), "contact": ("word", "kick", "kick"),
                  "bar": ("end", "comfortably.", "kick")},
}


def _when(timing, key):
    """Video second of a key: ("scene", id) is the scene's start, ("word" | "end", phrase, scene id)
    when the phrase starts or ends in that scene."""
    if key[0] == "scene":
        return timing.scene(key[1])[0]
    kind, phrase, scene_id = key
    return timing.at(phrase, scene_id, end=kind == "end")


def _emission(name, color, strength):
    return material(name, lambda g: g.node("ShaderNodeEmission", {"Color": tuple(color) + (1,), "Strength": strength}))


class Glow:
    """A glowing strip on the turf from x0 to x1 (or across the field at x0) that grows in when shown."""

    def __init__(self, name, x0, x1, width, mat, across=False):
        G = CFG["glow"]
        length, w = abs(x1 - x0), width / 2
        self.obj = mesh.mesh_object(name, [(0, -w, 0), (length, -w, 0), (length, w, 0), (0, w, 0)], [(0, 1, 2, 3)],
                                    mat, smooth=False)
        if across:
            self.obj.rotation_euler = (0, 0, math.pi / 2)
            self.obj.location = (x0, -length / 2, G["liftM"])
        else:
            self.obj.location = (min(x0, x1), 0, G["liftM"])
        self.obj.scale = (0.0, 1.0, 1.0)

    def show(self, t, start):
        self.obj.scale = (ease(progress(t, start, start + CFG["glow"]["growS"])), 1.0, 1.0)


def _holder(spot, ball_top):
    """The kneeling holder beside the ball, facing the snapper, his left hand on the ball's top tip:
    the arm and lean are searched so the wrist reaches the tip, then he is placed there."""
    H, P = CFG["holder"], CFG["poses"]
    fig = Figure("holder", CFG["heightM"], CFG["kit"], facing_deg=90)
    drop = CFG["kneelRootDropM"]
    target_z = ball_top + H["wristAboveTipM"]
    best = None
    s = H["search"]
    for w in _steps(*s["waist"]):
        for sx in _steps(*s["shoulderX"]):
            for sy in _steps(*s["shoulderY"]):
                pose = {**P["kneel"], "waist": (w, 0, 0), "shoulder_l": (sx, sy, 0)}
                fig.place((0, 0, -drop))
                fig.pose(pose)
                wx, wy, wz = fig.position("wrist_l")
                side = wy                                     # how far left of his root the hand is
                err = abs(wz - target_z) + abs(side - H["sideM"]) * 0.5
                if best is None or err < best[0]:
                    best = (err, pose, wx, wy)
    _, pose, wx, wy = best
    fig.pose(pose)
    fig.place((spot[0] - wx, spot[1] - wy, -drop))
    return fig


def _steps(lo, hi, n):
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def _line(snap_x):
    """The protection: a line of blockers centred on the snap, facing downfield, and two wings."""
    L, P = CFG["line"], CFG["poses"]
    n = L["count"]
    spots = [(snap_x - L["backM"], (i - (n - 1) / 2) * L["spacingM"]) for i in range(n)]
    edge = (n - 1) / 2 * L["spacingM"] + L["wingOutM"]
    spots += [(snap_x - L["wingBackM"], -edge), (snap_x - L["wingBackM"], edge)]
    for i, (x, y) in enumerate(spots):
        f = Figure(f"blocker {i}", CFG["heightM"], CFG["kit"], location=(x, y, -CFG["blockRootDropM"]), facing_deg=90)
        f.pose(P["block"])


class Camera:
    """The camera keys of CFG, resolved to video seconds; poses glide (eased) or cut between keys."""

    def __init__(self, timing, origin, ball):
        self.keys = [{**k, "t": self._time(timing, k)} for k in CFG["camera"]]
        self.origin, self.ball = origin, ball
        self.focus = mesh.link(bpy.data.objects.new("focus", None))
        self.cam = camera.create(focus=self.focus, fstop=CFG["fStop"])

    @staticmethod
    def _time(timing, key):
        """A key's video second; a cut lands on the whole frame rig.bake treats as its first."""
        t = _when(timing, key["when"])
        return timing.time(timing.first_frame(t)) if key.get("cut") else t

    def _look(self, key):
        if key["look"] == "ball":
            return list(self.ball.location)
        return self._at(key["look"])

    def _at(self, p):
        return [p[0] + self.origin[0], p[1] + self.origin[1], p[2]]

    def update(self, t):
        keys = self.keys
        i = max([j for j, k in enumerate(keys) if k["t"] <= t] or [0])
        a = keys[i]
        b = keys[min(i + 1, len(keys) - 1)]
        k = 0.0 if b is a or b.get("cut") else ease(progress(t, a["t"], b["t"]))
        eye = lerp3(self._at(a["eye"]), self._at(b["eye"]), k)
        look = lerp3(self._look(a), self._look(b), k)
        camera.aim(self.cam, eye, look, lerp(a["fov"], b["fov"], k))
        self.focus.location = look

    def targets(self):
        return [self.cam, self.cam.data, (self.focus, ("location",))]

    def cuts(self):
        """Video seconds where the picture cuts, so motion blur does not smear across them."""
        return [k["t"] for k in self.keys if k.get("cut")]


def build(timing):
    football.field()
    lighting.stadium_evening()
    snap_x = football.yard_line_x(CFG["snapYards"])
    spot = (football.yard_line_x(CFG["snapYards"] + CFG["holdBackYards"]), 0.0)
    half = football.DIMENSIONS["ballLengthM"] / 2
    tilt = math.radians(CFG["ballTiltDeg"])
    rest = (spot[0] - half * math.sin(tilt), spot[1], half * math.cos(tilt))
    ball = football.ball()
    ball.rotation_euler = (0.0, -tilt, 0.0)
    ball.location = rest

    _holder(spot, 2 * half * math.cos(tilt))
    _line(snap_x)
    K = CFG["kicker"]
    kicker = Figure("kicker", CFG["heightM"], CFG["kit"])
    stance = (spot[0] - K["stanceBackM"], spot[1] + K["stanceSideM"], 0.0)
    plant = (spot[0] - K["plantBackM"], spot[1] + K["plantSideM"], 0.0)
    stance_facing = 90 + math.degrees(math.atan2(spot[1] - stance[1], spot[0] - stance[0]))

    glows = _glows(snap_x, spot)
    trail_curve = _trail()
    cam = Camera(timing, (spot[0], spot[1]), ball)

    W = {k: _when(timing, v) for k, v in CFG["kickWords"].items()}
    show = {k: _when(timing, v) for k, v in CFG["glows"].items()}
    F, P = CFG["flight"], CFG["poses"]
    bar = football.crossbar_top()
    flight = Flight(rest, (bar[0], 0.0, bar[2] + F["barClearM"]), (0, 0, -CFG["gravity"]), F["seconds"])
    _trace(trail_curve, flight, F["seconds"] + F["afterS"])
    pace = F["seconds"] / (W["bar"] - W["contact"])          # flight seconds per video second
    trail_start = CFG["trail"]["startS"] / (F["seconds"] + F["afterS"])   # no trail right at the camera
    trail_curve.bevel_factor_start = trail_start

    def kick(t):
        """Kicker's position, facing and pose at video second t."""
        if t < W["approach"]:
            return stance, stance_facing, P["stance"]
        if t < W["contact"] - K["backswingS"]:
            k = progress(t, W["approach"], W["contact"] - K["backswingS"])
            pos = lerp3(stance, plant, ease(k))
            stride = P["strideL"] if math.sin(2 * math.pi * k) > 0 else P["strideR"]
            pose = mix(P["stance"], stride, abs(math.sin(2 * math.pi * k)))
            return pos, lerp(stance_facing, 90, k), pose
        if t < W["contact"]:
            k = progress(t, W["contact"] - K["backswingS"], W["contact"])
            return plant, 90, mix(P["plant"], P["contact"], ease(k))
        k = progress(t, W["contact"], W["contact"] + K["followS"])
        return plant, 90, mix(P["contact"], P["follow"], ease(k))

    def update(t):
        pos, facing, pose = kick(t)
        kicker.place(pos, facing)
        kicker.pose(pose)
        tau = max(0.0, (t - W["contact"]) * pace)
        if t < W["contact"]:
            ball.location, ball.rotation_euler = rest, (0.0, -tilt, 0.0)
        else:
            ball.location = _beyond(flight, tau, F["seconds"] + F["afterS"])
            ball.rotation_euler = (0.0, -tilt + 2 * math.pi * F["spinRevS"] * tau, 0.0)
        trail_curve.bevel_factor_end = max(trail_start, min(1.0, tau / (F["seconds"] + F["afterS"])))
        for name, g in glows.items():
            g.show(t, show[name])
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (trail_curve, ("bevel_factor_end",)),
                              *[(g.obj, ("scale",)) for g in glows.values()], *cam.targets(), *kicker.targets()],
             cuts=cam.cuts())


def _beyond(flight, tau, end):
    """The ball's centre tau flight seconds after the kick, carrying on past the bar on the same
    ballistic path (Flight itself holds at its end) until end."""
    s, v, a = flight.start, flight.v0, flight.accel
    tau = min(tau, end)
    return [s[i] + v[i] * tau + 0.5 * a[i] * tau * tau for i in range(3)]


def _glows(snap_x, spot):
    G = CFG["glow"]
    mat = _emission("glow", G["color"], G["strength"])
    D = football.DIMENSIONS
    gx, ex = football.goal_line_x(), football.end_line_x()
    return {"fifty": Glow("glow 50", snap_x, snap_x + 2 * D["halfWidthM"], G["lineM"], mat, across=True),
            "hold": Glow("glow hold", spot[0], snap_x, G["widthM"], mat),
            "field": Glow("glow field", snap_x, gx, G["widthM"], mat),
            "endZone": Glow("glow end zone", gx, ex, G["widthM"], mat)}


def _trail():
    T = CFG["trail"]
    curve = bpy.data.curves.new("trail", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = T["radiusM"]
    curve.bevel_resolution = 3
    curve.bevel_factor_mapping_start = curve.bevel_factor_mapping_end = "SEGMENTS"
    curve.bevel_factor_end = 0.0
    curve.materials.append(_emission("trail", T["color"], T["strength"]))
    mesh.link(bpy.data.objects.new("trail", curve))
    return curve


def _trace(curve, flight, seconds):
    """The trail's path: the ball's centre at even flight times, so bevel_factor_end = time fraction."""
    n = CFG["flight"]["trailSamples"]
    spline = curve.splines.new("POLY")
    spline.points.add(n)
    for i, p in enumerate(spline.points):
        p.co = (*_beyond(flight, seconds * i / n, seconds), 1.0)
