"""sport-pick-miss: one free throw, down 2 with 1 second left, seen through the shooter's own eyes: make it,
or miss it on purpose?

"Me" at the line is the camera. Three shots on one clock (seconds from when the ball leaves his hands): the one
that drops, after which the other team takes the ball out and throws it in; the hard one off the front of the rim
that a team-mate puts back; and the one meant to miss that goes in."""
import math

from lib import lighting, poses, rig
from lib.figure import Figure
from lib.motion import Flight, ease, lerp, unit
from lib.pov import Pov
from lib.timing import progress
from sports import basketball as bb

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
CFG = {
    "gravityMs2": 9.81, "me": {"heightM": 1.96, "at": (0.0, 8.28)},
    # the men along the lane, from the basket out: (metres from the middle, metres along the court)
    "lane": {"dark": [(2.78, 12.15), (-2.78, 12.15), (-2.78, 10.05)], "blue": [(2.78, 11.05), (-2.78, 11.05)], "heightM": 2.03},
    "behind": {"dark": [(4.6, 5.6)], "blue": [(-4.9, 5.9), (1.5, 3.9)]},
    "ref": {"heightM": 1.86, "at": (-4.7, 13.3), "pointS": 0.35, "swingS": (0.6, 0.85), "up": {**poses.STAND, "shoulder_r": (-176, 4, 0), "elbow_r": (-4, 0, 0)}, "down": {**poses.STAND, "shoulder_r": (-78, 0, 0), "elbow_r": (-10, 0, 0)}},
    "make": {"airS": 0.95},
    # after the make: the man under the basket takes it out behind the line and throws it in to the third man
    "inbound": {"who": 0, "to": 2, "grabS": (1.15, 1.55), "ballAt": (0.25, 12.9), "outAt": (1.6, 14.85), "outS": (1.55, 2.5), "throwS": 2.75, "airS": 0.5, "runTo": (-4.6, 10.6), "runS": (1.3, 2.7), "joyS": (3.9, 4.4)},
    "miss": {"airS": 0.40, "hit": (0.02, -0.262, 0.03), "bounceS": 0.80, "who": 0, "goS": (0.35, 1.05), "at": (0.55, 11.35), "riseS": (0.85, 1.15), "jumpS": (0.92, 1.62), "jumpM": 0.55,
             "tipS": 0.22, "putS": 0.34, "fallS": (1.55, 1.95), "joyS": (2.1, 2.6)},
    "oops": {"airS": 0.52, "hit": (0.03, 0.215, 0.04), "bounceS": 0.62},
    "boxM": 0.55, "boxS": (0.3, 1.0), "holdReachM": 0.17, "spinRadS": 9.0,
    "takes": [{"when": ("scene", "hook"), "play": "make"}, {"when": ("word", "But after", "why"), "play": "miss"}, {"when": ("word", "In 2018", "twist"), "play": "oops"}, {"when": ("scene", "loop"), "play": "make"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -2.6}, {"when": ("word", "Pick", "hook"), "v": -1.0}, {"when": ("sceneEnd", "hook"), "v": -0.74}, {"when": ("sceneEnd", "count"), "v": -0.66},
        {"when": ("word", "made", "wrong"), "v": 0.1}, {"when": ("word", "Now", "wrong"), "v": 1.15}, {"when": ("word", "They", "wrong"), "v": 2.45}, {"when": ("word", "in, and", "wrong"), "v": 3.2}, {"when": ("sceneEnd", "wrong"), "v": 5.2},
        {"when": ("scene", "why"), "v": 0.35, "cut": True}, {"when": ("word", "But after", "why", -0.01), "v": 2.3},
        {"when": ("word", "But after", "why"), "v": -0.05, "cut": True}, {"when": ("word", "anyone", "why"), "v": 0.45}, {"when": ("sceneEnd", "why"), "v": 1.15},
        {"when": ("scene", "again"), "v": -1.5, "cut": True}, {"when": ("word", "throw", "again"), "v": -0.45}, {"when": ("word", "front", "again"), "v": 0.05}, {"when": ("sceneEnd", "again"), "v": 0.5},
        {"when": ("word", "grabs", "win"), "v": 1.15}, {"when": ("word", "back in", "win"), "v": 1.7}, {"when": ("sceneEnd", "win"), "v": 4.4},
        {"when": ("scene", "twist"), "v": 0.15, "cut": True}, {"when": ("word", "rim", "twist"), "v": 0.41}, {"when": ("word", "In 2018", "twist", -0.01), "v": 0.75},
        {"when": ("word", "In 2018", "twist"), "v": -1.6, "cut": True}, {"when": ("word", "to miss", "twist"), "v": 0.1}, {"when": ("word", "went in", "twist", 0.2), "v": 1.25}, {"when": ("sceneEnd", "twist"), "v": 2.4},
        {"when": ("scene", "loop"), "v": -3.2, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -0.9},
    ],
    "outside": [{"from": ("scene", "why"), "to": ("scene", "again")}, {"from": ("scene", "twist"), "to": ("scene", "loop")}],
    "fStop": 9.0,
    "camera": [
        {"when": ("scene", "hook"), "lookOn": "rim", "look": (0, 0, -1.3), "fov": 78.0},
        {"when": ("word", "Pick", "hook"), "lookOn": "rim", "look": (0, 0, -0.9), "fov": 72.0},
        {"when": ("sceneEnd", "count"), "lookOn": "rim", "look": (0, 0, -0.5), "fov": 64.0},
        {"when": ("word", "made", "wrong"), "lookOn": "rim", "look": (0, 0, -0.2), "fov": 66.0},
        {"when": ("word", "Now", "wrong", 0.2), "lookOn": "rim", "look": (0, 0, -1.5), "fov": 72.0},
        {"when": ("word", "it is", "wrong"), "lookOn": "taker", "look": (-0.3, 0, 1.2), "fov": 62.0},
        {"when": ("word", "They", "wrong"), "lookOn": "ball", "look": (0, 0, -0.3), "fov": 62.0},
        {"when": ("word", "in, and", "wrong", 0.1), "lookOn": "getter", "look": (0, 0, 1.3), "fov": 66.0},
        {"when": ("sceneEnd", "wrong"), "lookOn": "getter", "look": (0, 0, 1.4), "fov": 54.0},
        {"when": ("scene", "why"), "on": "me", "eye": (1.5, -3.6, 2.2), "look": (0.3, 3.2, 1.6), "fov": 62.0, "cut": True},
        {"when": ("word", "But after", "why", -0.001), "on": "me", "eye": (1.8, -3.2, 2.1), "look": (0.5, 3.6, 1.5), "fov": 60.0},
        {"when": ("word", "But after", "why"), "on": "me", "eye": (-1.6, -3.5, 1.9), "look": (0.5, 3.4, 2.0), "fov": 62.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "me", "eye": (-1.5, -2.7, 1.8), "look": (0.5, 3.6, 2.2), "fov": 60.0},
        {"when": ("scene", "again"), "lookOn": "rim", "look": (0, 0, -1.2), "fov": 78.0, "cut": True},
        {"when": ("word", "throw", "again"), "lookOn": "rim", "look": (0, 0, -0.6), "fov": 68.0},
        {"when": ("sceneEnd", "again"), "lookOn": "rim", "look": (0, 0, -0.1), "fov": 60.0},
        {"when": ("word", "grabs", "win"), "lookOn": "ball", "look": (-0.2, 0, -0.5), "fov": 64.0},
        {"when": ("word", "back in", "win"), "lookOn": "rim", "look": (0.1, 0, -0.6), "fov": 66.0},
        {"when": ("word", "You", "win"), "lookOn": "mate", "look": (0, 0, 1.45), "fov": 64.0},
        {"when": ("sceneEnd", "win"), "lookOn": "mate", "look": (0, 0, 1.5), "fov": 74.0},
        {"when": ("scene", "twist"), "on": "rim", "eye": (1.7, -1.5, 0.75), "look": (0.0, -0.1, 0.05), "fov": 52.0, "cut": True},
        {"when": ("word", "In 2018", "twist", -0.001), "on": "rim", "eye": (1.5, -1.3, 0.60), "look": (0.0, -0.15, 0.15), "fov": 50.0},
        {"when": ("word", "In 2018", "twist"), "on": "me", "eye": (1.5, 2.6, 1.3), "look": (0.0, 0.0, 1.65), "fov": 52.0, "cut": True},
        {"when": ("word", "to miss", "twist", -0.001), "on": "me", "eye": (1.3, 2.2, 1.4), "look": (0.0, 0.0, 1.75), "fov": 52.0},
        {"when": ("word", "to miss", "twist"), "on": "rim", "eye": (1.9, -3.2, -1.2), "look": (0.0, 0.0, 0.1), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "twist"), "on": "rim", "eye": (1.6, -2.8, -1.3), "look": (0.0, 0.0, -0.3), "fov": 50.0},
        {"when": ("scene", "loop"), "lookOn": "rim", "look": (0, 0, -1.4), "fov": 80.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "lookOn": "rim", "look": (0, 0, -0.9), "fov": 72.0},
    ],
}


def build(timing):
    nets = bb.court("nba")
    lighting.indoor_arena()
    ball, rim, G = bb.ball(), bb.basket_center(1), bb.POSES
    M, I, S, W, RE = CFG["me"], CFG["inbound"], CFG["miss"], CFG["oops"], CFG["ref"]
    g, reach = (0.0, 0.0, -CFG["gravityMs2"]), CFG["holdReachM"]
    me, ref = Figure("me", M["heightM"], BLUE, outfit=bb.OUTFIT), Figure("ref", RE["heightM"], GREY)
    men = {side: [Figure(f"{side} {i}", CFG["lane"]["heightM"] - 0.03 * i, kit, outfit=bb.OUTFIT) for i in range(len(CFG["lane"][side]))] for side, kit in (("dark", DARK), ("blue", BLUE))}
    for side, kit in (("dark", DARK), ("blue", BLUE)):
        for i, at in enumerate(CFG["behind"][side]):
            bb.stand(Figure(f"{side} behind {i}", 1.98, kit, outfit=bb.OUTFIT), at, unit(at, rim), G["lane"])
    taker, getter, mate = men["dark"][I["who"]], men["dark"][I["to"]], men["blue"][S["who"]]

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def moved(a, b, k):
        return tuple(lerp(p, q, k) for p, q in zip(a, b))

    def along(fig, a, b, k, pose, way=None):
        """A man at a run from a to b, k of the way; there he stands in pose, facing way."""
        at, pace = moved(a, b, k), math.sin(math.pi * k)
        bb.stand(fig, at, unit(a, b) if pace > 0.3 or way is None else way, poses.mix(pose, poses.sprint(math.dist(a, at) / poses.STRIDE_M), pace))
        return at

    def boxing(side, i, tau):
        """A man along the lane: he steps in toward the basket for the rebound."""
        at = CFG["lane"][side][i]
        k = ease(progress(tau, *CFG["boxS"]))
        in_to = moved(at, rim, CFG["boxM"] / math.dist(at, rim[:2]) * k)
        bb.stand(men[side][i], in_to, unit(at, rim), poses.mix(G["lane"], G["guard"], k))

    def taking_out(tau):
        """After a make: one man picks the ball out of the net, runs it behind the line and throws it in; the other gets it."""
        home, pick = CFG["lane"]["dark"][I["who"]], I["ballAt"]
        if tau < I["grabS"][1]:
            at = along(taker, home, (pick[0] + 0.45, pick[1] - 0.1), beat(I, "grabS", tau), poses.mix(G["lane"], G["hold"], beat(I, "grabS", tau)), unit(home, pick))
        else:
            at = along(taker, (pick[0] + 0.45, pick[1] - 0.1), I["outAt"], beat(I, "outS", tau), poses.mix(G["hold"], G["release"], ease(progress(tau, I["throwS"] - 0.25, I["throwS"]))), unit(I["outAt"], I["runTo"]))
        held = bb.in_hands(taker, reach)
        caught = ease(progress(tau, I["throwS"], I["throwS"] + I["airS"]))
        pose = poses.mix(poses.mix(G["lane"], G["hold"], caught), poses.CELEBRATE, beat(I, "joyS", tau))
        along(getter, CFG["lane"]["dark"][I["to"]], I["runTo"], beat(I, "runS", tau), pose, unit(I["runTo"], at))
        return held, bb.in_hands(getter, reach)

    def putting_back(tau):
        """After the miss: he runs in, goes up, takes it at the top and puts it back; returns his hands."""
        home = CFG["lane"]["blue"][S["who"]]
        k = beat(S, "goS", tau)
        pose = poses.mix(poses.mix(G["lane"], poses.sprint(tau), 0.6 * math.sin(math.pi * k)), G["contest"] | {"shoulder_l": (-160, -10, 0), "shoulder_r": (-160, 10, 0)}, beat(S, "riseS", tau))
        pose = poses.mix(poses.mix(pose, G["hold"], beat(S, "fallS", tau)), poses.CELEBRATE, beat(S, "joyS", tau))
        way = unit(S["at"], rim) if tau < S["joyS"][0] else unit(S["at"], M["at"])
        bb.stand(mate, moved(home, S["at"], k), way, pose, S["jumpM"] * math.sin(math.pi * progress(tau, *S["jumpS"])))
        return bb.in_hands(mate, reach)

    def shoot(tau):
        return bb.jump_shot(me, M["at"], (0.0, 1.0), tau, 0.0)

    let_go = shoot(0.0)
    hit = {name: [a + b for a, b in zip(rim, CFG[name]["hit"])] for name in ("miss", "oops")}
    caught_s = S["airS"] + S["bounceS"]
    paths = {"make": [Flight(let_go, rim, g, CFG["make"]["airS"])],
             "miss": [Flight(let_go, hit["miss"], g, S["airS"]), Flight(hit["miss"], putting_back(caught_s), g, S["bounceS"])],
             "oops": [Flight(let_go, hit["oops"], g, W["airS"]), Flight(hit["oops"], rim, g, W["bounceS"])]}
    put = Flight(putting_back(caught_s + S["tipS"]), rim, g, S["putS"])
    made = {"make": CFG["make"]["airS"], "miss": caught_s + S["tipS"] + S["putS"], "oops": W["airS"] + W["bounceS"]}
    taken = I["grabS"][1]
    thrown = Flight(taking_out(I["throwS"])[0], taking_out(I["throwS"] + I["airS"])[1], g, I["airS"])

    def where(play, tau):
        """The ball, tau seconds after it left my hands."""
        since = tau
        for leg in paths[play]:
            if since < leg.seconds:
                return leg.at(since)
            since -= leg.seconds
        if play == "miss" and tau < made["miss"]:
            return putting_back(tau) if since < S["tipS"] else put.at(since - S["tipS"])
        if play != "make" or tau < taken:
            return bb.through_net(1, tau - made[play])
        if tau < I["throwS"]:
            return moved(bb.through_net(1, taken - made[play]), taking_out(tau)[0], ease(progress(tau, taken, taken + 0.2)))
        return thrown.at(tau - I["throwS"]) if tau < I["throwS"] + I["airS"] else taking_out(tau)[1]

    def referee(play, tau):
        """He counts it once it is through."""
        since = tau - made[play]
        pose = poses.mix(poses.mix(poses.STAND, RE["up"], ease(since / RE["pointS"])), RE["down"], ease(progress(since, *RE["swingS"])))
        bb.stand(ref, RE["at"], unit(RE["at"], M["at"]), pose)

    spot = lambda fig: (lambda: (*fig.root.location[:2], 0.0))
    pov = Pov(timing, CFG, me, {"ball": lambda: tuple(ball.location), "rim": lambda: rim, "me": lambda: (*M["at"], 0.0), "taker": spot(taker), "getter": spot(getter), "mate": spot(mate)})

    def update(t):
        play, tau = pov.now(t)
        in_hands = shoot(tau)
        for side in men:
            for i in range(len(men[side])):
                boxing(side, i, tau)
        if play == "make" and tau > I["grabS"][0]:
            taking_out(tau)
        elif play == "miss" and tau > S["goS"][0]:
            putting_back(tau)
        ball.location = in_hands if tau < 0 else where(play, tau)
        ball.rotation_euler = (CFG["spinRadS"] * max(0.0, tau), 0.0, 0.0)
        bb.swing(nets[1], tau - made[play] if tau > made[play] else None)
        referee(play, tau)
        pov.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *pov.targets(), *[x for f in (me, ref, *men["dark"], *men["blue"]) for x in f.targets()]], cuts=pov.cuts())
