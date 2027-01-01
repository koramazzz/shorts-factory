"""sport-pick-sideline: a kickoff dying beside the sideline, seen through the returner's own eyes: pick it
up, or step out of bounds first?

"Me" waits at his own 5 and is the camera. Every take is the same kick on one clock (seconds from when his hands
touch the ball): picked up inside the line and hit at once, or touched with a foot on the white border. A camera
above the field shows the 35 yards between the two."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.figure import Figure
from lib.motion import Bounce, Flight, ease, facing_deg, lerp, unit
from lib.pov import Pov
from lib.timing import progress
from sports import football

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
P = football.POSES
CFG = {
    "gravityMs2": 9.81, "menM": 1.86, "yards": {"five": 5.0, "forty": 40.0},
    # the kick: out of the sky, then hopping along the sideline until it lies this far inside it
    "kick": {"insideM": 0.50, "fromM": (26.0, 3.0, 24.0), "airS": 1.5, "hopsAt": -2.75, "ms": (-7.2, -1.1, 4.6), "restitution": 0.46, "grip": 0.58, "tumble": (5.0, 2.0)},
    # places round the ball are (metres downfield, metres toward the middle of the field)
    "wait": (-2.1, 1.0),
    "pick": {"at": (-0.42, 0.28), "goS": (-1.0, -0.25), "bendS": (-0.75, -0.05), "riseS": (0.12, 0.55), "runM": 1.3, "runS": (0.25, 0.95), "fallS": (0.95, 1.45), "backM": 0.5, "liftM": 0.13},
    "step": {"at": (-0.16, -0.82), "goS": (-2.0, -0.95), "bendS": (-0.85, -0.05), "riseS": (0.35, 0.95)},
    "hands": {"pole": (0.0, 0.0, 1.0), "apartM": 0.10, "aboveM": 0.05, "wristBackM": 0.13},
    "tacklers": [{"from": (17.0, 2.2), "at": (1.45, 0.25), "aside": (2.9, 1.7), "heightM": 1.92}, {"from": (19.5, 5.2), "at": (1.7, 1.25), "aside": (4.0, 3.1), "heightM": 1.88}],
    "chase": {"s": (-1.6, 0.95), "wrapS": (0.75, 1.15), "liftM": 0.12},
    "blockers": [{"man": (9.0, 6.5), "on": (9.8, 6.2)}, {"man": (13.0, 9.0), "on": (13.8, 8.8)}],
    "official": {"heightM": 1.84, "at": (4.4, -1.5), "signalS": (0.25, 0.6), "hz": 1.5,
                 "open": {"shoulder_l": (-165, -28, 0), "shoulder_r": (-165, 28, 0), "elbow_l": (-10, 0, 0), "elbow_r": (-10, 0, 0)},
                 "crossed": {"shoulder_l": (-165, 20, 0), "shoulder_r": (-165, -20, 0), "elbow_l": (-16, 0, 0), "elbow_r": (-16, 0, 0)}},
    "marks": {"look": {"color": (1.0, 0.70, 0.12), "strength": 5.0, "alpha": 0.92}, "radiusM": 0.13, "liftM": 0.10, "halfWidthM": 11.0, "growS": 0.7},
    "spans": [
        {"mark": "five", "from": ("word", "starts", "wrong"), "to": ("scene", "why")},
        {"mark": "five", "from": ("scene", "why"), "to": ("word", "And if", "why")}, {"mark": "back", "from": ("word", "goes", "why"), "to": ("word", "And if", "why")},
        {"mark": "forty", "from": ("word", "goes", "why", 0.4), "to": ("word", "And if", "why")},
        {"mark": "five", "from": ("word", "That is", "win"), "to": ("scene", "twist")}, {"mark": "back", "from": ("word", "That is", "win", 0.1), "to": ("scene", "twist")},
        {"mark": "forty", "from": ("word", "That is", "win", 0.5), "to": ("scene", "twist")},
    ],
    "takes": [{"when": ("scene", "hook"), "play": "pick"}, {"when": ("word", "And if", "why"), "play": "step"}, {"when": ("scene", "loop"), "play": "pick"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -2.9}, {"when": ("word", "sideline", "hook"), "v": -1.25}, {"when": ("sceneEnd", "hook"), "v": -0.80}, {"when": ("sceneEnd", "count"), "v": -0.55},
        {"when": ("word", "picked", "wrong"), "v": 0.0}, {"when": ("word", "They", "wrong"), "v": 0.45}, {"when": ("word", "at once", "wrong", 0.3), "v": 1.5}, {"when": ("word", "And if", "why", -0.01), "v": 2.2},
        {"when": ("word", "And if", "why"), "v": -1.6, "cut": True}, {"when": ("word", "touch", "why"), "v": -0.1}, {"when": ("sceneEnd", "why"), "v": 0.3},
        {"when": ("scene", "again"), "v": -2.6, "cut": True}, {"when": ("word", "foot", "again"), "v": -1.3}, {"when": ("word", "Then", "again"), "v": -0.75}, {"when": ("sceneEnd", "again"), "v": 0.05},
        {"when": ("word", "referee", "win"), "v": 0.55}, {"when": ("sceneEnd", "win"), "v": 3.0},
        {"when": ("scene", "twist"), "v": -2.3, "cut": True}, {"when": ("word", "own 3", "twist"), "v": 0.0}, {"when": ("sceneEnd", "twist"), "v": 2.6},
        {"when": ("scene", "loop"), "v": -4.2, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -0.95},
    ],
    "outside": [{"from": ("word", "starts", "wrong"), "to": ("scene", "again")}, {"from": ("word", "That is", "win"), "to": ("scene", "loop")}],
    "fStop": 11.0,
    "camera": [
        {"when": ("scene", "hook"), "lookOn": "ball", "look": (0, 0, 0.1), "fov": 62.0},
        {"when": ("word", "sideline", "hook"), "lookOn": "ball", "look": (0.5, 0.1, 0.25), "fov": 76.0},
        {"when": ("sceneEnd", "hook"), "lookOn": "ball", "look": (0.3, 0, 0.15), "fov": 72.0},
        {"when": ("sceneEnd", "count"), "lookOn": "ball", "look": (0.2, 0, 0.1), "fov": 68.0},
        {"when": ("word", "picked", "wrong"), "lookOn": "ball", "look": (0.1, 0, 0.0), "fov": 76.0},
        {"when": ("word", "They", "wrong"), "lookOn": "tackler", "look": (0, 0, 1.2), "fov": 84.0},
        {"when": ("word", "starts", "wrong", -0.001), "lookOn": "tackler", "look": (0, 0, 1.0), "fov": 84.0},
        {"when": ("word", "starts", "wrong"), "on": "five", "eye": (-10.0, 5.0, 11.5), "look": (12.0, -3.5, -1.0), "fov": 72.0, "cut": True},
        {"when": ("word", "And if", "why", -0.001), "on": "five", "eye": (-11.5, 5.0, 14.0), "look": (14.0, -3.0, 0.0), "fov": 72.0},
        {"when": ("word", "And if", "why"), "on": "spot", "eye": (3.0, 2.0, 1.15), "look": (-0.2, -0.5, 0.62), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "spot", "eye": (1.9, 1.15, 0.62), "look": (-0.15, -0.5, 0.30), "fov": 50.0},
        {"when": ("scene", "again"), "lookOn": "ball", "look": (0, 0, 0.1), "fov": 70.0, "cut": True},
        {"when": ("word", "foot", "again"), "eyeOn": "eyes", "eye": (0.02, 0.20, 0), "lookOn": "ball", "look": (0, -0.34, 0.0), "fov": 84.0},
        {"when": ("word", "Then", "again"), "eyeOn": "eyes", "eye": (0.02, 0.14, 0), "lookOn": "ball", "look": (0, -0.20, 0.0), "fov": 84.0},
        {"when": ("sceneEnd", "again"), "lookOn": "ball", "look": (0, -0.1, 0.0), "fov": 80.0},
        {"when": ("word", "referee", "win", 0.2), "lookOn": "official", "look": (0, 0, 1.35), "fov": 62.0},
        {"when": ("word", "That is", "win", -0.001), "lookOn": "official", "look": (0, 0, 1.4), "fov": 54.0},
        {"when": ("word", "That is", "win"), "on": "five", "eye": (-10.5, 5.0, 12.5), "look": (14.0, -3.0, 0.0), "fov": 74.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "five", "eye": (-8.0, 4.5, 12.0), "look": (17.0, -3.0, 0.0), "fov": 72.0},
        {"when": ("scene", "twist"), "on": "spot", "eye": (4.4, 3.6, 1.9), "look": (-0.6, -0.3, 0.75), "fov": 56.0, "cut": True},
        {"when": ("sceneEnd", "twist"), "on": "spot", "eye": (2.6, 3.0, 1.3), "look": (-0.1, -0.6, 0.75), "fov": 54.0},
        {"when": ("scene", "loop"), "lookOn": "ball", "look": (0, 0, 0.1), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "lookOn": "ball", "look": (0.3, 0, 0.15), "fov": 74.0},
    ],
}


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    K, I, S, H, C, O, L = (CFG[k] for k in ("kick", "pick", "step", "hands", "chase", "official", "marks"))
    five, forty = (football.yard_line_x(CFG["yards"][k], -1) for k in ("five", "forty"))
    side, radius = -football.DIMENSIONS["halfWidthM"], football.DIMENSIONS["ballShortCircM"] / (2 * math.pi)
    spot = (five, side + K["insideM"], radius)
    me = football.Player("me", CFG["menM"], BLUE)
    tacklers = [football.Player(f"tackler {i}", m["heightM"], DARK) for i, m in enumerate(CFG["tacklers"])]
    official = Figure("official", O["heightM"], GREY)
    ball = football.ball()

    def near(p):
        return (spot[0] + p[0], spot[1] + p[1])

    for i, b in enumerate(CFG["blockers"]):
        man, on = near(b["man"]), near(b["on"])
        football.Player(f"blocker {i}", CFG["menM"], BLUE).stand(man, unit(man, on), P["block"])
        football.Player(f"blocked {i}", CFG["menM"] + 0.04, DARK).stand(on, unit(on, man), P["block"])

    # its hops, moved so that they end on the spot; before them it falls out of the sky
    hop = Bounce((0.0, 0.0, radius), K["ms"], radius, K["restitution"], K["grip"], CFG["gravityMs2"])
    lands = (spot[0] - hop.rest[0], spot[1] - hop.rest[1], radius)
    fall = Flight([a + b for a, b in zip(lands, K["fromM"])], lands, (0.0, 0.0, -CFG["gravityMs2"]), K["airS"])

    def kicked(tau):
        since = tau - K["hopsAt"]
        if since < 0:
            return fall.at(K["airS"] + since)
        return [a + b for a, b in zip((lands[0], lands[1], 0.0), hop.at(since))]

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def hands_on(at, share):
        """Both hands brought to a ball at this place from where his pose has them."""
        across = Vector((-facing[1], facing[0], 0.0)) * H["apartM"]
        back = Vector((-facing[0], -facing[1], 0.0)) * H["wristBackM"]
        for arm, s in (("_l", 1), ("_r", -1)):
            goal = Vector(at) + across * s + back + Vector((0.0, 0.0, H["aboveM"] + H["wristBackM"] * 0.5))
            me.fig.reach(arm, Vector(me.fig.position(f"wrist{arm}")).lerp(goal, share), H["pole"])

    facing = [1.0, 0.0]

    def face(way):
        facing[:] = way

    def pick(tau):
        """He bends to it, comes up with it and is hit; returns the ball in his arm and its axis."""
        at, run, down = near(I["at"]), beat(I, "runS", tau), beat(I, "fallS", tau)
        go, rise = beat(I, "goS", tau), beat(I, "riseS", tau)
        here = [lerp(a, b, go) for a, b in zip(near(CFG["wait"]), at)]
        face(unit((0, 0), [lerp(a, b, rise) for a, b in zip(unit(here, spot), (1.0, 0.0))]))
        bend = poses.mix(P["await"], P["pickUp"], beat(I, "bendS", tau))
        pose = poses.mix(bend, {**poses.mix(P["stance"], poses.sprint(I["runM"] * run / poses.STRIDE_M), 0.8), **P["tuck"]}, rise)
        me.stand((here[0] + I["runM"] * run - I["backM"] * down, here[1]), facing, poses.mix(pose, P["onBack"], down))
        me.fig.root.location.z += I["liftM"] * down
        held, axis = me.tucked_ball()
        if tau < I["riseS"][1]:
            hands_on(Vector(spot).lerp(held, rise), beat(I, "bendS", tau) * (1 - rise))
        return Vector(spot).lerp(held, rise), axis

    def step(tau):
        """He walks round it onto the white border, and only then bends and touches it."""
        go, rise = beat(S, "goS", tau), beat(S, "riseS", tau)
        here = [lerp(a, b, go) for a, b in zip(near(CFG["wait"]), near(S["at"]))]
        way = unit(here, spot)
        if rise > 0:
            look = unit(here, near(O["at"]))
            way = unit((0, 0), [lerp(a, b, rise) for a, b in zip(way, look)])
        face(way)
        metres = math.dist(near(CFG["wait"]), near(S["at"])) * go
        walking = math.sin(math.pi * progress(tau, *S["goS"]))
        pose = poses.mix(poses.mix(P["await"], P["stance"], rise), poses.sprint(metres / poses.STRIDE_M), 0.45 * walking)
        bend = beat(S, "bendS", tau) * (1 - rise)
        me.stand(here, facing, poses.mix(pose, P["pickUp"], bend))
        if bend > 0:
            hands_on(spot, bend)

    def chase(play, tau):
        """The men coming at him: they hit him when he has the ball inside, and pull up when he is out."""
        for man, spec in zip(tacklers, CFG["tacklers"]):
            goal = near(spec["at"] if play == "pick" else spec["aside"])
            at = man.go(near(spec["from"]), goal, progress(tau, *C["s"]))
            wrap = beat(C, "wrapS", tau) if play == "pick" else 0.0
            if wrap > 0:
                down = beat(I, "fallS", tau)
                way = unit(at, me.fig.root.location)
                man.stand(at, way, poses.mix(poses.mix(P["stance"], P["wrap"], wrap), P["onFront"], down * (spec is CFG["tacklers"][0])))
                man.fig.root.location.z += C["liftM"] * down * (spec is CFG["tacklers"][0])

    def the_official(play, tau):
        at, k = near(O["at"]), beat(O, "signalS", tau) if play == "step" else 0.0
        sweep = poses.mix(O["open"], O["crossed"], 0.5 - 0.5 * math.cos(2 * math.pi * O["hz"] * max(0.0, tau - O["signalS"][0])))
        official.place((*at, 0.0), facing_deg(unit(at, me.fig.root.location)))
        official.pose(poses.onto(poses.STAND, sweep, k))
        official.plant()

    gold, z = draw.glow("gold", L["look"]), L["liftM"]
    inner = spot[1] + 2 * L["halfWidthM"]
    marks = {name: draw.tube(name, pts, L["radiusM"], gold) for name, pts in {
        "five": [(five, side, z), (five, inner, z)], "forty": [(forty, side, z), (forty, inner, z)], "back": [(five, spot[1] + 3.0, z), (forty, spot[1] + 3.0, z)]}.items()}
    pov = Pov(timing, CFG, me.fig, {"ball": lambda: tuple(ball.location), "spot": lambda: (spot[0], spot[1], 0.0), "five": lambda: (five, side + 4.0, 0.0),
                                    "tackler": lambda: (*tacklers[0].fig.root.location[:2], 0.0), "official": lambda: (*near(O["at"]), 0.0)}, marks)

    def update(t):
        play, tau = pov.now(t)
        a, b = K["tumble"]
        spin = min(tau, K["hopsAt"] + hop.rest_at)
        tumbling = (math.cos(a * spin), math.sin(b * spin) * 0.4, math.sin(a * spin) * (tau < K["hopsAt"] + hop.rest_at))
        if play == "pick":
            held, axis = pick(tau)
            football.point_ball(ball, *((held, axis) if tau > 0 else (kicked(tau), tumbling)))
        else:
            step(tau)
            football.point_ball(ball, kicked(tau), tumbling)
        chase(play, tau)
        the_official(play, tau)
        pov.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *pov.targets(), *official.targets(), *[x for p in (me, *tacklers) for x in p.targets()]], cuts=pov.cuts())
