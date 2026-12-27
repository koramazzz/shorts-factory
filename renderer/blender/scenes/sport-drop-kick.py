"""sport-drop-kick: the ball falls from the kicker's hands, touches the turf, and is kicked through the posts.

The kick at -X runs on one clock (seconds from the strike): he carries the ball in, lets it go so that it
lands just before his foot arrives, and it flies over the bar. In between, an old round ball and a
pointed one drop side by side: the first comes straight back up, the second goes where it likes."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Bounce, Flight, ease
from lib.timing import progress
from sports import football

CFG = {
    "gravityMs2": 9.81, "heightM": 1.80, "menM": 1.88, "yards": 24, "light": (0.05, 0.17, 0.36), "dark": (0.05, 0.055, 0.07),
    # the drop: how high he holds the ball and how far in front of his hips, and when it touches the turf (s before the strike)
    "drop": {"handsM": 1.02, "aheadM": 0.50, "gripM": 0.13, "touchS": -0.05, "riseM": 0.06, "elbows": (0.75, -0.6)},
    "flight": {"seconds": 1.65, "barClearM": 2.6, "afterS": 0.6, "spinRadS": 15.0},
    "line": {"aheadM": 9.5, "gapM": 0.75, "spotsM": (-4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8)},     # the two lines in front of him
    # the two balls: where they drop (metres from the spot), how round each is (its thickness and length against today's ball) and how each bounce goes
    "bounce": {"heightM": 1.55, "loopS": 1.9,
               "round": {"at": (-1.0, -0.40), "shape": (1.24, 0.90), "velocity": (0.0, 0.0, 0.0), "keep": 0.74},
               "pointed": {"at": (-1.0, 0.36), "shape": (1.0, 1.0), "velocity": (0.0, 0.0, 0.0), "keep": 0.62, "kick": (-1.5, 0.22), "tumble": 9.0}},
    "takes": [
        {"when": ("scene", "hook"), "play": "kick"}, {"when": ("scene", "why"), "play": "bounce"}, {"when": ("scene", "last"), "play": "kick"},
        {"when": ("scene", "point"), "play": "cheer"}, {"when": ("scene", "close"), "play": "kick"},
    ],
    "clock": [                                               # seconds from the strike
        {"when": ("scene", "hook"), "v": -0.85}, {"when": ("word", "with", "hook"), "v": -0.05}, {"when": ("word", "But", "hook", -0.001), "v": 1.5, "hold": True},
        {"when": ("word", "But", "hook"), "v": -0.7, "cut": True}, {"when": ("sceneEnd", "hook"), "v": -0.15},
        {"when": ("scene", "how"), "v": -1.5, "cut": True}, {"when": ("word", "drop", "how"), "v": -0.50}, {"when": ("word", "touches", "how"), "v": -0.05}, {"when": ("sceneEnd", "how"), "v": 0.16},
        {"when": ("scene", "last"), "v": 0.35, "cut": True}, {"when": ("sceneEnd", "last"), "v": 1.9},
        {"when": ("scene", "flutie"), "v": -1.6, "cut": True}, {"when": ("word", "drops", "flutie"), "v": -0.48}, {"when": ("word", "kicks", "flutie"), "v": 0.0}, {"when": ("sceneEnd", "flutie"), "v": 1.8},
        {"when": ("scene", "point"), "v": 2.2, "cut": True},
        {"when": ("scene", "close"), "v": -1.5, "cut": True}, {"when": ("word", "Follow", "close"), "v": -0.05}, {"when": ("sceneEnd", "close"), "v": 1.6},
    ],
    "trail": {"color": (1.0, 0.86, 0.55), "strength": 5.0, "alpha": 0.85, "radiusM": 0.035, "samples": 90, "fromS": 0.08},
    "cheerS": 0.5, "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "man", "eye": (3.7, 1.5, 1.3), "look": (-1.2, 0.0, 1.10), "fov": 44.0},
        {"when": ("word", "with", "hook", 0.05), "on": "spot", "eye": (4.2, 1.2, 1.2), "look": (-2.0, -0.1, 1.35), "fov": 44.0},
        {"when": ("word", "But", "hook", -0.001), "on": "spot", "eye": (4.4, 0.8, 1.4), "look": (-14.0, 0.0, 5.0), "fov": 46.0},
        {"when": ("word", "But", "hook"), "on": "spot", "eye": (-2.4, 1.9, 0.65), "look": (0.3, -0.05, 0.75), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "spot", "eye": (-2.0, 1.6, 0.55), "look": (0.2, -0.05, 0.70), "fov": 40.0},
        {"when": ("scene", "how"), "on": "man", "eye": (-2.4, 3.3, 1.0), "look": (-0.3, 0.0, 0.95), "fov": 44.0, "cut": True},
        {"when": ("word", "drop", "how"), "on": "man", "eye": (-2.0, 2.8, 0.8), "look": (-0.30, 0.0, 0.85), "fov": 44.0},
        {"when": ("sceneEnd", "how"), "on": "spot", "eye": (-1.0, 2.2, 0.45), "look": (0.05, -0.05, 0.50), "fov": 42.0},
        {"when": ("scene", "why"), "on": "spot", "eye": (1.9, 0.0, 0.85), "look": (-1.0, 0.0, 0.82), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "spot", "eye": (1.5, 0.0, 0.66), "look": (-1.0, 0.0, 0.74), "fov": 50.0},
        {"when": ("scene", "last"), "on": "posts", "eye": (-7.0, 2.0, 1.4), "look": (4.0, 0.0, 4.6), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "last"), "on": "posts", "eye": (-7.8, 1.4, 1.4), "look": (4.0, 0.0, 4.9), "fov": 58.0},
        {"when": ("scene", "flutie"), "on": "man", "eye": (-3.6, -2.0, 1.2), "look": (0.0, 0.0, 1.05), "fov": 42.0, "cut": True},
        {"when": ("word", "drops", "flutie", -0.001), "on": "man", "eye": (-3.0, -1.8, 1.0), "look": (0.0, 0.0, 1.05), "fov": 42.0},
        {"when": ("word", "drops", "flutie"), "on": "spot", "eye": (3.6, -1.2, 0.9), "look": (-1.4, 0.0, 1.10), "fov": 44.0, "cut": True},
        {"when": ("word", "kicks", "flutie", 0.1), "on": "spot", "eye": (3.4, -1.1, 0.9), "look": (-1.8, 0.0, 1.35), "fov": 44.0},
        {"when": ("sceneEnd", "flutie"), "on": "spot", "eye": (3.6, -0.7, 1.2), "look": (-14.0, 0.0, 4.6), "fov": 42.0},
        {"when": ("scene", "point"), "on": "spot", "eye": (-3.6, 1.3, 0.9), "look": (0.3, -0.1, 1.20), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "point"), "on": "spot", "eye": (-4.2, 0.4, 0.9), "look": (0.3, -0.1, 1.25), "fov": 42.0},
        {"when": ("scene", "close"), "on": "man", "eye": (3.2, 2.2, 1.2), "look": (-0.6, 0.0, 1.05), "fov": 42.0, "cut": True},
        {"when": ("word", "Follow", "close"), "on": "spot", "eye": (4.4, 1.9, 1.2), "look": (-1.4, -0.1, 1.15), "fov": 44.0},
        {"when": ("sceneEnd", "close"), "on": "spot", "eye": (4.6, 1.5, 1.2), "look": (-12.0, -0.1, 4.2), "fov": 46.0},
    ],
    "hide": (0.0, 0.0, -50.0),
}
KICK, BACK = (-1.0, 0.0), (1.0, 0.0)


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    bar, g = football.crossbar_top(-1), CFG["gravityMs2"]
    spot = (bar[0] + CFG["yards"] * football.YD, 0.0)
    D, F, T, B, L = (CFG[k] for k in ("drop", "flight", "trail", "bounce", "line"))
    long = football.DIMENSIONS["ballLengthM"] / 2
    struck = (*spot, long + D["riseM"])
    ball = football.ball()
    kicker = football.Kicker(CFG["light"], struck, 0.0, CFG["heightM"])
    man = kicker.man.fig
    for i, y in enumerate(L["spotsM"]):
        for side, way, kit in ((1, KICK, CFG["light"]), (-1, BACK, CFG["dark"])):
            here = (spot[0] - L["aheadM"] + side * L["gapM"], y + 0.3 * side)
            football.Player(f"line {side} {i}", CFG["menM"] + 0.03 * (i % 3), kit).stand(here, way, football.POSES["block"])
    kick = Flight(struck, (bar[0], 0.0, bar[2] + F["barClearM"]), (0.0, 0.0, -g), F["seconds"])
    whole = F["seconds"] + F["afterS"]
    fall = math.sqrt(2 * (D["handsM"] - long) / g)
    let_go = D["touchS"] - fall                                                 # when it leaves his hands (s from the strike)

    def flown(s):
        """The kicked ball s seconds after the strike, on past the bar."""
        s = min(max(s, 0.0), whole)
        return [a + v * s + 0.5 * c * s * s for a, v, c in zip(kick.start, kick.v0, kick.accel)]

    trail = draw.trail("kick", flown, whole, T["samples"], T["radiusM"], draw.glow("trail", T))

    def carried():
        """Where he holds the ball: upright, in front of his hips."""
        return Vector((man.root.location.x - D["aheadM"], man.root.location.y + CFG["drop"]["gripM"] * 0.5, D["handsM"]))

    kicker.update(let_go)
    left = carried()

    def drop_ball(tau):
        kicker.update(tau)
        hold = 1.0 - ease(progress(tau, let_go, let_go + 0.25))
        if hold > 0:
            at = carried()
            for side, s in (("_l", -1.0), ("_r", 1.0)):                        # facing -X, his left is toward -Y
                rest = Vector(man.position(f"wrist{side}"))
                man.reach(side, rest.lerp(at + Vector((0.05, s * D["gripM"], 0.02)), hold), (D["elbows"][0], s * 0.5, D["elbows"][1]))
        if tau < let_go:
            return carried(), (0.0, 0.0, 1.0)
        if tau < D["touchS"]:
            s = tau - let_go
            k = s / fall
            return (left.x + (struck[0] - left.x) * k, left.y + (struck[1] - left.y) * k, left.z - 0.5 * g * s * s), (0.0, 0.0, 1.0)
        if tau < 0:
            return (*spot, long + D["riseM"] * progress(tau, D["touchS"], 0.0)), (0.0, 0.0, 1.0)
        return flown(tau), (math.sin(F["spinRadS"] * tau), 0.0, math.cos(F["spinRadS"] * tau))

    samples = {}
    for name in ("round", "pointed"):
        S, one = B[name], football.ball(name)
        one.scale = (S["shape"][0], S["shape"][0], S["shape"][1])
        rest = long * S["shape"][1]
        at = (spot[0] + S["at"][0], spot[1] + S["at"][1])
        samples[name] = (one, at, rest, Bounce((*at, B["heightM"]), S["velocity"], rest, S["keep"], 1.0))

    def bounce(t):
        """Both balls dropped at the same moment, again and again."""
        s = (t - timing.scene("why")[0]) % B["loopS"]
        for name, (one, at, rest, hops) in samples.items():
            x, y, z = hops.at(s)
            land = hops.hops[1][0]
            axis = (0.0, 0.0, 1.0)
            if "kick" in B[name] and s > land:                                  # the point sends it sideways, tumbling
                (kx, ky), a = B[name]["kick"], B[name]["tumble"] * (s - land)
                x, y, axis = x + kx * (s - land), y + ky * (s - land), (0.35 * math.sin(a), math.sin(a), math.cos(a))
            football.point_ball(one, (x, y, z), axis)

    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    cheer_at = next(s for s, p in takes if p == "cheer")
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"spot": lambda: (*spot, 0.0), "man": lambda: (*man.root.location[:2], 0.0), "posts": lambda: (bar[0], 0.0, 0.0)})

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        for one, *_ in samples.values():
            one.location = CFG["hide"]
        at, axis = drop_ball(tau)
        football.point_ball(ball, at, axis)
        if play == "bounce":
            bounce(t)
            ball.location, man.root.location = CFG["hide"], CFG["hide"]
        elif play == "cheer":
            kicker.man.stand(spot, KICK, poses.mix(football.POSES["stance"], poses.CELEBRATE, ease(progress(t, cheer_at, cheer_at + CFG["cheerS"]))))
            ball.location = CFG["hide"]
        shown = play == "kick" and tau > T["fromS"]
        draw.reveal(trail, T["fromS"] / whole if shown else 0.0, min(1.0, tau / whole) if shown else 0.0)
        cam.update(t)

    rig.bake(timing, update, [*[(o, ("location", "rotation_euler")) for o in (ball, *(s[0] for s in samples.values()))], *cam.targets(), *kicker.man.targets(), *draw.reveal_targets(trail)],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
