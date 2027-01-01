"""sport-pick-stop: up 1 with nobody between him and the goal line, seen through the runner's own eyes: score,
or stop at the 1?

"Me" runs down the sideline and is the camera. His runs share one clock (seconds from when he would cross the
goal line): over it, down on his back short of it, and out of bounds beside it. Between them a team kneels at
the 1, the play that lets the clock run out."""
import math

from lib import lighting, poses, rig
from lib.figure import Figure
from lib.motion import ease, facing_deg, lerp, unit
from lib.pov import Pov, riding
from lib.timing import progress
from sports import football

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
P, YD, FORWARD = football.POSES, football.YD, (1.0, 0.0)
CFG = {
    "menM": 1.86, "laneY": -17.5,
    "run": {"ms": 8.6, "eyeM": 1.66, "aheadM": 0.17, "bobM": 0.035},
    # how each run ends: where he stops (metres past the goal line), how long he takes to slow down, and what he does there
    "score": {"stopM": 4.6, "slowS": 1.0, "joyS": (0.5, 0.95), "turnS": (1.5, 2.3)},
    "down": {"stopM": -2.35, "slowS": 0.9, "fallS": (-0.62, -0.12), "liftM": 0.13},
    "out": {"stopM": -1.1, "slowS": 0.9, "swerveS": (-2.1, -0.05), "toY": -25.4},
    "high": {"shoulder_l": (-34, -2, 0), "elbow_l": (-112, 0, 0), "wrist_l": (-15, 0, 0), "fingers_l": (45, 25, 0)},           # the ball carried up by his chest
    "escort": {"aheadM": 4.6, "aside": 2.5, "stopM": 3.5}, "beaten": {"atM": -28.5, "aside": 1.15, "lungeS": (-0.55, -0.05), "fallS": (-0.15, 0.45), "liftM": 0.12},
    "chasers": [{"behindM": 5.0, "aside": 1.6, "stop": (-3.9, 1.5)}, {"behindM": 6.8, "aside": -1.5, "stop": (-4.6, -1.3)}, {"behindM": 8.6, "aside": 3.8, "stop": (-3.2, 3.2)}],
    "mate": {"from": (-9.0, 4.0), "at": (-2.1, 1.35), "runS": (-0.9, 1.1), "joyS": (0.9, 1.3), "hopM": 0.22, "hopHz": 1.6},
    "official": {"heightM": 1.84, "at": (0.4, 3.2), "touchdownS": (0.15, 0.5)},
    # the kneel: two lines at the 1, a man under the middle of his, who takes the ball and goes down on one knee
    "kneel": {"y": 0.0, "acrossM": (-2.6, -1.3, 0.0, 1.3, 2.6), "gapM": 0.5, "passerM": 1.3, "backM": 0.9, "backS": (0.2, 0.9), "kneeS": (0.7, 1.3), "besideM": [(-2.6, 1.5), (-3.2, 3.0)]},
    "takes": [{"when": ("scene", "hook"), "play": "score"}, {"when": ("word", "Every", "why"), "play": "kneel"}, {"when": ("scene", "again"), "play": "down"},
              {"when": ("scene", "twist"), "play": "out"}, {"when": ("word", "Cleveland", "twist"), "play": "kneel"}, {"when": ("scene", "loop"), "play": "score"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -3.9}, {"when": ("word", "Pick", "hook"), "v": -1.15}, {"when": ("sceneEnd", "hook"), "v": -0.55}, {"when": ("sceneEnd", "count"), "v": -0.30},
        {"when": ("word", "scored", "wrong"), "v": 0.0}, {"when": ("word", "Now", "wrong"), "v": 0.9}, {"when": ("word", "they get", "wrong"), "v": 2.4}, {"when": ("sceneEnd", "wrong"), "v": 4.0},
        {"when": ("word", "Every", "why", -0.01), "v": 5.0},
        {"when": ("word", "Every", "why"), "v": -0.6, "cut": True}, {"when": ("word", "40", "why"), "v": 1.0}, {"when": ("sceneEnd", "why"), "v": 3.2},
        {"when": ("scene", "again"), "v": -3.2, "cut": True}, {"when": ("word", "slow", "again"), "v": -1.2}, {"when": ("word", "down at", "again"), "v": -0.5}, {"when": ("sceneEnd", "again"), "v": 0.2},
        {"when": ("sceneEnd", "win"), "v": 3.6},
        {"when": ("scene", "twist"), "v": -2.6, "cut": True}, {"when": ("word", "stepped", "twist"), "v": -0.7}, {"when": ("word", "Cleveland", "twist", -0.01), "v": 0.6},
        {"when": ("word", "Cleveland", "twist"), "v": -0.3, "cut": True}, {"when": ("sceneEnd", "twist"), "v": 2.6},
        {"when": ("scene", "loop"), "v": -4.6, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -1.2},
    ],
    "outside": [{"from": ("word", "Every", "why"), "to": ("scene", "again")}, {"from": ("word", "because", "win"), "to": ("scene", "loop")}],
    "fStop": 11.0,
    "camera": [
        {"when": ("scene", "hook"), "lookOn": "ahead", "look": (0, 0.6, -2.4), "fov": 84.0},
        {"when": ("word", "Pick", "hook"), "lookOn": "ahead", "look": (0, 0.5, -3.2), "fov": 86.0},
        {"when": ("sceneEnd", "count"), "lookOn": "ahead", "look": (0, 0.5, -3.8), "fov": 88.0},
        {"when": ("word", "scored", "wrong"), "lookOn": "ahead", "look": (0, 0.4, -2.2), "fov": 84.0},
        {"when": ("word", "Now", "wrong", 0.2), "lookOn": "ahead", "look": (0, 0.0, -0.2), "fov": 82.0},
        {"when": ("word", "they get", "wrong", 0.2), "lookOn": "ahead", "look": (0, 0.0, -1.2), "fov": 78.0},
        {"when": ("word", "Every", "why", -0.001), "lookOn": "ahead", "look": (0, 0.0, -1.2), "fov": 66.0},
        {"when": ("word", "Every", "why"), "on": "kneel", "eye": (-5.6, -5.4, 2.0), "look": (-2.1, 0.0, 0.75), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "kneel", "eye": (-4.9, -4.2, 1.4), "look": (-2.4, 0.0, 0.70), "fov": 44.0},
        {"when": ("scene", "again"), "lookOn": "ahead", "look": (0, 0.6, -2.4), "fov": 84.0, "cut": True},
        {"when": ("word", "slow", "again"), "lookOn": "ahead", "look": (0, 0.4, -3.0), "fov": 84.0},
        {"when": ("sceneEnd", "again"), "eye": (0, 0, 0.10), "lookOn": "line", "look": (1.0, 0.0, 0.35), "fov": 84.0, "eyeOn": "eyes"},
        {"when": ("word", "never", "win"), "eye": (0, 0, 0.10), "lookOn": "line", "look": (1.0, 0.0, 0.55), "fov": 80.0, "eyeOn": "eyes"},
        {"when": ("word", "because", "win", -0.001), "eye": (0, 0, 0.10), "lookOn": "mate", "look": (0, 0, 1.3), "fov": 82.0, "eyeOn": "eyes"},
        {"when": ("word", "because", "win"), "on": "line", "eye": (2.6, -5.4, 2.1), "look": (-1.4, 0.3, 0.55), "fov": 54.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "line", "eye": (1.6, -4.6, 1.6), "look": (-1.3, 0.2, 0.50), "fov": 52.0},
        {"when": ("scene", "twist"), "eyeOn": "corner", "eye": (4.5, 4.5, 2.2), "lookOn": "me", "look": (0, 0, 0.9), "fov": 30.0, "cut": True},
        {"when": ("word", "stepped", "twist"), "eyeOn": "corner", "eye": (3.2, 3.8, 1.7), "lookOn": "me", "look": (0, 0, 0.8), "fov": 44.0},
        {"when": ("word", "Cleveland", "twist", -0.001), "eyeOn": "corner", "eye": (2.6, 3.4, 1.4), "lookOn": "me", "look": (0, 0, 0.7), "fov": 46.0},
        {"when": ("word", "Cleveland", "twist"), "on": "kneel", "eye": (-5.2, -4.8, 1.8), "look": (-2.1, 0.0, 0.75), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "twist"), "on": "kneel", "eye": (-4.4, -3.8, 1.3), "look": (-2.4, 0.0, 0.70), "fov": 42.0},
        {"when": ("scene", "loop"), "lookOn": "ahead", "look": (0, 0.6, -2.2), "fov": 84.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "lookOn": "ahead", "look": (0, 0.5, -3.0), "fov": 86.0},
    ],
    "aheadM": 10.0,
}


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    R, D, M, O, N = (CFG[k] for k in ("run", "down", "mate", "official", "kneel"))
    goal, lane = football.goal_line_x(1), CFG["laneY"]
    line, one = (goal, lane), goal - YD
    me, mate = football.Player("me", CFG["menM"], BLUE), football.Player("mate", CFG["menM"] - 0.02, BLUE)
    chasers = [football.Player(f"chaser {i}", CFG["menM"] + 0.02 * i, DARK) for i in range(len(CFG["chasers"]))]
    escort, beaten = football.Player("escort", CFG["menM"], BLUE), football.Player("beaten", CFG["menM"] + 0.03, DARK)
    official = Figure("official", O["heightM"], GREY)
    ours = [football.Player(f"ours {i}", CFG["menM"] + 0.02 * (i % 3), BLUE) for i in range(len(N["acrossM"]))]
    theirs = [football.Player(f"theirs {i}", CFG["menM"] + 0.02 * (i % 3), DARK) for i in range(len(N["acrossM"]))]
    passer, beside = football.Player("passer", CFG["menM"], BLUE), []
    for i, (x, y) in enumerate(N["besideM"]):
        beside.append(football.Player(f"beside {i}", CFG["menM"], BLUE))
        beside[-1].stand((one + x, N["y"] + y), FORWARD, P["stance"])
    ball, state = football.ball(), {}
    for men, sign, way in ((ours, -1, FORWARD), (theirs, 1, (-1.0, 0.0))):
        for man, y in zip(men, N["acrossM"]):
            man.stand((one + sign * N["gapM"], N["y"] + y), way, P["set"] if sign < 0 else P["stance"])

    def near(p):
        return (line[0] + p[0], line[1] + p[1])

    def gone(tau, spec):
        """Metres past the goal line at tau of a run that slows to a stop (even braking) where spec says."""
        brake = spec["slowS"]
        from_s = spec["stopM"] / R["ms"] - brake / 2               # when he starts to brake, to end there
        if tau < from_s:
            return R["ms"] * tau
        k = min(1.0, (tau - from_s) / brake)
        return R["ms"] * (from_s + brake * (k - k * k / 2))

    def runner(play, tau):
        """Me, on my run; what it ends in."""
        spec = CFG[play]
        past = gone(tau, spec)
        slowing = progress(tau, spec["stopM"] / R["ms"] - spec["slowS"] / 2, spec["stopM"] / R["ms"] + spec["slowS"] / 2)
        xy, way = (goal + past, lane), FORWARD
        pose = poses.onto(poses.mix(P["stance"], poses.sprint(past / poses.STRIDE_M), 1 - ease(slowing)), CFG["high"], 1.0)
        down = 0.0
        if play == "score":
            pose = poses.mix(pose, {**poses.CELEBRATE, **CFG["high"]}, ease(progress(tau, *spec["joyS"])) * (1 - ease(progress(tau, *spec["turnS"]))))
            way = (math.cos(math.pi * ease(progress(tau, *spec["turnS"]))), math.sin(math.pi * ease(progress(tau, *spec["turnS"]))))
        elif play == "down":
            down = ease(progress(tau, *spec["fallS"]))
            pose = poses.mix(pose, P["onBack"], down)
        else:
            k = ease(progress(tau, *spec["swerveS"]))
            xy = (xy[0], lerp(lane, spec["toY"], k))
            lean = math.sin(math.pi * progress(tau, *spec["swerveS"]))
            way = unit((0, 0), (1.0, -0.9 * lean))
        me.stand(xy, way, pose)
        me.fig.root.location.z += D["liftM"] * down
        state.update(way=way, past=past, down=down, still=ease(slowing))

    def around(play, tau):
        """The man he has beaten, his escort, the men chasing him, a team-mate, and the official on the goal line."""
        B, E = CFG["beaten"], CFG["escort"]
        since = tau - B["atM"] / R["ms"]
        lunge, fell = ease(progress(since, *B["lungeS"])), ease(progress(since, *B["fallS"]))
        beaten.stand(near((B["atM"] + 0.9 * (1 - lunge), B["aside"])), (-0.5 - 0.5 * (1 - lunge), -lunge), poses.mix(poses.mix(P["stance"], P["wrap"], lunge), P["onFront"], fell))
        beaten.fig.root.location.z += B["liftM"] * fell
        ahead_m = gone(tau, {"stopM": E["stopM"], "slowS": CFG[play]["slowS"]})
        escort.run(near((ahead_m + E["aheadM"], E["aside"])), FORWARD, ahead_m, amount=1 - ease(progress(ahead_m, E["stopM"] - 3.0, E["stopM"])))
        for man, c in zip(chasers, CFG["chasers"]):
            metres = R["ms"] * tau - c["behindM"]
            stop = c["stop"][0] if play != "score" else c["stop"][0] + 2.0
            k = ease(progress(metres, stop - 4.0, stop + 4.0))
            at = (min(metres, stop) if metres < stop - 4.0 else stop - 4.0 + 4.0 * (1 - (1 - min(1.0, (metres - stop + 4.0) / 8.0)) ** 2), lerp(c["aside"], c["stop"][1], k))
            man.run(near(at), FORWARD, metres, amount=1 - k)
        k = progress(tau, *M["runS"]) if play != "score" else 0.0
        spot, joy = mate.go(near(M["from"]), near(M["at"]), k), ease(progress(tau, *M["joyS"])) if play != "score" else 0.0
        if joy > 0:
            mate.stand(spot, unit(spot, me.fig.root.location), poses.mix(P["stance"], poses.CELEBRATE, joy))
            mate.fig.root.location.z += M["hopM"] * abs(math.sin(math.pi * M["hopHz"] * tau)) * joy
        at = near(O["at"])
        official.place((*at, 0.0), facing_deg(unit(at, me.fig.root.location)))
        official.pose(poses.mix(poses.STAND, P["touchdown"], ease(progress(tau, *O["touchdownS"])) if play == "score" else 0.0))
        official.plant()

    def kneeling(tau):
        """The man behind the middle takes the ball, steps back and goes down on a knee; returns the ball in his hand."""
        back, knee = ease(progress(tau, *N["backS"])), ease(progress(tau, *N["kneeS"]))
        at = (one - N["gapM"] - N["passerM"] - N["backM"] * back, N["y"])
        passer.stand(at, FORWARD, poses.onto(poses.mix(poses.mix(P["await"], P["stance"], back), {**P["kneel"], "waist": (12, 0, 0), "neck": (0, 0, 0), "shoulder_r": (0, 12, 0)}, knee), P["tuck"], back))
        return passer.tucked_ball()

    def eyes():
        return riding(me.fig, state["way"], state["past"], R, max(state["down"], state["still"]))

    def ahead():
        x, y, z = eyes()
        return (x + state["way"][0] * CFG["aheadM"], y + state["way"][1] * CFG["aheadM"], z)

    pov = Pov(timing, CFG, me.fig, {"eyes": eyes, "ahead": ahead, "line": lambda: (*line, 0.0), "kneel": lambda: (one, N["y"], 0.0), "me": lambda: (*me.fig.root.location[:2], 0.0), "corner": lambda: (goal, -football.DIMENSIONS["halfWidthM"], 0.0),
                                    "mate": lambda: (*mate.fig.root.location[:2], 0.0)})
    pov.only_in(("score", "down", "out"), [me.fig, mate.fig, escort.fig, beaten.fig, official, *(c.fig for c in chasers)])
    pov.only_in(("kneel",), [p.fig for p in (*ours, *theirs, passer, *beside)])

    def update(t):
        play, tau = pov.now(t)
        if play == "kneel":
            football.point_ball(ball, *kneeling(tau))
        else:
            kneeling(0.0)
            runner(play, tau)
            around(play, tau)
            football.point_ball(ball, *me.tucked_ball())
        pov.update(t)

    runner("score", 0.0)
    around("score", 0.0)
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *pov.targets(), *official.targets(), *[x for p in (me, mate, escort, beaten, passer, *chasers) for x in p.targets()]], cuts=pov.cuts())
