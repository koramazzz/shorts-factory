"""sport-own-basket: a man one rebound short who throws the ball at his own basket to get it.

The toss is one play on its own clock (seconds from when the ball leaves his hands) at the +Y basket: up
to the rim, off it and back into his hands. Then the other team's man runs into him."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, lerp3
from lib.timing import progress
from sports import basketball as bb

LIGHT, DARK = (0.55, 0.55, 0.53), (0.05, 0.055, 0.07)
CFG = {
    "gravityMs2": 9.81, "starM": 2.01, "foulerM": 1.96, "menM": 1.98,
    # the toss: from where (metres from the point under the basket: x, y toward the baseline), where on the rim it hits
    # (from the ring's centre), how long it is in the air each way, and where he catches it
    "toss": {"at": (0.55, -1.75), "jumpM": 0.12, "rim": (0.10, -0.27, 0.10), "upS": 0.62, "backS": 0.62, "catchAt": (0.35, -1.55), "reachS": 0.35, "downS": 0.4},
    # where he stands with the ball before it, his back to that basket
    "wait": {"at": (0.7, -4.6), "turnS": 0.55, "walkS": 0.9},
    # the foul: how he runs in, the moment he gets there (s after the toss), and how far it knocks the other man
    "foul": {"from": (-2.6, -6.6), "ms": 6.0, "hitS": 2.3, "gapM": 0.42, "knockM": (0.95, 0.45), "knockS": 0.55,
             "grab": {"waist": (26, 0, 0), "neck": (-14, 0, 0), "shoulder_l": (-78, 22, 0), "shoulder_r": (-78, -22, 0), "elbow_l": (-48, 0, 0), "elbow_r": (-48, 0, 0),
                      "hip_l": (-30, 0, 0), "knee_l": (42, 0, 0), "hip_r": (12, 0, 0), "knee_r": (24, 0, 0)},
             "reel": {"waist": (-14, 0, 22), "neck": (16, 0, 0), "hips": (-6, 0, 0), "hip_l": (-22, 0, 0), "knee_l": (34, 0, 0), "hip_r": (10, 0, 0), "knee_r": (20, 0, 0)}},
    "others": [{"at": (-4.6, -9.6), "kit": LIGHT}, {"at": (3.6, -10.4), "kit": DARK}, {"at": (-1.6, -12.0), "kit": DARK}, {"at": (5.2, -8.2), "kit": LIGHT}],
    "takes": [
        {"when": ("scene", "hook"), "play": "toss"}, {"when": ("word", "In", "hook"), "play": "wait"}, {"when": ("scene", "plan"), "play": "turn"},
        {"when": ("word", "throws", "plan", -0.35), "play": "toss"}, {"when": ("scene", "foul"), "play": "toss"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.85}, {"when": ("word", "but you", "hook"), "v": -0.5}, {"when": ("word", "own", "hook"), "v": 0.35}, {"when": ("word", "In", "hook", -0.001), "v": 0.95, "hold": True},
        {"when": ("scene", "stats"), "v": 0.0, "cut": True},
        {"when": ("word", "throws", "plan", -0.35), "v": -0.7, "cut": True}, {"when": ("word", "ball", "plan"), "v": 0.0}, {"when": ("word", "rim", "plan", 0.15), "v": 0.62},
        {"when": ("word", "catches", "plan", 0.1), "v": 1.24}, {"when": ("sceneEnd", "plan"), "v": 1.75, "hold": True},
        {"when": ("scene", "foul"), "v": 1.1, "cut": True}, {"when": ("word", "DeShawn", "foul"), "v": 1.7}, {"when": ("word", "fouls", "foul"), "v": 2.3}, {"when": ("sceneEnd", "foul"), "v": 3.4},
        {"when": ("scene", "rule"), "v": -0.8, "cut": True}, {"when": ("word", "In the NBA", "rule", -0.001), "v": 0.62, "hold": True},
        {"when": ("word", "In the NBA", "rule"), "v": -0.5, "cut": True}, {"when": ("word", "not a shot", "rule"), "v": 0.62}, {"when": ("word", "no", "rule"), "v": 1.24}, {"when": ("sceneEnd", "rule"), "v": 1.6},
        {"when": ("scene", "loop"), "v": -1.6, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -0.85},
    ],
    "trail": {"color": (1.0, 0.08, 0.04), "strength": 5.0, "alpha": 0.9, "radiusM": 0.028, "samples": 60},
    "spinRadS": 8.0, "fStop": 4.5,
    "camera": [
        {"when": ("scene", "hook"), "on": "rim", "eye": (3.3, -5.4, 1.3), "look": (0.35, -1.0, 2.05), "fov": 50.0},
        {"when": ("word", "In", "hook", -0.001), "on": "rim", "eye": (2.8, -4.9, 1.2), "look": (0.25, -0.7, 2.35), "fov": 50.0},
        {"when": ("word", "In", "hook"), "on": "man", "eye": (-1.4, -3.5, 1.6), "look": (0.0, 0.0, 1.20), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "man", "eye": (-1.2, -3.2, 1.6), "look": (0.0, 0.0, 1.25), "fov": 40.0},
        {"when": ("scene", "stats"), "on": "man", "eye": (1.9, -3.4, 1.3), "look": (0.0, 0.0, 1.15), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "stats"), "on": "man", "eye": (1.3, -2.7, 1.4), "look": (0.0, 0.0, 1.30), "fov": 42.0},
        {"when": ("scene", "need"), "on": "man", "eye": (-3.6, -5.4, 2.4), "look": (0.0, 1.2, 1.55), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "need"), "on": "man", "eye": (-2.8, -4.6, 1.9), "look": (0.0, 1.4, 1.65), "fov": 46.0},
        {"when": ("scene", "plan"), "on": "man", "eye": (2.6, -3.3, 1.3), "look": (0.0, 0.6, 1.40), "fov": 48.0, "cut": True},
        {"when": ("word", "throws", "plan", -0.351), "on": "man", "eye": (2.4, -3.1, 1.3), "look": (0.0, 0.6, 1.50), "fov": 48.0},
        {"when": ("word", "throws", "plan", -0.35), "on": "rim", "eye": (-3.0, -4.2, 1.2), "look": (0.25, -0.8, 2.25), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "plan"), "on": "rim", "eye": (-2.6, -4.4, 1.2), "look": (0.30, -1.0, 1.95), "fov": 50.0},
        {"when": ("scene", "foul"), "on": "rim", "eye": (3.4, -4.3, 1.4), "look": (0.35, -1.8, 1.30), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "foul"), "on": "rim", "eye": (3.9, -3.6, 1.3), "look": (0.75, -1.4, 1.20), "fov": 46.0},
        {"when": ("scene", "rule"), "on": "rim", "eye": (-1.5, -0.20, 3.75), "look": (0.35, -1.6, 1.95), "fov": 60.0, "cut": True},
        {"when": ("word", "In the NBA", "rule", -0.001), "on": "rim", "eye": (-1.4, -0.25, 3.80), "look": (0.30, -1.4, 2.20), "fov": 60.0},
        {"when": ("word", "In the NBA", "rule"), "on": "rim", "eye": (3.8, -3.2, 1.6), "look": (0.35, -0.9, 2.15), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "rim", "eye": (3.3, -3.6, 1.4), "look": (0.35, -1.1, 2.00), "fov": 48.0},
        {"when": ("scene", "loop"), "on": "rim", "eye": (3.9, -5.9, 1.4), "look": (0.40, -1.2, 1.75), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "rim", "eye": (3.3, -5.4, 1.3), "look": (0.35, -1.0, 2.05), "fov": 50.0},
    ],
}


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


def build(timing):
    bb.court("nba")
    lighting.indoor_arena()
    ball, rim, P = bb.ball(), bb.basket_center(1), bb.POSES
    S, W, F, T = (CFG[k] for k in ("toss", "wait", "foul", "trail"))
    star, fouler = Figure("star", CFG["starM"], LIGHT, outfit=bb.OUTFIT), Figure("fouler", CFG["foulerM"], DARK, outfit=bb.OUTFIT)
    others = [Figure(f"other {i}", CFG["menM"] + 0.02 * i, o["kit"], outfit=bb.OUTFIT) for i, o in enumerate(CFG["others"])]

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    at, catch_at = floor(S["at"]), floor(S["catchAt"])
    way, back_s = _toward(at, rim), S["upS"] + S["backS"]
    released = bb.jump_shot(star, at, way, 0.0, S["jumpM"])
    bb.stand(star, catch_at, way, P["contest"])
    g = (0.0, 0.0, -CFG["gravityMs2"])
    up = Flight(released, [a + b for a, b in zip(rim, S["rim"])], g, S["upS"])
    back = Flight(up.at(up.seconds), bb.in_hands(star), g, S["backS"])
    knocked = [a + b for a, b in zip(catch_at, F["knockM"])]
    start, stop = floor(F["from"]), _toward(floor(F["from"]), catch_at)
    run = math.hypot(*stop)
    stop = tuple(c / run for c in stop)
    trail = draw.trail("the miss", lambda s: up.at(s) if s < up.seconds else back.at(s - up.seconds), back_s, T["samples"], T["radiusM"], draw.glow("trail", T))

    def toss(t, tau):
        """Up, off the rim, back; then the foul."""
        if tau < S["upS"] * 0.5:
            held = bb.jump_shot(star, at, way, tau, S["jumpM"])
            if tau < 0:
                return held
        else:
            reach = ease(progress(tau, back_s - 2 * S["reachS"], back_s - 0.1))
            down = ease(progress(tau, back_s + 0.05, back_s + S["downS"]))
            pose = poses.mix(poses.mix(poses.STAND, P["contest"], reach), P["hold"], down)
            hit = ease(progress(tau, F["hitS"], F["hitS"] + F["knockS"]))
            here = lerp3((*lerp3((*at, 0), (*catch_at, 0), ease(progress(tau, S["upS"] * 0.5, back_s - 0.1)))[:2], 0), (*knocked, 0), hit)[:2]
            bb.stand(star, here, way, poses.onto(pose, F["reel"], hit))
            if tau >= back_s:
                return bb.in_hands(star)
        return up.at(tau) if tau < up.seconds else back.at(tau - up.seconds)

    def chase(tau):
        """The other team's man: at a run, then both arms round him."""
        left = max(0.0, F["ms"] * (F["hitS"] - tau))
        gone = max(-3.0, run - F["gapM"] - left)
        near = ease(progress(tau, F["hitS"] - 0.3, F["hitS"]))
        push = ease(progress(tau, F["hitS"], F["hitS"] + F["knockS"]))
        xy = [start[i] + stop[i] * gone + 0.55 * F["knockM"][i] * push for i in (0, 1)]
        bb.stand(fouler, xy, stop, poses.mix(poses.sprint(gone / poses.STRIDE_M), F["grab"], near))

    def wait(t, tau, turned=0.0):
        """He stands with the ball, looking up the court; turned: how far he has come round to his own basket."""
        here = lerp3((*floor(W["at"]), 0), (*at, 0), ease(progress(turned, 0.45, 1.0)))[:2]
        a = math.pi * ease(progress(turned, 0.0, 0.5))
        look = 9.0 * math.sin(1.6 * t) * (1 - turned)
        step = poses.sprint(2.4 * turned) if 0.45 < turned < 1 else P["hold"]
        bb.stand(star, here, (math.sin(a), -math.cos(a)), {**poses.mix(P["hold"], {**step, **{j: P["hold"][j] for j in ("shoulder_l", "shoulder_r", "elbow_l", "elbow_r")}}, 0.35), "head": (0.0, 0.0, look)})
        return bb.in_hands(star)

    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    turn_at = next(s for s, p in takes if p == "turn")
    pictures = {"toss": toss, "wait": wait, "turn": lambda t, tau: wait(t, tau, progress(t, turn_at, turn_at + W["turnS"] + W["walkS"]))}
    clock = Track(timing, CFG["clock"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"rim": lambda: (*floor((0.0, 0.0)), 0.0), "man": lambda: (*star.root.location[:2], 0.0)})

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        ball.location = pictures[play](t, tau)
        ball.rotation_euler = (CFG["spinRadS"] * min(max(0.0, tau), back_s), 0.0, 0.0) if play == "toss" else (0.4, 0.2, 0.0)
        if play == "toss" and tau > back_s - 0.2:
            chase(tau)
        else:
            bb.stand(fouler, floor(F["from"]), stop, P["lane"])
        for man, o in zip(others, CFG["others"]):
            xy = floor(o["at"])
            bb.stand(man, xy, _toward(xy, ball.location), poses.STAND)
        draw.reveal(trail, 0.0, progress(tau, 0.0, back_s) if play == "toss" and tau < back_s + 0.25 else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *cam.targets(), *draw.reveal_targets(trail), *[x for m in (star, fouler, *others) for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
