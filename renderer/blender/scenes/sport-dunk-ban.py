"""sport-dunk-ban: the dunk a rule took away from one man, and the hook shot he answered with.

Both moves are at the +Y basket and run on one clock (seconds; 0 = the ball goes through the ring for a
dunk, leaves his hand for a hook). The dunk's right hand is driven to the rim, so it meets it exactly."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, lerp, lerp3
from lib.timing import progress
from sports import basketball as bb

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.16, 0.17, 0.18)
CFG = {
    "gravityMs2": 9.81, "starM": 2.18, "menM": 2.00, "refM": 1.85,
    # the dunk: where he takes off and lands (metres from the point under the basket: x, y toward the baseline), his jump and its times
    "dunk": {"guard": (1.15, 0.45), "off": (0.55, -1.60), "under": (0.22, -0.48), "land": (0.10, -0.62), "jumpM": 0.68, "leaveS": -0.42, "hangS": 0.22, "landS": 0.55, "runMs": 4.2,
             "handUpM": 0.17, "ballOutM": 0.16,
             "body": {**poses.STAND, "waist": (6, 0, 10), "shoulder_l": (-60, -30, 0), "elbow_l": (-50, 0, 0), "hip_l": (-52, 0, 0), "knee_l": (78, 0, 0), "hip_r": (-8, 0, 0), "knee_r": (30, 0, 0),
                      "ankle_l": (30, 0, 0), "ankle_r": (34, 0, 0), "fingers_r": (50, 30, 0)}},
    # the hook: side on to the basket, the right arm sweeping up from the hip and over his head
    "hook": {"at": (-2.0, -1.9), "guard": (-1.15, -1.45), "jumpM": 0.22, "guardJumpM": 0.30, "airS": 0.80, "startS": -0.75, "armM": 0.80, "sweepDeg": (-65.0, 78.0), "turnDeg": 90.0,
             "body": {**poses.STAND, "waist": (0, 0, 0), "shoulder_l": (-40, -52, 0), "elbow_l": (-70, 0, 0), "hip_r": (-58, 6, 0), "knee_r": (86, 0, 0), "ankle_l": (28, 0, 0), "fingers_r": (28, 20, 0)}},
    "ref": {"at": (-2.3, -2.6), "hz": 1.3, "waveDeg": 34.0, "arms": {**poses.STAND, "shoulder_l": (-62, 0, 0), "shoulder_r": (-62, 0, 0), "elbow_l": (-34, 0, 0), "elbow_r": (-34, 0, 0)}},
    "shrug": {**poses.STAND, "shoulder_l": (-22, -36, 0), "shoulder_r": (-22, 36, 0), "elbow_l": (-78, 0, 0), "elbow_r": (-78, 0, 0)},
    "others": [{"at": (3.6, -3.6), "kit": BLUE}, {"at": (-3.9, -4.4), "kit": BLUE}, {"at": (2.4, -5.4), "kit": BLUE}],
    "huddleM": 0.80,
    "takes": [
        {"when": ("scene", "hook"), "play": "dunk"}, {"when": ("word", "For 9", "hook"), "play": "wave"}, {"when": ("scene", "star"), "play": "dunk"}, {"when": ("scene", "ban"), "play": "wave"},
        {"when": ("scene", "why"), "play": "dunk"}, {"when": ("scene", "answer"), "play": "hook"}, {"when": ("scene", "titles"), "play": "cheer"}, {"when": ("scene", "record"), "play": "hook"},
        {"when": ("scene", "close"), "play": "hook"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.75}, {"when": ("word", "ball", "hook", 0.1), "v": 0.0}, {"when": ("word", "0 points", "hook"), "v": 0.28}, {"when": ("word", "For 9", "hook", -0.001), "v": 1.3, "hold": True},
        {"when": ("scene", "star"), "v": -1.3, "cut": True}, {"when": ("word", "7 feet", "star"), "v": -0.45}, {"when": ("word", "wins", "star"), "v": 0.05}, {"when": ("sceneEnd", "star"), "v": 1.6},
        {"when": ("scene", "why"), "v": -0.42, "cut": True}, {"when": ("sceneEnd", "why"), "v": 0.12},
        {"when": ("scene", "answer"), "v": -1.6, "cut": True}, {"when": ("word", "1 hand", "answer"), "v": -0.72}, {"when": ("word", "where", "answer"), "v": -0.05}, {"when": ("sceneEnd", "answer"), "v": 1.5},
        {"when": ("scene", "record"), "v": -1.4, "cut": True}, {"when": ("word", "Kareem", "record", 0.3), "v": 0.0}, {"when": ("word", "For almost", "record", -0.001), "v": 1.4, "hold": True},
        {"when": ("word", "For almost", "record"), "v": -1.0, "cut": True}, {"when": ("sceneEnd", "record"), "v": 1.5},
        {"when": ("scene", "close"), "v": -0.9, "cut": True}, {"when": ("sceneEnd", "close"), "v": 1.2},
    ],
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.8, "radiusM": 0.026, "samples": 60},
    "fStop": 5.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "rim", "eye": (3.6, -3.2, 1.5), "look": (0.35, -0.8, 2.20), "fov": 50.0},
        {"when": ("word", "For 9", "hook", -0.001), "on": "rim", "eye": (3.1, -3.4, 1.4), "look": (0.20, -0.6, 2.35), "fov": 50.0},
        {"when": ("word", "For 9", "hook"), "on": "ref", "eye": (0.6, -3.1, 1.5), "look": (0.0, 0.0, 1.35), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "ref", "eye": (0.4, -2.6, 1.5), "look": (0.0, 0.0, 1.38), "fov": 42.0},
        {"when": ("scene", "star"), "on": "rim", "eye": (-3.3, -4.4, 1.2), "look": (0.35, -1.3, 1.85), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "star"), "on": "rim", "eye": (-3.0, -3.6, 1.2), "look": (0.20, -0.7, 2.10), "fov": 50.0},
        {"when": ("scene", "ban"), "on": "ref", "eye": (1.9, -3.4, 1.4), "look": (0.35, 0.3, 1.40), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "ban"), "on": "ref", "eye": (1.5, -3.0, 1.4), "look": (0.30, 0.3, 1.42), "fov": 44.0},
        {"when": ("scene", "why"), "on": "rim", "eye": (1.15, 0.05, 3.75), "look": (0.15, -0.75, 2.75), "fov": 62.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "rim", "eye": (1.05, 0.0, 3.70), "look": (0.10, -0.45, 2.85), "fov": 60.0},
        {"when": ("scene", "answer"), "on": "rim", "eye": (-3.2, -5.4, 1.3), "look": (-1.5, -1.7, 1.65), "fov": 48.0, "cut": True},
        {"when": ("word", "where", "answer"), "on": "rim", "eye": (-2.6, -5.6, 1.2), "look": (-1.45, -1.6, 1.95), "fov": 50.0},
        {"when": ("sceneEnd", "answer"), "on": "rim", "eye": (-2.6, -5.8, 1.2), "look": (-0.9, -1.0, 2.20), "fov": 52.0},
        {"when": ("scene", "titles"), "on": "rim", "eye": (2.6, -6.9, 0.8), "look": (0.0, -3.0, 1.60), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "titles"), "on": "rim", "eye": (1.8, -6.9, 0.8), "look": (0.0, -3.0, 1.65), "fov": 48.0},
        {"when": ("scene", "record"), "on": "rim", "eye": (-5.4, -3.6, 1.4), "look": (-1.55, -1.6, 1.85), "fov": 48.0, "cut": True},
        {"when": ("word", "For almost", "record", -0.001), "on": "rim", "eye": (-5.2, -3.9, 1.3), "look": (-1.1, -1.3, 2.10), "fov": 48.0},
        {"when": ("word", "For almost", "record"), "on": "rim", "eye": (-2.0, -6.2, 1.5), "look": (-1.2, -1.4, 2.00), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "record"), "on": "rim", "eye": (-1.4, -6.2, 1.4), "look": (-0.8, -1.0, 2.20), "fov": 50.0},
        {"when": ("scene", "close"), "on": "rim", "eye": (-3.6, -5.0, 0.9), "look": (-1.55, -1.7, 1.90), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "rim", "eye": (-3.0, -5.6, 0.9), "look": (-1.0, -1.2, 2.15), "fov": 50.0},
    ],
    "away": (0.0, 40.0), "hide": (0.0, 0.0, -50.0),
}


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


def build(timing):
    nets = bb.court("nba1962")
    lighting.indoor_arena()
    ball, rim, P = bb.ball(), bb.basket_center(1), bb.POSES
    D, H, R, T = (CFG[k] for k in ("dunk", "hook", "ref", "trail"))
    star, guard, ref = Figure("star", CFG["starM"], BLUE, outfit=bb.OUTFIT), Figure("guard", CFG["menM"], DARK, outfit=bb.OUTFIT), Figure("referee", CFG["refM"], GREY)
    others = [Figure(f"other {i}", CFG["menM"] - 0.03 * i, o["kit"], outfit=bb.OUTFIT) for i, o in enumerate(CFG["others"])]
    g = (0.0, 0.0, -CFG["gravityMs2"])

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    off, under, land = (floor(D[k]) for k in ("off", "under", "land"))
    way = _toward(off, under)
    run = Vector((*way, 0.0)).normalized()

    def put_away(*figs):
        for i, fig in enumerate(figs):
            bb.stand(fig, (CFG["away"][0] + 1.2 * i, CFG["away"][1]), (0, -1), poses.STAND)

    def watching(at):
        for fig, o in zip(others, CFG["others"]):
            bb.stand(fig, floor(o["at"]), _toward(floor(o["at"]), at), poses.STAND)

    def dunk(t, tau):
        """The run-up, the leap, the ball put down through the ring, and the landing."""
        put_away(ref)
        watching(rim)
        stand_at = floor(D["guard"])
        bb.stand(guard, stand_at, _toward(stand_at, off), poses.mix(P["guard"], P["contest"], ease(progress(tau, -0.3, 0.0)) - ease(progress(tau, 0.3, 0.7))), 0.18 * math.sin(math.pi * progress(tau, -0.25, 0.3)))
        air = progress(tau, D["leaveS"], D["landS"])
        if air <= 0:
            m = D["runMs"] * (D["leaveS"] - tau)
            here = (off[0] - run.x * m, off[1] - run.y * m)
            bb.stand(star, here, way, poses.onto(poses.sprint(-m / poses.STRIDE_M), {j: P["hold"][j] for j in ("shoulder_l", "shoulder_r", "elbow_l", "elbow_r")}, 0.85))
            return bb.in_hands(star)
        here = lerp3((*off, 0), (*under, 0), progress(tau, D["leaveS"], -0.02))
        here = lerp3(here, (*land, 0), ease(progress(tau, D["hangS"], D["landS"])))
        up = math.sin(0.5 * math.pi * progress(tau, D["leaveS"], -0.05)) if tau < D["hangS"] else 1.0 - progress(tau, D["hangS"], D["landS"]) ** 2
        body = poses.mix(poses.mix(P["hold"], D["body"], ease(progress(tau, D["leaveS"], D["leaveS"] + 0.2))), poses.STAND, ease(progress(tau, D["hangS"] + 0.1, D["landS"] + 0.3)))
        bb.stand(star, here[:2], way, body, D["jumpM"] * up)
        drive = ease(progress(tau, D["leaveS"], -0.10)) * (1.0 - ease(progress(tau, D["hangS"], D["landS"])))
        top = Vector(rim) + Vector((0.0, 0.0, D["handUpM"] + 0.16 * (1.0 - ease(progress(tau, -0.10, 0.02))))) - run * 0.16
        star.reach("_r", Vector(star.position("wrist_r")).lerp(top, drive), (1.0, -0.2, -0.2))
        if tau < 0:
            palm = Vector(star.position("wrist_r")) + run * 0.13 + Vector((0.0, 0.0, 0.05))
            return list(Vector(bb.in_hands(star)).lerp(palm, drive))
        return bb.through_net(1, tau)

    hook_at, guard_at = floor(H["at"]), floor(H["guard"])
    side = Vector((*_toward(hook_at, rim), 0.0)).normalized()                      # toward the basket: his left shoulder points there
    face = (side.y, -side.x)

    def hooked(tau):
        """He turns side on to the basket and swings the ball up over his head at arm's length; returns the ball."""
        k = progress(tau, H["startS"], 0.0)
        lift = H["jumpM"] * math.sin(math.pi * progress(tau, -0.22, 0.40))
        after = ease(progress(tau, 0.35, 0.9))
        bb.stand(star, hook_at, face, poses.mix(poses.mix(P["hold"], H["body"], ease(2.2 * k)), poses.STAND, after), lift)
        swing = ease(k) if tau < 0 else 1.0 + 0.25 * ease(progress(tau, 0.0, 0.3))
        a = math.radians(lerp(*H["sweepDeg"], swing))
        shoulder = Vector(star.position("shoulder_r"))
        out = -side * math.cos(a) + Vector((0.0, 0.0, 1.0)) * math.sin(a)              # from out to his right, up and over
        held = ease(progress(k, 0.10, 0.45)) * (1.0 - after)
        wrist = shoulder + out * H["armM"] * 0.62
        star.reach("_r", Vector(star.position("wrist_r")).lerp(wrist, held), tuple(-side))
        hand = Vector(star.position("wrist_r")) + out * 0.17
        return Vector(bb.in_hands(star)).lerp(hand, held)

    shot = Flight(list(hooked(0.0)), rim, g, H["airS"])
    trail = draw.trail("the hook", shot.at, H["airS"], T["samples"], T["radiusM"], draw.glow("trail", T))

    def hook(t, tau):
        put_away(ref)
        watching(hook_at)
        bb.stand(guard, guard_at, _toward(guard_at, hook_at), poses.mix(P["guard"], P["contest"], ease(progress(tau, -0.35, 0.0))), H["guardJumpM"] * math.sin(math.pi * progress(tau, -0.15, 0.45)))
        held = hooked(tau)
        return list(held) if tau < 0 else shot.at(tau) if tau < shot.seconds else bb.through_net(1, tau - shot.seconds)

    def wave(t, tau):
        """The referee crosses his arms over and over: no basket."""
        at = floor(R["at"])
        watching(at)
        put_away(guard)
        swing = R["waveDeg"] * math.sin(2 * math.pi * R["hz"] * t)
        arms = {**R["arms"], "shoulder_l": (-62, 0, swing - 12), "shoulder_r": (-62, 0, 12 - swing)}
        bb.stand(ref, at, (0.12, -1.0), arms)
        here = (at[0] + 1.15, at[1] + 0.95)
        bb.stand(star, here, (-0.35, -1.0), CFG["shrug"])
        return CFG["hide"]

    def cheer(t, tau):
        """Champions: his whole side in a ring, arms up."""
        put_away(ref, guard)
        side = [star, *others]
        for i, fig in enumerate(side):
            a = 2 * math.pi * i / len(side) + 0.3
            hop = 0.10 * abs(math.sin(2 * math.pi * 1.1 * t + i))
            bb.stand(fig, floor((CFG["huddleM"] * math.cos(a), -3.0 + CFG["huddleM"] * math.sin(a))), (-math.cos(a), -math.sin(a)), poses.CELEBRATE, hop)
        return CFG["hide"]

    pictures = {"dunk": dunk, "hook": hook, "wave": wave, "cheer": cheer}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    clock = Track(timing, CFG["clock"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"rim": lambda: (*floor((0.0, 0.0)), 0.0), "ref": lambda: (*floor(R["at"]), 0.0)})
    through = {"dunk": 0.0, "hook": H["airS"]}

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        ball.location = pictures[play](t, tau)
        since = tau - through.get(play, math.inf)
        bb.swing(nets[1], since if since > 0 else None)
        draw.reveal(trail, 0.0, progress(tau, 0.0, shot.seconds) if play == "hook" and tau < shot.seconds + 0.3 else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location",)), (nets[1], ("scale",)), *cam.targets(), *draw.reveal_targets(trail), *[x for f in (star, guard, ref, *others) for x in f.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
