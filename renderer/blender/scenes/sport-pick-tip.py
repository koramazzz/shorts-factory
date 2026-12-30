"""sport-pick-tip: 0.2 seconds left, seen through the player's own eyes: catch the pass, or tip it?

One man under the +Y basket is the camera (his head is left out of the picture); a team-mate throws him the
same pass from behind the baseline every time. Two takes, each on its own clock (seconds from when the ball reaches
him): the catch and shot, and the tip. A referee beside the lane waves the basket off or counts it."""
import math

from lib import lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp
from lib.timing import progress
from sports import basketball as bb

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
REACH = {**bb.POSES["guard"], "shoulder_l": (-82, -10, 0), "shoulder_r": (-82, 10, 0), "elbow_l": (-42, 0, 0), "elbow_r": (-42, 0, 0), "fingers_l": (12, 20, 0), "fingers_r": (12, 20, 0)}
HOLD = {**bb.POSES["hold"], "shoulder_l": (-58, 8, 0), "shoulder_r": (-58, -8, 0), "elbow_l": (-72, 0, 0), "elbow_r": (-72, 0, 0)}
TIP = {**bb.POSES["release"], "shoulder_l": (-148, -8, 0), "shoulder_r": (-152, 6, 0), "elbow_l": (-22, 0, 0), "elbow_r": (-14, 0, 0), "fingers_l": (6, 12, 0), "fingers_r": (6, 12, 0)}
CFG = {
    "gravityMs2": 9.81,
    "me": {"heightM": 2.02, "at": (0.85, 11.30)}, "passer": {"heightM": 1.95, "at": (-3.9, 14.85)}, "ref": {"heightM": 1.86, "at": (-4.4, 11.0)},
    "guards": [{"at": (1.75, 12.05), "heightM": 2.06}, {"at": (-4.2, 13.6), "heightM": 2.02}], "mates": [(-3.0, 8.6), (-5.6, 9.2)], "marks": [(-2.0, 9.4), (-5.0, 8.2)],
    "throw": {"beforeS": 0.3, "restS": (0.3, 0.9)}, "holdReachM": 0.17,
    # the catch: reaching, turning to the rim, up with the shot; the tip: up to meet the ball over the rim
    "catch": {"passS": 0.80, "leaveS": 0.80, "airS": 0.75, "jumpM": 0.40, "reach": (-1.35, -0.95), "grab": (0.0, 0.18), "turn": (0.10, 0.50), "load": (0.15, 0.50), "rise": (0.50, 0.80), "air": (0.60, 1.20), "down": (1.15, 1.6), "look": (1.7, 2.4)},
    "tip": {"passS": 0.95, "leaveS": 0.0, "airS": 0.30, "jumpM": 0.62, "reach": (-1.7, -0.9), "load": (-0.95, -0.50), "rise": (-0.50, -0.12), "air": (-0.42, 0.42), "down": (0.25, 0.75), "look": (0.8, 1.4)},
    "watchRim": 0.35, "tipFaces": 0.7,                                                              # how far he is already turned to the rim while he waits
    "takes": [{"when": ("scene", "hook"), "play": "catch"}, {"when": ("scene", "again"), "play": "tip"}, {"when": ("scene", "twist"), "play": "catch"}, {"when": ("scene", "loop"), "play": "catch"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.72}, {"when": ("word", "Pick", "hook"), "v": -0.42}, {"when": ("sceneEnd", "hook"), "v": -0.17},
        {"when": ("sceneEnd", "count"), "v": -0.07},
        {"when": ("word", "caught", "wrong"), "v": 0.05}, {"when": ("word", "The shot", "wrong"), "v": 0.30}, {"when": ("word", "goes in", "wrong", 0.35), "v": 1.55}, {"when": ("sceneEnd", "wrong"), "v": 4.4},
        {"when": ("scene", "why"), "v": -0.5, "cut": True}, {"when": ("word", "at least", "why"), "v": 0.06}, {"when": ("sceneEnd", "why"), "v": 0.62},
        {"when": ("scene", "again"), "v": -1.5, "cut": True}, {"when": ("word", "do not", "again"), "v": -0.85}, {"when": ("sceneEnd", "again"), "v": -0.06},
        {"when": ("word", "goes in", "win"), "v": 0.30}, {"when": ("word", "counts", "win"), "v": 1.1}, {"when": ("sceneEnd", "win"), "v": 3.0},
        {"when": ("scene", "twist"), "v": -0.9, "cut": True}, {"when": ("word", "Same catch", "twist"), "v": -0.05}, {"when": ("word", "it is good", "twist"), "v": 1.55}, {"when": ("sceneEnd", "twist"), "v": 2.8},
        {"when": ("scene", "loop"), "v": -1.25, "cut": True}, {"when": ("word", "So", "loop"), "v": -0.90}, {"when": ("sceneEnd", "loop"), "v": -0.73},
    ],
    "ref_calls": [{"when": ("scene", "hook"), "call": None}, {"when": ("word", "but", "wrong"), "call": "no"}, {"when": ("scene", "why"), "call": None},
                  {"when": ("word", "counts", "win", -0.2), "call": "good"}, {"when": ("scene", "twist"), "call": None}, {"when": ("word", "it is good", "twist", -0.1), "call": "good"}, {"when": ("scene", "loop"), "call": None}],
    "wave": {"hz": 1.7, "s": 0.35, "open": {"shoulder_l": (-62, -46, 0), "shoulder_r": (-62, 46, 0), "elbow_l": (-12, 0, 0), "elbow_r": (-12, 0, 0)},
             "crossed": {"shoulder_l": (-62, 26, 0), "shoulder_r": (-62, -26, 0), "elbow_l": (-22, 0, 0), "elbow_r": (-22, 0, 0)}},
    "good": {**poses.STAND, "shoulder_r": (-176, 4, 0), "elbow_r": (-4, 0, 0)}, "goodSwing": {**poses.STAND, "shoulder_r": (-78, 0, 0), "elbow_r": (-10, 0, 0)},
    "cheerFrom": ("word", "counts", "win"), "outside": [{"from": ("scene", "why"), "to": ("scene", "again")}],     # while the camera is not his eyes, he has a head
    "spinRadS": 9.0, "fStop": 9.0,
    "camera": [
        {"when": ("scene", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0.5, 0.0, -0.05), "fov": 80.0},
        {"when": ("word", "Pick", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0.25, 0.0, -0.10), "fov": 78.0},
        {"when": ("sceneEnd", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0.05, 0, -0.14), "fov": 76.0},
        {"when": ("sceneEnd", "count"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.10), "fov": 72.0},
        {"when": ("word", "caught", "wrong", 0.1), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.10), "fov": 80.0},
        {"when": ("word", "The shot", "wrong", 0.05), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, 0.0), "fov": 80.0},
        {"when": ("word", "goes in", "wrong", -0.05), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "rim", "look": (0, 0, 0.0), "fov": 84.0},
        {"when": ("word", "but", "wrong", 0.05), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "rim", "look": (0, 0, -0.3), "fov": 84.0},
        {"when": ("word", "referee", "wrong", 0.25), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ref", "look": (0, 0, 1.35), "fov": 54.0},
        {"when": ("sceneEnd", "wrong"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ref", "look": (0, 0, 1.35), "fov": 42.0},
        {"when": ("scene", "why"), "on": "me", "eye": (-2.5, -1.9, 1.5), "look": (-0.1, 0.1, 1.45), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "me", "eye": (-0.4, -3.1, 1.3), "look": (0.0, 0.1, 1.60), "fov": 50.0},
        {"when": ("scene", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "passer", "look": (0.6, 0, 1.6), "fov": 80.0, "cut": True},
        {"when": ("word", "do not", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, 0.0), "fov": 78.0},
        {"when": ("word", "toward", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.05), "fov": 80.0},
        {"when": ("sceneEnd", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "rim", "look": (0.0, 0.0, 0.35), "fov": 90.0},
        {"when": ("word", "counts", "win", -0.3), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "rim", "look": (0.0, 0.0, -0.4), "fov": 86.0},
        {"when": ("word", "counts", "win", 0.3), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ref", "look": (0, 0, 1.55), "fov": 54.0},
        {"when": ("sceneEnd", "win"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "mate", "look": (0, 0, 1.55), "fov": 74.0},
        {"when": ("scene", "twist"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, 0.0), "fov": 76.0, "cut": True},
        {"when": ("word", "Same catch", "twist"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.10), "fov": 80.0},
        {"when": ("word", "same shot", "twist"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "rim", "look": (0, 0, 0.0), "fov": 84.0},
        {"when": ("word", "it is good", "twist"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "rim", "look": (0, 0, -0.3), "fov": 84.0},
        {"when": ("sceneEnd", "twist"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ref", "look": (0, 0, 1.45), "fov": 60.0},
        {"when": ("scene", "loop"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "passer", "look": (0.6, 0, 1.6), "fov": 80.0, "cut": True},
        {"when": ("word", "So", "loop"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, 0.0), "fov": 76.0},
        {"when": ("sceneEnd", "loop"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0.5, 0, -0.05), "fov": 80.0},
    ],
}


def _way(a, b):
    return (b[0] - a[0], b[1] - a[1])


def build(timing):
    nets = bb.court("nba")
    lighting.indoor_arena()
    ball, rim, G = bb.ball(), bb.basket_center(1), bb.POSES
    M, PA, RE, W = CFG["me"], CFG["passer"], CFG["ref"], CFG["wave"]
    me, passer = (Figure(n, CFG[n]["heightM"], BLUE, outfit=bb.OUTFIT) for n in ("me", "passer"))
    ref = Figure("ref", RE["heightM"], GREY)
    others = [Figure(f"guard {i}", g["heightM"], DARK, outfit=bb.OUTFIT) for i, g in enumerate(CFG["guards"])]
    mates = [Figure(f"mate {i}", 2.0, BLUE, outfit=bb.OUTFIT) for i in range(len(CFG["mates"]))]
    marks = [Figure(f"mark {i}", 2.0, DARK, outfit=bb.OUTFIT) for i in range(len(CFG["marks"]))]
    g = (0.0, 0.0, -CFG["gravityMs2"])

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def jump(spec, tau):
        return spec["jumpM"] * math.sin(math.pi * progress(tau, *spec["air"]))

    def facing(S, share, tau):
        """Which way he faces: share of the way from the passer to the rim, and to the referee once it is over."""
        way = [lerp(a, b, share) for a, b in zip(_way(M["at"], PA["at"]), _way(M["at"], rim))]
        return [lerp(a, b, beat(S, "look", tau)) for a, b in zip(way, _way(M["at"], RE["at"]))]

    def catch(tau):
        """He takes the pass, turns to the rim and shoots; returns where his hands hold the ball."""
        S = CFG["catch"]
        pose = poses.mix(G["guard"], REACH, beat(S, "reach", tau))
        for name, move in (("grab", HOLD), ("load", G["load"]), ("rise", G["release"]), ("down", poses.STAND)):
            pose = poses.mix(pose, move, beat(S, name, tau))
        bb.stand(me, M["at"], facing(S, lerp(CFG["watchRim"], 1.0, beat(S, "turn", tau)), tau), pose, jump(S, tau))
        return bb.in_hands(me, CFG["holdReachM"])

    def tip(tau):
        """He goes up with both hands and only touches it on; returns the ball's place at his fingertips."""
        S = CFG["tip"]
        pose = poses.mix(poses.mix(G["guard"], G["load"], beat(S, "load", tau)), TIP, beat(S, "rise", tau))
        bb.stand(me, M["at"], facing(S, CFG["tipFaces"], tau), poses.mix(pose, poses.STAND, beat(S, "down", tau)), jump(S, tau))
        return bb.in_hands(me, CFG["holdReachM"])

    def throw(tau, spec):
        T, since = CFG["throw"], tau + spec["passS"]
        pose = poses.mix(G["hold"], G["release"], ease(progress(since, -T["beforeS"], 0.0)))
        bb.stand(passer, PA["at"], _way(PA["at"], M["at"]), poses.mix(pose, poses.STAND, ease(progress(since, *T["restS"]))))
        return bb.in_hands(passer, CFG["holdReachM"])

    plays = {}
    for name, move in (("catch", catch), ("tip", tip)):
        S = CFG[name]
        start, met, let_go = throw(-S["passS"], S), move(0.0), move(S["leaveS"])
        plays[name] = (S, move, Flight(start, met, g, S["passS"]), Flight(let_go, rim, g, S["airS"]))
    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    calls = [(when(timing, k["when"]), k["call"]) for k in CFG["ref_calls"]]
    outside = [(when(timing, k["from"]), when(timing, k["to"])) for k in CFG["outside"]]
    cheer, head = when(timing, CFG["cheerFrom"]), me.head_parts()
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"eyes": me.eyes, "ball": lambda: tuple(ball.location), "rim": lambda: rim, "me": lambda: (*M["at"], 0.0),
                                                       "passer": lambda: (*PA["at"], 0.0), "ref": lambda: (*RE["at"], 0.0), "mate": lambda: (*mates[0].root.location[:2], 0.0)})

    def referee(t):
        start, call = [c for c in calls if t >= c[0]][-1]
        since = t - start
        pose = poses.STAND
        if call == "no":
            sweep = poses.mix(W["open"], W["crossed"], 0.5 - 0.5 * math.cos(2 * math.pi * W["hz"] * since))
            pose = poses.onto(poses.STAND, sweep, ease(since / W["s"]))
        elif call == "good":
            pose = poses.mix(poses.mix(poses.STAND, CFG["good"], ease(since / W["s"])), CFG["goodSwing"], ease((since - 0.6) / 0.25))
        bb.stand(ref, RE["at"], _way(RE["at"], M["at"]), pose)

    def around(t, tau, spec):
        """The other players: the nearest guard goes up with him, team-mates run in when it counts."""
        for i, (fig, at) in enumerate(zip(others, CFG["guards"])):
            target = M["at"] if i == 0 else PA["at"]
            up = beat(spec, "rise", tau) * (1 - beat(spec, "down", tau))
            bb.stand(fig, at["at"], _way(at["at"], target), poses.mix(G["guard"], G["contest"], up), 0.8 * jump(spec, tau) if i == 0 else 0.0)
        joy = ease(progress(t, cheer, cheer + 0.5)) if t < when_twist else 0.0
        for i, (fig, at) in enumerate(zip(mates, CFG["mates"])):
            k = 0.55 * ease(progress(t, cheer, cheer + 1.6)) if joy else 0.0
            here = tuple(lerp(a, b, k) for a, b in zip(at, M["at"]))
            hop = 0.25 * abs(math.sin(5.0 * t + i)) * joy
            bb.stand(fig, here, _way(at, M["at"]), poses.mix(G["lane"], poses.CELEBRATE, joy), hop)
        for fig, at in zip(marks, CFG["marks"]):
            bb.stand(fig, at, _way(at, PA["at"]), G["guard"])

    when_twist = when(timing, ("scene", "twist"))

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        spec, move, came, went = plays[play]
        tau = clock.at(t)
        in_hands, from_passer = move(tau), throw(tau, spec)
        around(t, tau, spec)
        referee(t)
        made = spec["leaveS"] + went.seconds
        if tau < -spec["passS"]:
            ball.location = from_passer
        elif tau < 0:
            ball.location = came.at(tau + spec["passS"])
        elif tau < spec["leaveS"]:
            ball.location = in_hands
        elif tau < made:
            ball.location = went.at(tau - spec["leaveS"])
        else:
            ball.location = bb.through_net(1, tau - made)
        ball.rotation_euler = (CFG["spinRadS"] * tau, 0.0, 0.3 * CFG["spinRadS"] * tau)
        bb.swing(nets[1], tau - made if tau > made else None)
        shown = any(a <= t < b for a, b in outside)
        for part in head:
            part.hide_render = not shown
        cam.update(t)

    people = [me, passer, ref, *others, *mates, *marks]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *cam.targets(), *[(p, ("hide_render",)) for p in head],
                              *[x for p in people for x in p.targets()]], cuts=[*cam.cuts(), *(timing.scene(s)[0] for s in ("why", "again", "twist", "loop"))])
