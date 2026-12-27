"""sport-holy-roller: a ball that three men keep moving toward the -X goal line, because a tackle would end the game.

One play on its own clock (seconds; 0 = the ball leaves the quarterback's hand): flipped forward, pushed on
at the 12, kicked over the line and fallen on. The ball's way is CFG["roll"]; then the extra point."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Flight, ease, lerp
from lib.timing import progress
from sports import football

BLUE, DARK = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07)
FWD, BACK = (-1.0, 0.0), (1.0, 0.0)
CFG = {
    "gravityMs2": 9.81, "menM": 1.88,
    # places are (yards from the goal line, metres across; past the line is negative)
    # the ball: when and where each part of its way ends, how high it hops on it and how often
    "roll": [{"t": 0.0, "at": (23.0, 0.0)}, {"t": 1.55, "at": (13.2, 0.5), "hopM": 0.55, "hops": 3}, {"t": 1.80, "at": (12.4, 0.5), "hopM": 0.0, "hops": 1},
             {"t": 3.10, "at": (5.2, 0.15), "hopM": 0.42, "hops": 3}, {"t": 4.10, "at": (-1.3, 0.25), "hopM": 0.35, "hops": 2}],
    "tumbleRadS": 11.0, "restM": 0.10,
    "passer": {"at": (24.0, 0.0), "backYards": 3.0, "handM": 0.75, "dropS": (-2.6, -0.7), "fallS": (0.15, 0.75),
               "flip": {**football.POSES["stance"], "waist": (26, 0, 14), "shoulder_r": (-62, 6, 0), "elbow_r": (-18, 0, 0), "shoulder_l": (-10, -30, 0), "hip_l": (-26, 0, 0), "knee_l": (34, 0, 0)}},
    "prone": {"hips": (84, 0, 0), "waist": (4, 0, 0), "neck": (-38, 0, 0), "shoulder_l": (-128, -22, 0), "shoulder_r": (-128, 22, 0), "elbow_l": (-72, 0, 0), "elbow_r": (-72, 0, 0),
              "hip_l": (-6, -8, 0), "hip_r": (-14, 8, 0), "knee_l": (10, 0, 0), "knee_r": (24, 0, 0)},
    "proneLiftM": 0.10,
    "grab": {"waist": (34, 0, 0), "neck": (-18, 0, 0), "shoulder_l": (-82, 20, 0), "shoulder_r": (-82, -20, 0), "elbow_l": (-40, 0, 0), "elbow_r": (-40, 0, 0),
             "hip_l": (-34, 0, 0), "knee_l": (46, 0, 0), "hip_r": (14, 0, 0), "knee_r": (26, 0, 0)},
    "sack": {"from": (31.0, -2.6), "startS": -1.6, "hitS": -0.05, "gapM": 0.45},
    "bend": {"waist": (74, 0, 0), "hip_l": (-66, 0, 0), "knee_l": (62, 0, 0), "hip_r": (-24, 0, 0), "knee_r": (54, 0, 0), "shoulder_l": (-60, 0, 0), "shoulder_r": (-60, 0, 0), "neck": (-28, 0, 0)},
    "pusher": {"from": (20.5, -6.0), "at": (14.0, 0.45), "startS": -0.5, "arriveS": 1.5, "pushS": (1.55, 1.80), "reachM": 0.18},
    "kicker": {"from": (17.5, -4.6), "at": (6.0, 0.10), "startS": -0.4, "arriveS": 3.0, "kickS": (2.85, 3.10, 3.4), "fallAt": (-0.6, 0.25), "fallS": (3.95, 4.45),
               "swing": {**football.POSES["contact"], "hip_r": (-52, 0, 0), "waist": (14, 0, 0)}},
    "chasers": [{"from": (26.0, 4.2), "to": (9.5, 2.6)}, {"from": (22.0, -7.5), "to": (9.0, -2.6)}, {"from": (12.0, 6.0), "to": (2.4, 1.7)}],
    "chaseS": (-0.6, 4.4),
    "lines": {"blue": 15.2, "dark": 14.2, "acrossM": (-3.0, -1.5, 0.0, 1.5, 3.0)},      # the two lines in front of him before it starts
    "crowd": [(-1.6, -1.1), (-0.2, 1.5), (-2.4, 0.9)], "cheerS": 4.7,
    # the extra point: from how far, and the ball's flight over the bar
    "point": {"yards": 10.0, "seconds": 1.35, "overM": 2.4, "spinRadS": 14.0},
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.8, "radiusM": 0.035, "samples": 220},
    "takes": [{"when": ("scene", "hook"), "play": "play"}, {"when": ("scene", "setup"), "play": "snap"}, {"when": ("scene", "sack"), "play": "play"}, {"when": ("scene", "win"), "play": "point"}, {"when": ("scene", "rule"), "play": "play"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.8}, {"when": ("word", "drop", "hook"), "v": 0.0}, {"when": ("word", "In 1978", "hook", -0.001), "v": 1.5, "hold": True},
        {"when": ("word", "In 1978", "hook"), "v": 2.7, "cut": True}, {"when": ("sceneEnd", "hook"), "v": 4.5},
        {"when": ("scene", "setup"), "v": -2.7, "cut": True}, {"when": ("sceneEnd", "setup"), "v": -1.5},
        {"when": ("scene", "sack"), "v": -2.0, "cut": True}, {"when": ("word", "If he", "sack"), "v": -0.35}, {"when": ("word", "flips", "sack"), "v": -0.02}, {"when": ("sceneEnd", "sack"), "v": 0.8},
        {"when": ("scene", "push"), "v": 0.45, "cut": True}, {"when": ("word", "He does", "push"), "v": 1.3}, {"when": ("word", "pushes", "push"), "v": 1.6}, {"when": ("sceneEnd", "push"), "v": 2.4},
        {"when": ("scene", "casper"), "v": 2.1, "cut": True}, {"when": ("word", "kicks", "casper"), "v": 2.98}, {"when": ("word", "falls", "casper"), "v": 4.0}, {"when": ("word", "Touchdown", "casper"), "v": 4.7}, {"when": ("sceneEnd", "casper"), "v": 5.7},
        {"when": ("scene", "win"), "v": -1.0, "cut": True}, {"when": ("word", "extra", "win"), "v": 0.0}, {"when": ("word", "good", "win"), "v": 1.3}, {"when": ("sceneEnd", "win"), "v": 1.9},
        {"when": ("scene", "rule"), "v": 0.2, "cut": True}, {"when": ("word", "In the last", "rule", -0.001), "v": 1.65, "hold": True}, {"when": ("word", "In the last", "rule"), "v": 2.2, "cut": True}, {"when": ("sceneEnd", "rule"), "v": 3.05},
        {"when": ("scene", "loop"), "v": -1.6, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -0.8},
    ],
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "passer", "eye": (-3.9, 2.0, 1.3), "look": (0.2, -0.1, 1.05), "fov": 46.0},
        {"when": ("word", "drop", "hook"), "on": "ball", "eye": (-3.8, 2.3, 1.2), "look": (0.7, -0.1, 0.65), "fov": 46.0},
        {"when": ("word", "In 1978", "hook", -0.001), "on": "ball", "eye": (-3.4, 2.4, 0.9), "look": (0.6, -0.1, 0.45), "fov": 46.0},
        {"when": ("word", "In 1978", "hook"), "on": "line", "eye": (-4.6, 3.6, 1.2), "look": (1.6, 0.0, 0.70), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "line", "eye": (-5.2, 2.6, 1.0), "look": (-0.6, 0.1, 0.55), "fov": 46.0},
        {"when": ("scene", "setup"), "on": "passer", "eye": (9.5, -1.6, 3.2), "look": (-8.0, 0.6, 0.6), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "on": "passer", "eye": (7.6, -1.4, 2.8), "look": (-8.0, 0.6, 0.6), "fov": 46.0},
        {"when": ("scene", "sack"), "on": "passer", "eye": (-3.6, -2.6, 1.3), "look": (0.4, 0.0, 1.10), "fov": 46.0, "cut": True},
        {"when": ("word", "flips", "sack", -0.2), "on": "passer", "eye": (-3.6, -2.2, 1.2), "look": (0.2, 0.0, 1.00), "fov": 46.0},
        {"when": ("sceneEnd", "sack"), "on": "passer", "eye": (-4.6, -2.6, 1.1), "look": (-0.8, 0.0, 0.70), "fov": 48.0},
        {"when": ("scene", "push"), "on": "pushed", "eye": (-3.4, 2.4, 0.9), "look": (0.8, -0.1, 0.70), "fov": 48.0, "cut": True},
        {"when": ("word", "He does", "push"), "on": "pushed", "eye": (-3.0, 2.0, 0.8), "look": (0.4, 0.0, 0.60), "fov": 46.0},
        {"when": ("sceneEnd", "push"), "on": "pushed", "eye": (-3.6, 2.4, 0.8), "look": (-0.6, 0.0, 0.50), "fov": 48.0},
        {"when": ("scene", "casper"), "on": "ball", "eye": (-3.6, 2.8, 1.1), "look": (0.6, 0.0, 0.75), "fov": 48.0, "cut": True},
        {"when": ("word", "goal", "casper"), "on": "ball", "eye": (-3.6, 2.6, 1.0), "look": (0.5, 0.0, 0.65), "fov": 48.0},
        {"when": ("word", "Touchdown", "casper"), "on": "line", "eye": (-5.2, 2.2, 1.0), "look": (-0.9, 0.2, 0.75), "fov": 48.0},
        {"when": ("sceneEnd", "casper"), "on": "line", "eye": (-5.0, 1.2, 0.9), "look": (-0.8, 0.2, 0.95), "fov": 46.0},
        {"when": ("scene", "win"), "on": "tee", "eye": (6.4, 1.7, 1.6), "look": (-6.0, 0.0, 2.6), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "tee", "eye": (5.8, 1.3, 1.5), "look": (-6.0, 0.0, 3.2), "fov": 50.0},
        {"when": ("scene", "rule"), "on": "pushed", "eye": (-1.6, -3.6, 1.0), "look": (0.2, 0.0, 0.70), "fov": 46.0, "cut": True},
        {"when": ("word", "In the last", "rule", -0.001), "on": "pushed", "eye": (-1.2, -3.0, 0.9), "look": (0.1, 0.0, 0.60), "fov": 46.0},
        {"when": ("word", "In the last", "rule"), "on": "ball", "eye": (0.6, -4.2, 1.2), "look": (0.4, 0.0, 0.75), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "ball", "eye": (-0.2, -3.8, 1.0), "look": (0.4, 0.0, 0.70), "fov": 46.0},
        {"when": ("scene", "loop"), "on": "passer", "eye": (-4.6, 2.2, 1.4), "look": (0.2, -0.1, 1.05), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "passer", "eye": (-3.9, 2.0, 1.3), "look": (0.2, -0.1, 1.05), "fov": 46.0},
    ],
    "away": (0.0, 60.0),
}


def _at(p):
    """The point of the field of a place (yards from the -X goal line, metres across)."""
    return (football.yard_line_x(p[0], -1), p[1])


def _way(a, b):
    n = math.dist(a, b) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    S, H, K, G, X, T = (CFG[k] for k in ("passer", "pusher", "kicker", "sack", "point", "trail"))
    P = football.POSES
    passer, pusher, kicker = (football.Player(n, CFG["menM"] + d, BLUE) for n, d in (("passer", 0.0), ("pusher", -0.02), ("kicker", 0.05)))
    tackler = football.Player("tackler", CFG["menM"] + 0.03, DARK)
    chasers = [football.Player(f"chaser {i}", CFG["menM"] + 0.02 * i, DARK) for i in range(len(CFG["chasers"]))]
    lines = [(football.Player(f"{side} line {i}", CFG["menM"] + 0.02 * (i % 3), kit), (CFG["lines"][side], y), way)
             for side, kit, way in (("blue", BLUE, FWD), ("dark", DARK, BACK)) for i, y in enumerate(CFG["lines"]["acrossM"])]
    ball, roll = football.ball(), CFG["roll"]
    bar, long = football.crossbar_top(-1), football.DIMENSIONS["ballLengthM"] / 2
    tee = (*_at((X["yards"], 0.0)), long)
    foot = football.Kicker(BLUE, tee, 0.0, CFG["menM"] - 0.04)
    hold = football.holder(BLUE, CFG["menM"], tee, (tee[0], tee[1], 2 * long), FWD)
    hold_at = hold.root.location.copy()
    kick = Flight(tee, (bar[0], 0.2, bar[2] + X["overM"]), (0.0, 0.0, -CFG["gravityMs2"]), X["seconds"])

    def in_hand():
        """The ball in the quarterback's right hand at the moment he lets it go."""
        passer.stand(_at(S["at"]), FWD, S["flip"])
        return Vector(passer.held_ball()[0])

    let_go = in_hand()

    def rolling(tau):
        """Where the loose ball is: along its way, hopping less and less on each part of it."""
        for a, b in zip(roll, roll[1:]):
            if tau <= b["t"] or b is roll[-1]:
                k = progress(tau, a["t"], b["t"])
                p, q = _at(a["at"]), _at(b["at"])
                start = let_go if a is roll[0] else Vector((*p, CFG["restM"]))
                hop = b["hopM"] * abs(math.sin(math.pi * b["hops"] * k)) * (1.0 - 0.75 * k)
                return Vector((lerp(start.x, q[0], k), lerp(start.y, q[1], k), lerp(start.z, CFG["restM"], min(1.0, 3.0 * k)) + hop))

    def prone(man, xy, way, k, before):
        """A man going down on his front: k 0 upright in the pose before, 1 flat."""
        man.stand(xy, way, poses.mix(before, CFG["prone"], k))
        man.fig.root.location.z += CFG["proneLiftM"] * k

    def runner(man, a, b, tau, start, end, stop=0.25):
        """A man at a run from a to b, slowing over his last part; returns where he is."""
        k = progress(tau, start, end)
        whole, way = math.dist(a, b), _way(a, b)
        gone = whole * k
        here = (a[0] + way[0] * gone, a[1] + way[1] * gone)
        man.run(here, way, gone, amount=ease(min(progress(k, 0.0, 0.12), 1.0 - progress(k, 1.0 - stop, 1.0) if stop else 1.0)))
        return here, way

    def quarterback(tau):
        at = _at(S["at"])
        if tau < S["dropS"][1]:                                                 # backing away from the line, his eyes downfield
            k = progress(tau, *S["dropS"])
            metres = (1 - k) * S["backYards"] * football.YD
            passer.stand((at[0] - metres, at[1]), FWD, poses.mix(poses.sprint(metres / poses.STRIDE_M * 1.5), P["stance"], 0.45))
            passer.throw((at[0] - metres, at[1]), FWD, 0.0) if k >= 1 else None
        else:
            passer.stand(at, FWD, poses.mix(P["stance"], S["flip"], ease(progress(tau, -0.35, -0.02))))
        down = ease(progress(tau, *S["fallS"]))
        if down > 0:
            prone(passer, (at[0] - 0.5 * down, at[1]), FWD, down, S["flip"])

    def rush(tau):
        """The man who gets to the quarterback, a moment too late."""
        a, b = _at(G["from"]), _at(S["at"])
        way = _way(a, b)
        b = (b[0] - way[0] * G["gapM"], b[1] - way[1] * G["gapM"])
        runner(tackler, a, b, tau, G["startS"], G["hitS"], stop=0.0)
        near, down = ease(progress(tau, G["hitS"] - 0.35, G["hitS"])), ease(progress(tau, S["fallS"][0] + 0.05, S["fallS"][1] + 0.05))
        if near > 0:
            tackler.stand(tackler.fig.root.location, way, poses.mix(poses.sprint(0.2), CFG["grab"], near))
        if down > 0:
            prone(tackler, (b[0] + way[0] * 0.3 * down, b[1] + way[1] * 0.3 * down), way, down, CFG["grab"])

    def push(tau, at):
        """He bends over the ball and shoves it on with both hands."""
        here, way = runner(pusher, _at(H["from"]), _at(H["at"]), tau, H["startS"], H["arriveS"], stop=0.12)
        bend = ease(progress(tau, H["arriveS"] - 0.35, H["arriveS"])) * (1.0 - ease(progress(tau, H["pushS"][1] + 0.5, H["pushS"][1] + 1.1)))
        if bend <= 0:
            return
        pusher.stand(here, FWD, poses.mix(P["stance"], CFG["bend"], bend))
        k = ease(progress(tau, H["pushS"][0] - 0.2, H["pushS"][0])) * (1.0 - ease(progress(tau, H["pushS"][1], H["pushS"][1] + 0.35)))
        for side, s in (("_l", -1.0), ("_r", 1.0)):                              # facing -X, his left is toward -Y
            goal = Vector((at.x + H["reachM"], at.y + 0.09 * s, at.z + 0.08))
            pusher.fig.reach(side, Vector(pusher.fig.position(f"wrist{side}")).lerp(goal, k), (0.6, 0.6 * s, 0.6))

    def finish(tau, at):
        """He runs onto it, kicks it over the line, and falls on it."""
        a, b, end = _at(K["from"]), _at(K["at"]), _at(K["fallAt"])
        if tau < K["kickS"][0]:
            runner(kicker, a, b, tau, K["startS"], K["arriveS"], stop=0.0)
            return
        here = kicker_from(K["kickS"][0])
        if tau < K["kickS"][2]:
            k = progress(tau, K["kickS"][0], K["kickS"][2])
            swing = progress(tau, K["kickS"][0], K["kickS"][1])
            pose = poses.mix(P["plant"], K["swing"], ease(swing)) if tau < K["kickS"][1] else poses.mix(K["swing"], poses.sprint(0.0), ease(progress(tau, K["kickS"][1], K["kickS"][2])))
            kicker.stand((lerp(here[0], b[0], k), lerp(here[1], b[1], k)), FWD, pose)
            return
        gone = progress(tau, K["kickS"][2], K["fallS"][1])
        spot = (lerp(b[0], end[0], gone), lerp(b[1], end[1], gone))
        down = ease(progress(tau, *K["fallS"]))
        step = poses.sprint(math.dist(b, spot) / poses.STRIDE_M)
        if down > 0:
            prone(kicker, spot, FWD, down, step)
        else:
            kicker.stand(spot, FWD, step)

    def kicker_from(tau):
        """Where his run has brought him by tau."""
        a, b = _at(K["from"]), _at(K["at"])
        k = progress(tau, K["startS"], K["arriveS"])
        return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))

    def play(t, tau):
        """The whole play; returns the ball's place and the direction of its long axis."""
        hold.root.location, foot.man.fig.root.location = (*CFG["away"], 0.0), (*CFG["away"], 0.0)
        quarterback(tau)
        rush(tau)
        at = rolling(tau) if tau > 0 else None
        push(tau, at or let_go)
        finish(tau, at or let_go)
        for man, c in zip(chasers, CFG["chasers"]):
            runner(man, _at(c["from"]), _at(c["to"]), tau, *CFG["chaseS"], stop=0.2)
        if tau >= CFG["cheerS"] - 0.6:                                           # his team-mates gather round him, arms up
            up = ease(progress(tau, CFG["cheerS"] - 0.4, CFG["cheerS"]))
            for man, p in zip((passer, pusher), CFG["crowd"]):
                hop = 0.12 * abs(math.sin(2 * math.pi * 1.2 * tau + p[1]))
                man.stand(_at(p), _way(_at(p), _at(K["fallAt"])), poses.mix(P["stance"], poses.CELEBRATE, up))
                man.fig.root.location.z += hop * up
        if at is None:
            return passer.held_ball()
        a = CFG["tumbleRadS"] * min(tau, roll[-1]["t"])
        return at, (math.cos(a), 0.35, math.sin(a))

    def point(t, tau):
        """The extra point."""
        for i, man in enumerate((passer, pusher, kicker, tackler, *chasers)):
            man.fig.root.location = (CFG["away"][0] + 2.0 * i, CFG["away"][1], 0.0)
        hold.root.location = hold_at
        foot.update(tau)
        a = X["spinRadS"] * max(0.0, tau)
        return kick.at(tau), (math.sin(a), 0.0, math.cos(a))

    def snap(t, tau):
        """Before it all starts: the same men behind two lines."""
        for man, at, way in lines:
            man.stand(_at(at), way, P["block"])
        return play(t, tau)

    pictures = {"play": play, "snap": snap, "point": point}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    clock = Track(timing, CFG["clock"])
    seconds = roll[-1]["t"]
    trail = draw.trail("its way", lambda s: rolling(max(1e-3, s)), seconds, T["samples"], T["radiusM"], draw.glow("trail", T))
    line = football.goal_line_x(-1)
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "passer": lambda: (*passer.fig.root.location[:2], 0.0), "ball": lambda: (*ball.location[:2], 0.0), "line": lambda: (line, 0.0, 0.0),
        "pushed": lambda: (*_at(roll[1]["at"]), 0.0), "tee": lambda: (tee[0], tee[1], 0.0)})

    def update(t):
        name, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        for man, *_ in lines:
            man.fig.root.location = (*CFG["away"], 0.0)
        at, axis = pictures[name](t, tau)
        football.point_ball(ball, at, axis)
        draw.reveal(trail, 0.0, progress(tau, 0.0, seconds) if name != "point" else 0.0)
        cam.update(t)

    men = [passer, pusher, kicker, tackler, *chasers, foot.man, *(m for m, *_ in lines)]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (hold.root, ("location",)), *cam.targets(), *draw.reveal_targets(trail), *[x for m in men for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
