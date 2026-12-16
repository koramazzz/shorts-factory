"""Wilt Chamberlain's 100-point game (Hershey, 2 March 1962), recreated with generic faceless
figures on the 1962 court (12 ft lane, no three-point line). The lights come up on the shooter at
the free-throw line; the camera finds the tallest figure on the floor; two close shots drop for the
quarter totals; an underhand free throw arcs in; the 100th point falls through the net in slow
motion and fans run onto the floor; then the hall dims to a sheet of paper reading 100 and goes
dark, so the loop restarts as the lights come up again.

Every action is timed to a spoken word (CFG "words": scene id and phrase). Positions are metres on
the basketball kit's court, the +Y basket at the far end of the action."""
import math

import bpy

from lib import camera, lighting, mesh, poses, rig
from lib.figure import Figure
from lib.motion import Bounce, Flight, ease, lerp, lerp3
from lib.nodes import material
from lib.timing import progress
from sports import basketball as bb

CFG = {
    "rules": "nba1962",
    "wilt": {"height": 2.16, "kit": (0.55, 0.55, 0.53)},        # 7 ft 1 in; a plain light kit
    "defenders": [{"height": 1.98, "kit": (0.05, 0.055, 0.07)}, {"height": 2.03, "kit": (0.05, 0.055, 0.07)}],
    "fans": {"count": 8, "height": (1.66, 1.86), "kits": [(0.16, 0.11, 0.07), (0.07, 0.08, 0.11), (0.22, 0.21, 0.19),
                                                           (0.10, 0.10, 0.10), (0.18, 0.06, 0.05), (0.06, 0.10, 0.07)],
             "fromX": 9.6, "spreadY": (8.0, 13.2), "ringM": (1.1, 2.6), "runS": 2.4, "strideHz": 2.6, "seed": 1962},
    "gravity": 9.81,
    # (scene, phrase[, at its end]) of every moment the animation follows; "@<scene>" is a scene's start
    "words": {
        "push": ("hook", "never on"), "date": ("place", "March"), "wilt": ("place", "Wilt"), "minutes": ("place", "48"),
        "shot1": ("quarters", "23"), "pass": ("quarters", "41"), "shot2": ("quarters", "69"),
        "ftSwing": ("freethrows", "Tonight"), "ftRelease": ("freethrows", "underhand", True),
        "ftIn": ("freethrows", "makes", True), "lastRelease": ("hundred", "short"), "make100": ("hundred", "100"),
        "fans": ("hundred", "Fans"), "radio": ("proof", "radio"), "photo": ("proof", "photo"),
        "closest": ("record", "closest"), "dark": ("loop", "and still"),
    },
    # where everyone stands in each scene: (x, y, facing degrees; 180 faces the +Y basket)
    "spots": {
        "hook": {"wilt": (0.0, 8.25, 180), "d0": (2.15, 10.9, 90), "d1": (-2.15, 10.1, -90)},
        "place": {"wilt": (-1.25, 10.9, 150), "d0": (-0.55, 11.7, -30), "d1": (1.4, 9.6, 200)},
        "quarters": {"wilt": (-1.25, 10.9, 160), "d0": (-0.6, 11.75, -20), "d1": (1.5, 10.2, 200)},
        "freethrows": {"wilt": (0.0, 8.25, 180), "d0": (2.15, 10.9, 90), "d1": (-2.15, 10.1, -90)},
        "hundred": {"wilt": (0.75, 11.35, 200), "d0": (0.1, 12.05, 20), "d1": (-1.3, 10.6, 160)},
    },
    "jump": {"heightM": 0.55, "loadS": 0.35, "airS": 0.6},
    # each made shot: its motion ("jump" or "underhand"), when the ball leaves the hands (a moment,
    # plus a delay for a jump's crouch and rise), the wind-up's start for an underhand, its real
    # seconds in the air and, with "arrive", the moment it must drop in (shown in slow motion to fit)
    "shots": [
        {"name": "shot1", "move": "jump", "release": "shot1", "flightS": 0.75},
        {"name": "shot2", "move": "jump", "release": "shot2", "flightS": 0.75},
        {"name": "free", "move": "underhand", "windup": "ftSwing", "release": "ftRelease", "flightS": 1.05, "arrive": "ftIn"},
        {"name": "last", "move": "jump", "release": "lastRelease", "flightS": 0.7, "arrive": "make100"},
    ],
    # who has the ball from each moment on: "hands" (Wilt holds it), a shot's name, "pass" or "rest"
    "ball": [("start", "hands"), ("shot1", "shot1"), ("pass", "pass"), ("passEnd", "hands"), ("shot2", "shot2"),
             ("@freethrows", "hands"), ("free", "free"), ("@hundred", "hands"), ("last", "last"), ("photo", "rest")],
    "passS": 0.7,
    "drop": {"restitution": 0.62, "grip": 0.35, "netDrag": 0.25},
    "swish": {"stretch": 0.16, "squeeze": 0.10, "hz": 5.0, "decayS": 0.35},
    "holdReachM": 0.16,           # ball centre beyond the wrists, along the forearms
    "lights": {"low": 0.08, "upS": 1.6, "dimTo": 0.35, "dimS": 2.5, "darkS": 2.2, "pool": 0.9},
    "paper": {"sizeM": (0.216, 0.279), "at": (0.0, 0.0), "turnDeg": 12, "ink": (0.02, 0.02, 0.025),
              "color": (0.78, 0.77, 0.72), "text": "100", "textM": 0.1, "ballAt": (0.34, 0.26)},
    "fStop": 2.8,
    # camera keys: (moment, offset s, eye, look, vertical fov, cut); a look of "ball" or "wilt"
    # follows that object; a cut jumps to the key instead of easing in from the one before
    "camera": [
        ("start", 0.0, (9.5, -3.0, 9.0), (0.0, 9.5, 1.2), 46, True),
        ("push", 0.0, (6.5, 1.5, 5.2), (0.0, 9.6, 1.4), 40, False),
        ("@place", 0.0, (5.0, 6.0, 4.4), (0.0, 9.8, 1.3), 40, False),
        ("date", 0.0, (6.8, 4.0, 0.55), (-0.6, 10.8, 1.5), 44, True),
        ("wilt", 0.0, (2.3, 6.8, 1.15), (-1.1, 10.8, 1.25), 38, False),
        ("minutes", 0.0, (3.0, 6.2, 3.6), (-0.8, 11.0, 1.4), 44, False),
        ("@quarters", 0.0, (-3.6, 15.2, 1.0), (-0.8, 11.3, 2.2), 52, True),
        ("pass", 0.0, (-6.0, 9.6, 2.4), (-0.5, 11.6, 2.0), 46, True),
        ("shot2", 0.0, (-5.2, 8.0, 3.0), (-0.5, 11.6, 2.2), 46, False),
        ("@freethrows", 0.0, (2.2, 3.4, 1.3), (0.1, 9.4, 1.5), 46, True),
        ("ftSwing", 0.0, (1.6, 4.2, 1.5), (0.15, 10.0, 2.1), 52, False),
        ("ftIn", 0.6, (1.3, 4.8, 1.9), (0.1, 11.2, 2.6), 50, False),
        ("@hundred", 0.0, (2.6, 8.6, 0.6), (0.4, 11.6, 2.0), 46, True),
        ("lastRelease", 0.0, (0.9, 13.6, 0.9), "ball", 48, True),
        ("make100", 0.4, (0.6, 13.4, 1.1), (0.0, 12.73, 2.6), 54, False),
        ("fans", 0.0, (6.5, 4.5, 3.4), (0.0, 10.8, 1.0), 50, True),
        ("@proof", 0.0, (6.5, 4.5, 3.4), (0.0, 10.8, 1.0), 50, False),
        ("radio", 1.5, (2.0, 4.0, 15.0), (0.0, 10.5, 0.0), 50, False),
        ("photo", 0.0, (0.05, -0.62, 0.8), (0.04, 0.06, 0.0), 40, True),
        ("closest", 0.0, (0.05, -0.5, 1.35), (0.04, 0.14, 0.0), 40, False),     # paper low, under the bars
        ("@loop", 0.0, (0.05, -0.45, 1.7), (0.04, 0.16, 0.0), 40, False),
    ],
    "poses": {
        "stand": {"shoulder_l": (5, -8, 0), "shoulder_r": (5, 8, 0), "elbow_l": (-15, 0, 0), "elbow_r": (-15, 0, 0)},
        "hold": {"shoulder_l": (-35, 0, 0), "shoulder_r": (-35, 0, 0), "elbow_l": (-85, 0, 0), "elbow_r": (-85, 0, 0),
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
        "cheer": {"shoulder_l": (-165, -20, 0), "shoulder_r": (-165, 20, 0), "elbow_l": (-25, 0, 0), "elbow_r": (-25, 0, 0)},
        "stride": {"hip": 38.0, "knee": (20.0, 75.0), "shoulder": 35.0, "elbow": -70.0, "lean": 12.0},
    },
}

HIDDEN = (0.0, 0.0, -50.0)        # where a figure or prop waits before its moment, under the floor


# ---- time ----

def moments(timing):
    """Video second of every CFG moment, plus each scene's start (by scene id), the start and end."""
    m = {k: timing.at(w[1], w[0], end=len(w) > 2 and w[2]) for k, w in CFG["words"].items()}
    m.update({f"@{sid}": timing.scene(sid)[0] for sid in timing.scenes})
    m["start"], m["end"] = 0.0, timing.total
    return m


def scene_at(timing, t):
    return [sid for sid in timing.scenes if timing.scene(sid)[0] <= t][-1]


# ---- set and props ----

def paper():
    """A sheet of letter paper on the floor with '100' written on it, hidden until its moment."""
    P = CFG["paper"]
    w, h = P["sizeM"]
    sheet = mesh.mesh_object("paper", [(-w / 2, -h / 2, 0.001), (w / 2, -h / 2, 0.001), (w / 2, h / 2, 0.001),
                                       (-w / 2, h / 2, 0.001)], [(0, 1, 2, 3)],
                             material("paper", lambda g: g.principled(Base_Color=P["color"] + (1,), Roughness=0.9)))
    text = bpy.data.curves.new("paper text", "FONT")
    text.body, text.size, text.align_x, text.align_y = P["text"], P["textM"], "CENTER", "CENTER"
    text.materials.append(material("ink", lambda g: g.principled(Base_Color=P["ink"] + (1,), Roughness=0.6)))
    ink = mesh.link(bpy.data.objects.new("paper text", text))
    ink.parent, ink.location = sheet, (0.0, 0.0, 0.002)
    sheet.rotation_euler = (0.0, 0.0, math.radians(P["turnDeg"]))
    return sheet


def fans(rand):
    F = CFG["fans"]
    out = []
    for i in range(F["count"]):
        f = Figure(f"fan {i}", height=lerp(*F["height"], rand()), kit=F["kits"][i % len(F["kits"])])
        side = 1 if i % 2 else -1
        start = (side * F["fromX"], lerp(*F["spreadY"], rand()), 0.0)
        a, r = rand() * 2 * math.pi, lerp(*F["ringM"], rand())
        out.append({"fig": f, "from": start, "to": (r * math.cos(a), r * math.sin(a)), "delay": rand() * 0.6})
    return out


def _rng(seed):
    s = seed

    def rand():
        nonlocal s
        s = (s * 1664525 + 1013904223) % 2 ** 32
        return s / 2 ** 32

    return rand


# ---- motion pieces ----

def hand_ball(fig):
    """Where the ball sits when this figure holds it: between the wrists, a little past them."""
    wl, wr = fig.position("wrist_l"), fig.position("wrist_r")
    el, er = fig.position("elbow_l"), fig.position("elbow_r")
    mid = [(a + b) / 2 for a, b in zip(wl, wr)]
    fore = [(a + b) / 2 - (c + d) / 2 for a, b, c, d in zip(wl, wr, el, er)]
    n = math.sqrt(sum(v * v for v in fore)) or 1.0
    return [m + v / n * CFG["holdReachM"] for m, v in zip(mid, fore)]


def jump_pose(k):
    """Jump shot, k in 0..1 over load, flight and landing: crouch, rise to the release, come down."""
    P = CFG["poses"]
    if k < 0.3:
        return poses.mix(P["hold"], P["load"], ease(k / 0.3))
    if k < 0.6:
        return poses.mix(P["load"], P["release"], ease((k - 0.3) / 0.3))
    return poses.mix(P["release"], P["stand"], ease((k - 0.6) / 0.4))


def under_pose(k):
    """Underhand free throw: dip with the ball low between the knees, then swing it up and out."""
    P = CFG["poses"]
    if k < 0.5:
        return poses.mix(P["hold"], P["underLow"], ease(k / 0.5))
    if k < 0.8:
        return poses.mix(P["underLow"], P["underRelease"], ease((k - 0.5) / 0.3))
    return poses.mix(P["underRelease"], P["stand"], ease((k - 0.8) / 0.2))


def run_pose(phase, k_cheer):
    """A running stride at this phase (radians), blending into arms-up cheering as k_cheer goes to 1."""
    S, P = CFG["poses"]["stride"], CFG["poses"]
    s = math.sin(phase)
    stride = {"hip_l": (-S["hip"] * s, 0, 0), "hip_r": (S["hip"] * s, 0, 0),
              "knee_l": (lerp(*S["knee"], max(0.0, -s)), 0, 0), "knee_r": (lerp(*S["knee"], max(0.0, s)), 0, 0),
              "shoulder_l": (S["shoulder"] * s, -8, 0), "shoulder_r": (-S["shoulder"] * s, 8, 0),
              "elbow_l": (S["elbow"], 0, 0), "elbow_r": (S["elbow"], 0, 0), "waist": (S["lean"], 0, 0)}
    return poses.mix(stride, P["cheer"], k_cheer)


class Shot:
    """One made shot: the ball leaves start at `release`, reaches the ring's centre after flightS
    real seconds, shown `slow` times slower, then drops through the net and bounces."""

    def __init__(self, release, start, flight_s, slow):
        g, end = CFG["gravity"], bb.basket_center()
        self.release, self.slow = release, slow
        self.flight = Flight(start, end, (0.0, 0.0, -g), flight_s)
        self.made = release + flight_s * slow
        D = CFG["drop"]
        v_net = [(v + a * flight_s) * D["netDrag"] for v, a in zip(self.flight.v0, (0.0, 0.0, -g))]
        self.drop = Bounce(end, v_net, bb.DIMENSIONS["ballDiameterM"] / 2, D["restitution"], D["grip"], g)

    def at(self, t):
        if t < self.made:
            return self.flight.at((t - self.release) / self.slow)
        return self.drop.at((t - self.made) / self.slow)


def shot_plan(m):
    """Per shot: (name, move, wind-up start, release, real flight seconds, slow-motion factor)."""
    J = CFG["jump"]
    rise = J["loadS"] + J["airS"] * 0.45            # crouch, then the release near the top of the jump
    plan = []
    for s in CFG["shots"]:
        if s["move"] == "jump":
            release = m[s["release"]] + (0.0 if "arrive" in s else rise)
            windup = release - rise
        else:
            windup, release = m[s["windup"]], m[s["release"]]
        slow = max(1.0, (m[s["arrive"]] - release) / s["flightS"]) if "arrive" in s else 1.0
        plan.append((s["name"], s["move"], windup, release, s["flightS"], slow))
    return plan


def swish(t, made):
    """Net (x, y, z) scale a moment after a made shot: it stretches down and narrows, then settles."""
    S = CFG["swish"]
    if t < made:
        return (1.0, 1.0, 1.0)
    d = t - made
    k = math.exp(-d / S["decayS"]) * math.cos(2 * math.pi * S["hz"] * d)
    return (1 - S["squeeze"] * k, 1 - S["squeeze"] * k, 1 + S["stretch"] * k)


def camera_at(keys, t, resolve):
    """(eye, look, fov) at t from keys [(time, eye, look, fov, cut)], easing between keys unless the
    later one is a cut; resolve turns a named look into a point."""
    i = max([j for j, k in enumerate(keys) if k[0] <= t] or [0])
    t0, e0, l0, f0, _ = keys[i]
    if i + 1 < len(keys) and not keys[i + 1][4]:
        t1, e1, l1, f1, _ = keys[i + 1]
        k = ease(progress(t, t0, t1))
        return lerp3(e0, e1, k), lerp3(resolve(l0), resolve(l1), k), lerp(f0, f1, k)
    return list(e0), resolve(l0), f0


# ---- build ----

def build(timing):
    m = moments(timing)
    nets = bb.court(CFG["rules"])
    lamps = lighting.indoor_arena()
    watts = [lamp.data.energy for lamp in lamps]
    ball = bb.ball()
    sheet = paper()
    wilt = Figure("wilt", height=CFG["wilt"]["height"], kit=CFG["wilt"]["kit"])
    defenders = [Figure(f"defender {i}", height=d["height"], kit=d["kit"]) for i, d in enumerate(CFG["defenders"])]
    crowd = fans(_rng(CFG["fans"]["seed"]))
    focus = mesh.link(bpy.data.objects.new("focus", None))
    cam = camera.create(focus=focus, fstop=CFG["fStop"])

    P, L, J = CFG["poses"], CFG["lights"], CFG["jump"]
    plan = shot_plan(m)
    m.update({name: release for name, _, _, release, _, _ in plan})
    m["passEnd"] = m["pass"] + CFG["passS"]
    keys = sorted((m[name] + dt, eye, look, fov, cut) for name, dt, eye, look, fov, cut in CFG["camera"])
    phases = [(m[at], holder) for at, holder in CFG["ball"]]
    r = bb.DIMENSIONS["ballDiameterM"] / 2
    rest_ball = (CFG["paper"]["at"][0] + CFG["paper"]["ballAt"][0], CFG["paper"]["at"][1] + CFG["paper"]["ballAt"][1], r)
    freeze = m["@proof"]                 # from here on the figures hold still
    shots = {}                           # each made the frame it is released, from where the hands are then
    pass_flight = []

    def place_cast(sid):
        spots = CFG["spots"].get(sid, CFG["spots"]["hundred"])
        x, y, f = spots["wilt"]
        wilt.place((x, y, 0.0), f)
        for d, key in zip(defenders, ("d0", "d1")):
            x, y, f = spots[key]
            d.place((x, y, 0.0), f)

    def shot_motion(t):
        """(move, k) of the shot motion under way at t (k: 0..1 through it), or None."""
        for _, move, windup, release, _, _ in plan:
            span = (release - windup) / (0.6 if move == "jump" else 0.8)   # where each motion lets go
            if windup <= t <= windup + span:
                return move, (t - windup) / span
        return None

    def holder(t):
        return [h for at, h in phases if at <= t][-1]

    def pose_wilt(t):
        motion = shot_motion(t)
        lift = 0.0
        if motion and motion[0] == "underhand":
            wilt.pose(under_pose(motion[1]))
        elif motion:
            wilt.pose(jump_pose(motion[1]))
            lift = J["heightM"] * math.sin(math.pi * progress(motion[1], 0.3, 0.75))
        else:
            wilt.pose(P["hold"] if holder(t) == "hands" else P["stand"])
        x, y, _ = wilt.root.location
        wilt.root.location = (x, y, lift)

    def pose_defenders(t, sid):
        motion = shot_motion(t)
        k = math.sin(math.pi * motion[1]) if motion and motion[0] == "jump" else 0.0
        for d in defenders:
            d.pose(P["lane"] if sid in ("hook", "freethrows") else poses.mix(P["guard"], P["contest"], k))

    def ball_at(t):
        h = holder(t)
        if h == "hands":
            return hand_ball(wilt)
        if h == "rest":
            return rest_ball
        if h == "pass":
            if not pass_flight:
                pass_flight.append(Flight(shots["shot1"].at(t), hand_ball(wilt), (0, 0, -CFG["gravity"]), CFG["passS"]))
            return pass_flight[0].at(t - m["pass"])
        if h not in shots:
            name, _, _, release, flight_s, slow = next(p for p in plan if p[0] == h)
            shots[h] = Shot(release, hand_ball(wilt), flight_s, slow)
        return shots[h].at(t)

    def lights(t):
        up = lerp(L["low"], 1.0, ease(progress(t, 0.0, L["upS"])))
        dim = lerp(1.0, L["dimTo"], ease(progress(t, m["radio"], m["radio"] + L["dimS"])))
        dark = lerp(1.0, L["low"], ease(progress(t, m["dark"], min(m["dark"] + L["darkS"], m["end"]))))
        return up * dim * dark

    def pose_fans(t, hidden):
        F = CFG["fans"]
        for f in crowd:
            fig, go = f["fig"], m["fans"] + f["delay"]
            if hidden or t < go:
                fig.place(HIDDEN)
                continue
            run = progress(t, go, go + F["runS"])
            (x0, y0, _), (wx, wy, _) = f["from"], wilt.root.location
            x1, y1 = wx + f["to"][0], wy + f["to"][1]
            fig.place((lerp(x0, x1, ease(run)), lerp(y0, y1, ease(run)), 0.0),
                      math.degrees(math.atan2(x1 - x0, -(y1 - y0))))
            fig.pose(run_pose(2 * math.pi * F["strideHz"] * (t - go), ease(progress(run, 0.8, 1.0))))

    def update(t):
        tt = min(t, freeze)
        sid = scene_at(timing, tt)
        place_cast(sid)
        pose_wilt(tt)
        pose_defenders(tt, sid)
        pose_fans(tt, hidden=t >= m["photo"])
        ball.location = ball_at(tt) if t < m["photo"] else rest_ball
        ball.rotation_euler = (tt * 6.0, 0.0, tt * 1.5)
        sheet.location = (*CFG["paper"]["at"], 0.0) if t >= m["photo"] else HIDDEN
        made = [s.made for s in shots.values() if s.made <= tt]
        nets[1].scale = swish(tt, max(made)) if made else (1.0, 1.0, 1.0)
        k = lights(t)
        for lamp, w in zip(lamps, watts):
            lamp.data.energy = w * k
        named = {"ball": list(ball.location), "wilt": wilt.position("neck")}
        eye, look, fov = camera_at(keys, t, lambda p: named[p] if isinstance(p, str) else list(p))
        camera.aim(cam, eye, look, fov)
        focus.location = look

    targets = [(ball, ("location", "rotation_euler")), (sheet, ("location",)), (nets[1], ("scale",)), cam, cam.data,
               (focus, ("location",)), *[(lamp.data, ("energy",)) for lamp in lamps],
               *wilt.targets(), *[t for d in defenders for t in d.targets()],
               *[t for f in crowd for t in f["fig"].targets()]]
    cuts = [k[0] for k in keys if k[4] and k[0] > 0]      # every camera cut; the cast moves only on these
    rig.bake(timing, update, targets, cuts)
