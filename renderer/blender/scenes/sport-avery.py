"""sport-avery: the man who turned his back on the puck and waved in the goalie's face.

Everything happens at the +Y net, 5 attackers (light) against 3. The scenes are pictures (CFG["takes"]):
the usual screen, his arrival, the waving itself, his goal, and the penalty box that waits for the
next man who tries it. The goalkeeper leans from side to side and he copies him, a moment late."""
import math

from mathutils import Vector

from lib import draw, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import ease, facing_deg, lerp, lerp3
from lib.timing import progress
from sports import hockey

LIGHT, DARK = (0.62, 0.62, 0.60), (0.045, 0.05, 0.06)
CFG = {
    "menM": 1.84, "goalieM": 1.85, "aheadM": 1.15, "gapM": 1.30, "boxY": 6.0,
    # the goalkeeper's lean from side to side, and how late the man in front copies it
    "sway": {"sideM": 0.26, "hz": 0.42, "lateS": 0.16},
    # waving: his arms up, his stick drawn across the goalkeeper's eyes (its reach to the side, up and forward, as shares of its length)
    "wave": {"pose": {**hockey.POSES["glide"], "waist": (4, 0, 0), "hips": (6, 0, 0), "neck": (-8, 0, 0), "hip_l": (-34, -8, 0), "hip_r": (-34, 8, 0),
                      "knee_l": (42, 0, 0), "knee_r": (42, 0, 0), "shoulder_l": (-148, -26, 0), "elbow_l": (-28, 0, 0), "shoulder_r": (-104, 16, 0), "elbow_r": (-48, 0, 0)},
             "hz": 1.15, "armDeg": 20.0, "side": 0.62, "up": 0.60, "ahead": 0.34},
    "arrive": {"from": (-3.4, 7.6), "beforeS": 0.4},
    "goal": {"start": (-4.2, 7.0), "at": (-1.75, 2.5), "to": (0.62, 0.40)},
    "screen": {"shooter": (-1.2, 10.5)},
    # everyone else, metres (side, out from the goal line): the attackers round the edge, the three defenders in a triangle
    "others": {"light": [(-7.4, 12.0), (4.9, 10.6), (5.4, 4.2)], "dark": [(-3.9, 3.0), (2.7, 4.4), (0.2, 7.6)], "driftM": 0.35, "driftHz": 0.16},
    "takes": [
        {"when": ("scene", "hook"), "play": "wave"}, {"when": ("scene", "normal"), "play": "screen"}, {"when": ("scene", "avery"), "play": "arrive"},
        {"when": ("scene", "wave"), "play": "wave"}, {"when": ("scene", "goal"), "play": "wave"}, {"when": ("word", "And", "goal"), "play": "goal"},
        {"when": ("scene", "rule"), "play": "wave"}, {"when": ("word", "and you sit", "rule"), "play": "box"}, {"when": ("scene", "close"), "play": "wave"},
    ],
    "clock": [                                               # seconds from when the puck leaves the stick
        {"when": ("scene", "normal"), "v": -1.2}, {"when": ("sceneEnd", "normal"), "v": -0.06, "hold": True},
        {"when": ("word", "And", "goal"), "v": -1.25, "cut": True}, {"when": ("word", "scores", "goal"), "v": 0.0}, {"when": ("sceneEnd", "goal"), "v": 1.1},
    ],
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 5.0, "alpha": 0.85, "radiusM": 0.02},
    "lampW": 130.0, "fStop": 5.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "crease", "eye": (3.5, -1.9, 1.55), "look": (0.0, -0.66, 1.32), "fov": 46.0},
        {"when": ("sceneEnd", "hook"), "on": "crease", "eye": (3.4, -1.0, 1.50), "look": (0.0, -0.66, 1.34), "fov": 44.0},
        {"when": ("scene", "normal"), "on": "crease", "eye": (0.95, 1.65, 2.05), "look": (-0.35, -3.6, 0.95), "fov": 50.0, "cut": True},
        {"when": ("word", "But", "normal", -0.001), "on": "crease", "eye": (0.75, 1.45, 1.95), "look": (-0.35, -3.6, 1.0), "fov": 50.0},
        {"when": ("word", "But", "normal"), "on": "crease", "eye": (-1.9, -4.6, 1.35), "look": (0.0, -0.9, 1.10), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "normal"), "on": "crease", "eye": (-1.5, -4.2, 1.35), "look": (0.0, -0.9, 1.15), "fov": 42.0},
        {"when": ("scene", "avery"), "on": "crease", "eye": (1.5, -13.5, 6.2), "look": (0.0, -3.2, 0.4), "fov": 50.0, "cut": True},
        {"when": ("word", "and Sean", "avery", -0.001), "on": "crease", "eye": (1.0, -12.0, 5.0), "look": (0.0, -3.0, 0.5), "fov": 50.0},
        {"when": ("word", "and Sean", "avery"), "on": "crease", "eye": (-3.3, -4.3, 1.5), "look": (-0.2, -1.5, 1.10), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "avery"), "on": "crease", "eye": (-2.9, -3.3, 1.5), "look": (0.0, -1.0, 1.20), "fov": 46.0},
        {"when": ("scene", "wave"), "on": "crease", "eye": (0.30, 0.95, 1.72), "look": (0.0, -1.3, 1.48), "fov": 50.0, "cut": True},
        {"when": ("word", "Arms up", "wave", -0.001), "on": "crease", "eye": (0.10, 0.75, 1.72), "look": (0.0, -1.3, 1.52), "fov": 50.0},
        {"when": ("word", "Arms up", "wave"), "on": "crease", "eye": (-3.5, -1.5, 1.25), "look": (0.0, -0.68, 1.38), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "wave"), "on": "crease", "eye": (-3.3, -0.9, 1.25), "look": (0.0, -0.68, 1.38), "fov": 46.0},
        {"when": ("scene", "goal"), "on": "crease", "eye": (2.3, -3.6, 1.7), "look": (0.0, -0.8, 1.25), "fov": 42.0, "cut": True},
        {"when": ("word", "And", "goal", -0.001), "on": "crease", "eye": (2.0, -3.2, 1.6), "look": (0.0, -0.8, 1.28), "fov": 42.0},
        {"when": ("word", "And", "goal"), "on": "avery", "eye": (-1.6, -3.3, 1.55), "look": (0.75, 1.6, 0.95), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "goal"), "on": "avery", "eye": (-1.7, -2.6, 1.40), "look": (0.95, 1.6, 0.90), "fov": 50.0},
        {"when": ("scene", "rule"), "on": "crease", "eye": (-1.15, 0.95, 1.80), "look": (0.05, -1.2, 1.45), "fov": 48.0, "cut": True},
        {"when": ("word", "and you sit", "rule", -0.001), "on": "crease", "eye": (-0.85, 0.75, 1.75), "look": (0.05, -1.2, 1.48), "fov": 48.0},
        {"when": ("word", "and you sit", "rule"), "on": "box", "eye": (-3.4, -1.3, 1.45), "look": (0.0, 0.0, 1.02), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "box", "eye": (-2.8, -0.9, 1.35), "look": (0.0, 0.0, 1.05), "fov": 38.0},
        {"when": ("scene", "close"), "on": "crease", "eye": (3.6, -0.6, 1.4), "look": (0.0, -0.66, 1.34), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "crease", "eye": (4.3, -1.0, 1.5), "look": (0.0, -0.66, 1.30), "fov": 42.0},
    ],
    "away": (0.0, 70.0), "hide": (0.0, 0.0, -50.0),
}
IN, OUT = (0.0, 1.0), (0.0, -1.0)


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    hockey.rink()
    hockey.lights()
    hockey.goal(1)
    hockey.goal(-1)
    lit, unlit, lamp = hockey.goal_lamp(1)
    gl = hockey.goal_line_y()
    crease, front = (0.0, gl - CFG["aheadM"]), gl - CFG["aheadM"] - CFG["gapM"]
    S, W, A, G, O, T = (CFG[k] for k in ("sway", "wave", "arrive", "goal", "others", "trail"))
    GLIDE, CARRY = hockey.POSES["glide"], hockey.SHOT["carryDeg"]
    goalie = hockey.Goalie("goalie", CFG["goalieM"], DARK)
    avery, shooter = hockey.Skater("avery", CFG["menM"], LIGHT), hockey.Skater("shooter", CFG["menM"] + 0.02, LIGHT)
    men = {side: [hockey.Skater(f"{side} {i}", CFG["menM"] + 0.02 * i, kit) for i in range(3)] for side, kit in (("light", LIGHT), ("dark", DARK))}
    box, puck = hockey.PenaltyBox(CFG["boxY"]), hockey.puck()

    def out(place):
        """A place given as (side, metres out from the goal line)."""
        return (place[0], gl - place[1])

    rush = hockey.Rush(avery, out(G["start"]), out(G["at"]), (G["to"][0], gl, G["to"][1]))
    shot = hockey.Rush(shooter, out((CFG["screen"]["shooter"][0] - 1.5, CFG["screen"]["shooter"][1] + 3)), out(CFG["screen"]["shooter"]), (0.4, gl, 0.6))
    trail = draw.tube("goal", [rush.origin, rush.target], T["radiusM"], draw.glow("trail", T))

    def lean(t):
        return S["sideM"] * math.sin(2 * math.pi * S["hz"] * t)

    def rest_of_them(t, watch):
        for side, team in men.items():
            for i, (man, place) in enumerate(zip(team, O[side])):
                x, y = out(place)
                here = (x + O["driftM"] * math.sin(2 * math.pi * O["driftHz"] * t + 2 * i), y + O["driftM"] * math.cos(2 * math.pi * O["driftHz"] * t + i))
                man.set(here, _unit(here, watch), GLIDE, CARRY)

    def put_away(*gone):
        for i, man in enumerate(gone):
            man.set((CFG["away"][0] + 2 * i, CFG["away"][1]), OUT, GLIDE, CARRY)

    def at_the_point(t):
        """The puck with the man out by the blue line while everybody watches the net."""
        held = shot.play(-0.6)
        rest_of_them(t, shooter.fig.root.location)
        return held

    def waving(t, share=1.0):
        """Face to face with the goalkeeper, copying him, arms and stick in front of his eyes."""
        f, beat = avery.fig, math.sin(2 * math.pi * W["hz"] * t)
        f.place((lean(t - S["lateS"]), front, 0.0), facing_deg(IN))
        pose = dict(W["pose"])
        pose["shoulder_l"] = (W["pose"]["shoulder_l"][0], W["pose"]["shoulder_l"][1] - W["armDeg"] * beat, 0)
        f.pose(pose)
        f.plant(hockey.skate_height())
        top = Vector(f.position("wrist_r"))
        way = Vector((-W["side"] * beat, W["ahead"], W["up"])).normalized() * avery.stick.length
        avery.stick.hold(top, top + way * share, (1.0, 0.0))

    def wave(t, tau):
        goalie.set((lean(t), crease[1]), OUT)
        waving(t)
        return at_the_point(t)

    def screen(t, tau):
        """What everybody does: stand in the way with your back to the goalkeeper."""
        goalie.set((lean(t), crease[1]), OUT)
        held = shot.play(tau)
        rest_of_them(t, held)
        avery.set((0.12, front + 0.15), OUT, GLIDE, CARRY)
        return held

    def arrive(t, tau):
        """He skates in like everyone else, then turns round."""
        goalie.set((lean(t), crease[1]), OUT)
        a, b, k = out(A["from"]), (0.0, front), progress(t, starts["arrive"], arrives)
        turn = ease(progress(k, 0.62, 1.0))
        way = Vector(_unit(a, b)).lerp(Vector(IN), turn).normalized()
        avery.set(lerp3((*a, 0), (*b, 0), ease(k))[:2], tuple(way), hockey.stride(GLIDE, t, hockey.RUSH["strideHz"], 0.8 * (1 - k)), CARRY)
        return at_the_point(t)

    def goal(t, tau):
        side = 0.45 * ease(progress(tau, -0.2, 0.25))
        goalie.set((-side, crease[1]), OUT, {"_l": (0.35 * side, 0.0, 0.1 * side)})
        at = rush.play(tau)
        rest_of_them(t, crease)
        put_away(shooter)
        return at

    def boxed(t, tau):
        goalie.set(crease, OUT)
        rest_of_them(t, crease)
        put_away(shooter)
        box.seat(avery, turn_deg=14.0 * math.sin(1.3 * t))
        return CFG["hide"]

    pictures = {"wave": wave, "screen": screen, "arrive": arrive, "goal": goal, "box": boxed}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    starts = {p: s for s, p in reversed(takes)}
    arrives = timing.scene("avery")[1] - A["beforeS"]
    clock = Track(timing, CFG["clock"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"crease": lambda: (*crease, 0.0), "box": lambda: (*box.at, 0.0), "avery": lambda: (*avery.fig.root.location[:2], 0.0)})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau = clock.at(t)
        puck.location = pictures[play](t, tau)
        scored = play == "goal" and tau >= rush.seconds
        draw.reveal(trail, 0.0, progress(tau, 0.0, rush.seconds) if play == "goal" else 0.0)
        lit.hide_render, unlit.hide_render, lamp.energy = not scored, scored, CFG["lampW"] if scored else 0.0
        cam.update(t)

    everyone = [goalie, avery, shooter, *men["light"], *men["dark"]]
    rig.bake(timing, update, [(puck, ("location",)), (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)), *draw.reveal_targets(trail),
                              *cam.targets(), *[x for m in everyone for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
