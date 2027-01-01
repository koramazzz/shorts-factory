"""sport-pick-safety: up 5 with 12 seconds left, seen through the punter's own eyes: punt it, or run out of his
own end zone?

"Me" stands in his end zone and is the camera. Both answers start with the same snap on one clock (seconds from
when it reaches his hands): the punt that is blocked and fallen on behind him, and the run along the end zone,
over the sideline, that gives up a safety and burns the clock."""
import math

from mathutils import Vector

from lib import lighting, poses, rig
from lib.figure import Figure
from lib.motion import Bounce, Flight, ease, facing_deg, lerp, turn, unit
from lib.pov import Pov, riding
from lib.timing import progress
from sports import football

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
P, OUT = football.POSES, (1.0, 0.0)                                             # upfield, out of his end zone
HANDS = {**P["await"], "shoulder_l": (-44, 2, 0), "shoulder_r": (-44, -2, 0), "elbow_l": (-62, 0, 0), "elbow_r": (-62, 0, 0)}
LEAP = {"shoulder_l": (-166, -8, 0), "shoulder_r": (-166, 8, 0), "elbow_l": (-8, 0, 0), "elbow_r": (-8, 0, 0), "hip_l": (-18, 0, 0), "knee_l": (40, 0, 0), "hip_r": (8, 0, 0), "knee_r": (30, 0, 0)}
CFG = {
    "gravityMs2": 9.81, "menM": 1.86, "lineYards": 7.0, "deepM": 5.6,             # the ball's yard line; how far behind his goal line he stands
    "snapS": 0.75, "snapM": 0.35, "spinRadS": 24.0,
    "lines": {"acrossM": (-4.2, -2.8, -1.4, 0.0, 1.4, 2.8, 4.2), "gapM": 0.42},
    "punt": {"stepM": 1.0, "stepS": (0.35, 1.05), "plantS": (0.95, 1.15), "dropS": 1.02, "hitS": 1.30, "followS": (1.30, 1.65), "calmS": (1.9, 2.4), "turnS": (1.55, 2.3), "footM": (0.78, -0.14, 0.62),
             "blockS": 1.42, "blockM": (1.45, 0.05, 1.75), "ms": (-2.55, 1.35, 2.2), "restitution": 0.42, "grip": 0.55},
    "keep": {"tuckS": (0.25, 0.65), "turnS": (0.5, 0.95), "startS": 0.55, "ms": 6.3, "gatherS": 0.6, "outM": 1.1, "slowS": 0.9, "backS": (4.7, 5.5)},
    "run": {"eyeM": 1.66, "aheadM": 0.17, "bobM": 0.035},
    "high": {"shoulder_l": (-34, -2, 0), "elbow_l": (-112, 0, 0), "wrist_l": (-15, 0, 0), "fingers_l": (45, 25, 0)},           # the ball carried up by his chest
    # the men who get through: where they start on the line, where the punt is met, and how they trail his run (metres)
    "rushers": [{"y": 0.7, "goal": (1.85, 0.05), "trail": (1.3, 2.3)}, {"y": -2.1, "goal": (1.9, 1.5), "trail": (-0.6, 3.3)}, {"y": 3.5, "goal": (3.6, 2.7), "trail": (2.6, 4.2)}],
    "rush": {"s": (0.05, 1.42), "leapS": (1.16, 1.40), "airS": (1.18, 1.72), "leapM": 0.42, "chaseS": (0.5, 1.9), "stepS": 0.05, "ms": 7.0},
    "recover": {"who": 1, "s": (1.55, 2.75), "fallS": (2.55, 3.0), "liftM": 0.12, "shortM": 0.55},
    "officials": {"heightM": 1.84, "back": {"at": (-1.7, 6.2), "signalS": (3.0, 3.35)}, "side": {"at": (5.2, -26.2), "signalS": (4.55, 4.9)}},
    "takes": [{"when": ("scene", "hook"), "play": "punt"}, {"when": ("word", "But if", "why"), "play": "keep"}, {"when": ("scene", "loop"), "play": "punt"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.85}, {"when": ("word", "with", "hook"), "v": 0.1}, {"when": ("word", "Pick", "hook"), "v": 0.55}, {"when": ("sceneEnd", "hook"), "v": 0.82}, {"when": ("sceneEnd", "count"), "v": 0.95},
        {"when": ("word", "They", "wrong"), "v": 1.36}, {"when": ("word", "fall", "wrong"), "v": 2.75}, {"when": ("word", "You lose", "wrong"), "v": 3.8}, {"when": ("word", "But if", "why", -0.01), "v": 4.4},
        {"when": ("word", "But if", "why"), "v": 2.2, "cut": True}, {"when": ("word", "they only", "why"), "v": 4.6}, {"when": ("sceneEnd", "why"), "v": 6.4},
        {"when": ("scene", "again"), "v": -0.7, "cut": True}, {"when": ("word", "keep", "again"), "v": 0.45}, {"when": ("sceneEnd", "again"), "v": 3.7},
        {"when": ("word", "out", "win"), "v": 4.5}, {"when": ("sceneEnd", "win"), "v": 7.2},
        {"when": ("scene", "twist"), "v": 0.2, "cut": True}, {"when": ("word", "It won", "twist"), "v": 4.5}, {"when": ("sceneEnd", "twist"), "v": 7.0},
        {"when": ("scene", "loop"), "v": -1.6, "cut": True}, {"when": ("word", "What", "loop"), "v": -0.75}, {"when": ("sceneEnd", "loop"), "v": 0.85},
    ],
    "outside": [{"from": ("word", "But if", "why"), "to": ("scene", "again")}, {"from": ("scene", "twist"), "to": ("scene", "loop")}],
    "fStop": 11.0,
    "camera": [
        {"when": ("scene", "hook"), "lookOn": "line", "look": (0, 0, 0.9), "fov": 62.0},
        {"when": ("word", "with", "hook"), "lookOn": "line", "look": (-3.0, 0, 0.0), "fov": 80.0},
        {"when": ("sceneEnd", "hook"), "lookOn": "rusher", "look": (0, -0.1, 0.9), "fov": 84.0},
        {"when": ("sceneEnd", "count"), "lookOn": "rusher", "look": (0, -0.1, 0.9), "fov": 86.0},
        {"when": ("word", "They", "wrong"), "lookOn": "rusher", "look": (0, 0, 1.1), "fov": 88.0},
        {"when": ("word", "block", "wrong", 0.5), "lookOn": "ball", "look": (0, 0, 0.3), "fov": 82.0},
        {"when": ("word", "fall", "wrong"), "lookOn": "ball", "look": (0, 0, 0.35), "fov": 70.0},
        {"when": ("word", "Touchdown", "wrong", 0.2), "lookOn": "back", "look": (0.6, -1.2, 1.1), "fov": 66.0},
        {"when": ("word", "But if", "why", -0.001), "lookOn": "back", "look": (0.3, -0.5, 1.4), "fov": 52.0},
        {"when": ("word", "But if", "why"), "on": "corner", "eye": (11.0, 5.5, 4.6), "look": (-3.6, 5.0, 0.4), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "corner", "eye": (9.0, 4.5, 3.4), "look": (-4.6, 0.6, 0.7), "fov": 52.0},
        {"when": ("scene", "again"), "lookOn": "line", "look": (0, 0, 0.9), "fov": 62.0, "cut": True},
        {"when": ("word", "keep", "again"), "lookOn": "rusher", "look": (0, 0, 0.6), "fov": 84.0},
        {"when": ("word", "run", "again", 0.25), "lookOn": "ahead", "look": (0.5, 0, -2.8), "fov": 86.0},
        {"when": ("word", "Every", "again"), "lookOn": "ahead", "look": (0.5, 0, -3.0), "fov": 86.0},
        {"when": ("word", "second", "again"), "eyeOn": "eyes", "eye": (0.1, -0.35, 0.05), "lookOn": "rusher", "look": (0, 0, 0.9), "fov": 80.0},
        {"when": ("word", "a second they", "again"), "eyeOn": "eyes", "eye": (0.1, -0.35, 0.05), "lookOn": "rusher", "look": (0, 0, 0.9), "fov": 80.0},
        {"when": ("sceneEnd", "again"), "lookOn": "ahead", "look": (0.5, 0, -3.2), "fov": 86.0},
        {"when": ("word", "out", "win"), "lookOn": "ahead", "look": (0.5, 0, -4.2), "fov": 84.0},
        {"when": ("word", "They", "win", 0.3), "lookOn": "side", "look": (0, 0, 1.35), "fov": 66.0},
        {"when": ("sceneEnd", "win"), "lookOn": "side", "look": (0, 0, 1.45), "fov": 54.0},
        {"when": ("scene", "twist"), "eyeOn": "corner", "eye": (13.0, 11.0, 6.0), "lookOn": "me", "look": (1.0, -1.5, 0.8), "fov": 48.0, "cut": True},
        {"when": ("word", "It won", "twist"), "eyeOn": "corner", "eye": (8.5, 7.5, 3.4), "lookOn": "me", "look": (1.0, 0.4, 0.8), "fov": 46.0},
        {"when": ("sceneEnd", "twist"), "eyeOn": "corner", "eye": (6.5, 6.0, 2.4), "lookOn": "me", "look": (1.0, 0.2, 0.9), "fov": 48.0},
        {"when": ("scene", "loop"), "lookOn": "line", "look": (0, 0, 0.8), "fov": 52.0, "cut": True},
        {"when": ("word", "What", "loop"), "lookOn": "line", "look": (0, 0, 0.9), "fov": 62.0},
        {"when": ("sceneEnd", "loop"), "lookOn": "rusher", "look": (0, -0.1, 0.9), "fov": 84.0},
    ],
    "aheadM": 10.0,
}


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    U, K, R, Q, V, O = (CFG[k] for k in ("punt", "keep", "run", "rush", "recover", "officials"))
    goal, line = football.goal_line_x(-1), football.yard_line_x(CFG["lineYards"], -1)
    here, side = (goal - CFG["deepM"], 0.0), -football.DIMENSIONS["halfWidthM"]
    radius, g = football.DIMENSIONS["ballShortCircM"] / (2 * math.pi), (0.0, 0.0, -CFG["gravityMs2"])
    me = football.Player("me", CFG["menM"], BLUE)
    rushers = [football.Player(f"rusher {i}", CFG["menM"] + 0.02 * i, DARK) for i in range(len(CFG["rushers"]))]
    officials = {name: Figure(f"official {name}", O["heightM"], GREY) for name in ("back", "side")}
    spots = {name: (here[0] + O[name]["at"][0], O[name]["at"][1]) for name in officials}
    gap, ball, state = CFG["lines"]["gapM"], football.ball(), {}
    for i, y in enumerate(CFG["lines"]["acrossM"]):
        for sign, kit, way in ((-1, BLUE, OUT), (1, DARK, (-1.0, 0.0))):
            football.Player(f"line {sign} {i}", CFG["menM"] + 0.02 * (i % 3), kit).stand((line + sign * gap, y), way, P["block"])

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def in_hands():
        palms = [Vector(me.fig.position(f"wrist{s}")).lerp(Vector(me.fig.fingertip(s)), football.BALL["palmAt"]) for s in ("_l", "_r")]
        return (palms[0] + palms[1]) / 2

    def punt(tau):
        """He steps into it, drops it and swings; then he turns round to where it went."""
        xy = (here[0] + U["stepM"] * beat(U, "stepS", tau), here[1])
        walking = math.sin(math.pi * progress(tau, *U["stepS"]))
        pose = poses.onto(poses.mix(P["await"], HANDS, ease(progress(tau, 0.0, 0.3))), {k: v for k, v in poses.sprint(tau).items() if k.startswith(("hip", "knee"))}, 0.5 * walking)
        pose = poses.mix(pose, {**P["plant"], "shoulder_l": (-44, -30, 0), "shoulder_r": (-36, 10, 0)}, beat(U, "plantS", tau))
        pose = poses.mix(pose, P["contact"], ease(progress(tau, U["plantS"][1], U["hitS"])))
        pose = poses.mix(poses.mix(pose, P["follow"], beat(U, "followS", tau)), P["stance"], beat(U, "calmS", tau))
        state.update(way=turn(OUT, unit(here, spots["back"]), beat(U, "turnS", tau)), metres=0.0, still=1.0)
        me.stand(xy, state["way"], pose)

    def keep(tau):
        """He tucks it away and runs along his end zone until he is over the sideline, then turns to the official."""
        long = -side + K["outM"]
        t = max(0.0, tau - K["startS"])
        metres = K["ms"] * (t * t / (2 * K["gatherS"]) if t < K["gatherS"] else t - K["gatherS"] / 2)
        brake = K["ms"] * K["slowS"] / 2
        if metres > long - brake:                                        # even braking over the last of it
            late = (metres - long + brake) / K["ms"]
            metres = long - brake + K["ms"] * min(late, K["slowS"]) * (1 - min(late, K["slowS"]) / (2 * K["slowS"]))
        pace = min(1.0, t / K["gatherS"]) * ease(min(1.0, (long - metres) / brake))
        xy = (here[0], -metres)
        way = turn(turn(OUT, (0.0, -1.0), beat(K, "turnS", tau)), unit(xy, spots["side"]), beat(K, "backS", tau))
        pose = poses.mix(P["await"], HANDS, ease(progress(tau, 0.0, 0.25)))
        pose = poses.mix(pose, poses.onto(poses.mix(P["stance"], poses.sprint(metres / poses.STRIDE_M), pace), CFG["high"], 1.0), beat(K, "tuckS", tau))
        state.update(way=way, metres=metres, still=1.0 - pace)
        me.stand(xy, way, pose)

    def rush(i, play, tau):
        """Where the i-th rusher is: through the line to the punter, and after him if he runs."""
        spec = CFG["rushers"][i]
        start, met = (line + gap, spec["y"]), (here[0] + spec["goal"][0], spec["goal"][1])
        k = progress(tau, *Q["s"])
        at = (lerp(start[0], met[0], k), lerp(start[1], met[1], k))
        if play == "keep":
            k, run = beat(Q, "chaseS", tau), me.fig.root.location
            at = (lerp(at[0], run.x + spec["trail"][0], k), lerp(at[1], run.y + spec["trail"][1], k))
        elif i == V["who"]:
            k = progress(tau, *V["s"])
            near = [b - w * V["shortM"] for b, w in zip(lies[:2], unit(met, lies))]
            at = (lerp(at[0], near[0], k), lerp(at[1], near[1], k))
        return at

    def rushing(play, tau):
        before = [rush(i, play, tau - Q["stepS"]) for i in range(len(rushers))] if play == "punt" else state.get("was", {}).get("at")
        for i, man in enumerate(rushers):
            at = rush(i, play, tau)
            moved = math.dist(at, before[i]) if before else 0.0
            if moved > 1e-3:
                state[f"way {i}"] = unit(before[i], at)
            chasing = play == "keep" and tau > Q["chaseS"][0]
            pace = min(1.0, moved / Q["stepS"] / Q["ms"]) if play == "punt" else float(0.0 < tau < K["startS"] + 4.2)
            way = turn(state.get(f"way {i}", (-1.0, 0.0)), unit(at, me.fig.root.location), 0.3) if chasing else state.get(f"way {i}", (-1.0, 0.0))
            man.run(at, way, Q["ms"] * max(0.0, tau - Q["s"][0]), amount=pace)
            if play == "punt" and i == 0 and tau > Q["leapS"][0]:
                up = beat(Q, "leapS", tau) * (1 - ease(progress(tau, 1.8, 2.3)))
                man.stand(at, unit(at, here), poses.mix(P["stance"], LEAP, up))
                man.fig.root.location.z += Q["leapM"] * math.sin(math.pi * progress(tau, *Q["airS"]))
            elif play == "punt" and i == V["who"] and tau > V["fallS"][0]:
                fall = beat(V, "fallS", tau)
                man.stand(at, state[f"way {i}"], poses.mix(P["wrap"], P["onFront"], fall))
                man.fig.root.location.z += V["liftM"] * fall

    # the punt's ball: from his hands to his foot, to the blocker's arms, and back over his head
    punt(U["dropS"])
    dropped = in_hands()
    foot = Vector((here[0] + U["stepM"] + U["footM"][0], U["footM"][1], U["footM"][2]))
    met = Vector((here[0] + U["blockM"][0], U["blockM"][1], U["blockM"][2]))
    loose = Bounce(tuple(met), U["ms"], radius, U["restitution"], U["grip"], CFG["gravityMs2"])
    lies = loose.rest
    punt(0.0)
    snap = Flight((line - gap, 0.0, CFG["snapM"]), in_hands(), g, CFG["snapS"])

    def the_ball(play, tau):
        if tau < 0:
            v = Vector(snap.v0)
            football.point_ball(ball, snap.at(tau + CFG["snapS"]), v.normalized(), CFG["spinRadS"] * tau)
        elif play == "keep":
            k = beat(K, "tuckS", tau)
            held, axis = me.tucked_ball()
            football.point_ball(ball, in_hands().lerp(held, k), Vector((1.0, 0.0, 0.1)).lerp(axis.normalized(), k))
        elif tau < U["dropS"]:
            football.point_ball(ball, in_hands(), (1.0, 0.0, 0.1))
        elif tau < U["hitS"]:
            football.point_ball(ball, dropped.lerp(foot, progress(tau, U["dropS"], U["hitS"]) ** 1.6), (1.0, 0.0, 0.1))
        elif tau < U["blockS"]:
            football.point_ball(ball, foot.lerp(met, progress(tau, U["hitS"], U["blockS"])), (0.6, 0.0, 0.8))
        else:
            rolling = min(tau - U["blockS"], loose.rest_at)
            football.point_ball(ball, loose.at(tau - U["blockS"]), (math.cos(8.0 * rolling), 0.3, math.sin(8.0 * rolling)))

    def signals(play, tau):
        for name, man in officials.items():
            at, made = spots[name], play == ("punt" if name == "back" else "keep")
            man.place((*at, 0.0), facing_deg(unit(at, me.fig.root.location)))
            man.pose(poses.mix(poses.STAND, P["touchdown" if name == "back" else "safety"], beat(O[name], "signalS", tau) if made else 0.0))
            man.plant()

    def eyes():
        return riding(me.fig, state["way"], state["metres"], R, state["still"])

    def ahead():
        x, y, z = eyes()
        return (x + state["way"][0] * CFG["aheadM"], y + state["way"][1] * CFG["aheadM"], z)

    pov = Pov(timing, CFG, me.fig, {"eyes": eyes, "ahead": ahead, "me": lambda: (*me.fig.root.location[:2], 0.0), "ball": lambda: tuple(ball.location), "line": lambda: (line, 0.0, 0.0), "corner": lambda: (goal, side, 0.0),
                                    "rusher": lambda: (*rushers[0].fig.root.location[:2], 0.0), **{n: (lambda s=s: (*s, 0.0)) for n, s in spots.items()}})

    def update(t):
        play, tau = pov.now(t)
        (punt if play == "punt" else keep)(tau)
        state["was"] = None
        if play == "keep":                                               # where the chasers were a moment ago, for the way they face
            keep(tau - Q["stepS"])
            state["was"] = {"at": [rush(i, play, tau - Q["stepS"]) for i in range(len(rushers))]}
            keep(tau)
        rushing(play, tau)
        the_ball(play, tau)
        signals(play, tau)
        pov.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *pov.targets(), *[x for o in officials.values() for x in o.targets()], *[x for p in (me, *rushers) for x in p.targets()]], cuts=pov.cuts())
