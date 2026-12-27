"""sport-fake-goalie: a penalty shot at the +Y net, and a defenseman in it instead of a goalkeeper.

The shot is one play on its own clock (seconds; 0 = the shot leaves the stick). A goalkeeper waits for it
in his crease; the defenseman is on the shooter before he can aim, and the puck stops on him."""
import math

from mathutils import Vector

from lib import draw, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import ease, facing_deg, lerp3
from lib.timing import progress
from sports import hockey

GREEN, DARK, SUIT = (0.03, 0.22, 0.15), (0.045, 0.05, 0.06), (0.10, 0.075, 0.05)
CFG = {
    "menM": 1.84, "goalieM": 1.85, "coachM": 1.80, "aheadM": 1.0,
    # places are metres (side, out from the goal line)
    "duel": {"start": (1.2, 26.0), "at": (0.5, 6.5), "to": (-0.60, 0.95), "save": {"_l": (0.30, -0.02, 0.22)}},      # against a goalkeeper: glove side, saved
    "rush": {"start": (0.6, 30.0), "at": (0.15, 11.5)},
    "charge": {"from": (0.0, 0.9), "stop": (0.28, 8.9), "startS": -1.15, "hitS": 0.10, "chestM": 0.95,
               "pose": {**hockey.POSES["glide"], "hip_l": (-72, -12, 0), "hip_r": (-72, 12, 0), "knee_l": (80, 0, 0), "knee_r": (80, 0, 0), "waist": (10, 0, 0), "hips": (8, 0, 0)}},
    "bounce": {"to": (-6.5, 14.5), "seconds": 1.3},
    "swap": {"off": (5.6, 5.4), "on": (-4.8, 6.4), "seconds": 2.2, "waitS": 0.5},
    "coach": {"y": 14.0, "inM": 1.1, "book": (0.23, 0.30, 0.03), "hands": {"_l": (0.10, -0.20, 0.66), "_r": (-0.10, -0.20, 0.66)}, "elbows": {"_l": (0.8, 0.2, -0.8), "_r": (-0.8, 0.2, -0.8)},
              "paper": (0.80, 0.78, 0.70), "body": {**poses.STAND, "waist": (6, 0, 0), "neck": (20, 0, 0), "fingers_l": (40, 20, 0), "fingers_r": (40, 20, 0)}},
    "crease": {"color": (1.0, 0.60, 0.06), "strength": 4.0, "alpha": 0.95, "radiusM": 0.03, "liftM": 0.02},
    "takes": [
        {"when": ("scene", "hook"), "play": "charge"}, {"when": ("scene", "normal"), "play": "duel"}, {"when": ("scene", "setup"), "play": "duel"}, {"when": ("scene", "coach"), "play": "coach"},
        {"when": ("scene", "swap"), "play": "swap"}, {"when": ("scene", "charge"), "play": "charge"}, {"when": ("scene", "rule"), "play": "charge"}, {"when": ("word", "So today", "rule"), "play": "duel"},
        {"when": ("scene", "loop"), "play": "charge"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -1.9}, {"when": ("word", "In 1968", "hook", -0.001), "v": -0.95, "hold": True}, {"when": ("word", "In 1968", "hook"), "v": -0.70, "cut": True},
        {"when": ("word", "missed", "hook"), "v": 0.10}, {"when": ("sceneEnd", "hook"), "v": 0.7},
        {"when": ("scene", "normal"), "v": -1.9, "cut": True}, {"when": ("word", "The goalie", "normal"), "v": -0.55}, {"when": ("sceneEnd", "normal"), "v": 0.6},
        {"when": ("scene", "setup"), "v": -3.2, "cut": True}, {"when": ("sceneEnd", "setup"), "v": -1.7},
        {"when": ("scene", "charge"), "v": -1.9, "cut": True}, {"when": ("word", "charges", "charge"), "v": -1.05}, {"when": ("word", "No time", "charge"), "v": -0.22}, {"when": ("word", "Blocked", "charge"), "v": 0.10},
        {"when": ("sceneEnd", "charge"), "v": 0.9},
        {"when": ("scene", "rule"), "v": 0.1, "cut": True}, {"when": ("word", "So today", "rule", -0.001), "v": 1.0, "hold": True}, {"when": ("word", "So today", "rule"), "v": -2.4, "cut": True}, {"when": ("sceneEnd", "rule"), "v": -0.6},
        {"when": ("scene", "loop"), "v": -2.3, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -1.9},
    ],
    "glowing": (("word", "wait", "rule", -0.2), ("sceneEnd", "rule")),
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "shooter", "eye": (1.1, 3.4, 1.8), "look": (-0.1, -4.0, 0.95), "fov": 44.0},
        {"when": ("word", "In 1968", "hook", -0.001), "on": "shooter", "eye": (0.9, 3.0, 1.7), "look": (-0.1, -4.0, 1.00), "fov": 42.0},
        {"when": ("word", "In 1968", "hook"), "on": "shooter", "eye": (-1.3, 2.5, 1.6), "look": (0.2, -3.0, 0.95), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "shooter", "eye": (-1.6, 1.9, 1.5), "look": (0.2, -2.0, 0.95), "fov": 46.0},
        {"when": ("scene", "normal"), "on": "shooter", "eye": (-1.5, 3.6, 1.8), "look": (0.45, -4.0, 0.90), "fov": 46.0, "cut": True},
        {"when": ("word", "The goalie", "normal", -0.001), "on": "shooter", "eye": (-1.2, 3.0, 1.7), "look": (0.35, -4.0, 0.95), "fov": 46.0},
        {"when": ("word", "The goalie", "normal"), "eye": (2.0, 5.2, 1.3), "look": (0.05, 0.9, 0.95), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "normal"), "eye": (1.6, 4.7, 1.2), "look": (0.05, 0.9, 0.98), "fov": 42.0},
        {"when": ("scene", "setup"), "on": "shooter", "eye": (-3.2, -3.4, 1.3), "look": (0.1, 0.2, 1.05), "fov": 44.0, "cut": True},
        {"when": ("word", "Toronto", "setup", -0.001), "on": "shooter", "eye": (-2.8, -3.6, 1.2), "look": (0.1, 0.0, 1.05), "fov": 44.0},
        {"when": ("word", "Toronto", "setup"), "eye": (0.9, -2.5, 2.1), "look": (0.25, 8.0, 0.85), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "eye": (0.7, -2.3, 2.0), "look": (0.25, 8.0, 0.85), "fov": 38.0},
        {"when": ("scene", "coach"), "on": "coach", "eye": (-2.7, 0.9, 1.6), "look": (0.0, 0.0, 1.30), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "coach"), "on": "coach", "eye": (-1.9, 0.5, 1.6), "look": (0.0, 0.0, 1.35), "fov": 40.0},
        {"when": ("scene", "swap"), "eye": (0.6, 9.6, 1.9), "look": (0.2, 1.4, 0.90), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "swap"), "eye": (0.4, 6.8, 1.6), "look": (0.0, 1.0, 0.98), "fov": 42.0},
        {"when": ("scene", "charge"), "on": "shooter", "eye": (0.9, 3.0, 1.75), "look": (-0.1, -4.0, 1.00), "fov": 44.0, "cut": True},
        {"when": ("word", "No time", "charge", -0.001), "on": "shooter", "eye": (0.8, 2.7, 1.70), "look": (-0.1, -4.0, 1.00), "fov": 44.0},
        {"when": ("word", "No time", "charge"), "eye": (-9.4, 9.6, 1.5), "look": (0.1, 10.2, 0.95), "fov": 46.0, "cut": True},
        {"when": ("word", "Blocked", "charge"), "eye": (-6.6, 9.6, 1.4), "look": (0.1, 10.0, 0.95), "fov": 46.0},
        {"when": ("sceneEnd", "charge"), "eye": (-6.0, 9.8, 1.4), "look": (0.0, 9.9, 0.95), "fov": 46.0},
        {"when": ("scene", "rule"), "eye": (2.2, 13.8, 1.7), "look": (0.1, 9.4, 1.05), "fov": 44.0, "cut": True},
        {"when": ("word", "So today", "rule", -0.001), "eye": (1.8, 13.4, 1.6), "look": (0.1, 9.4, 1.05), "fov": 44.0},
        {"when": ("word", "So today", "rule"), "eye": (-1.8, 5.8, 2.2), "look": (0.0, 0.7, 0.75), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "eye": (-1.2, 5.4, 2.2), "look": (0.0, 0.7, 0.75), "fov": 42.0},
        {"when": ("scene", "loop"), "on": "shooter", "eye": (1.4, 4.0, 1.9), "look": (-0.1, -4.0, 0.95), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "shooter", "eye": (1.1, 3.4, 1.8), "look": (-0.1, -4.0, 0.95), "fov": 44.0},
    ],
    "away": (0.0, 70.0), "hide": (0.0, 0.0, -50.0),
}
OUT = (0.0, -1.0)


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    hockey.rink()
    hockey.lights()
    hockey.goal(1)
    hockey.goal(-1)
    gl, D = hockey.goal_line_y(), hockey.DIMENSIONS
    U, R, C, B, S, K, E = (CFG[k] for k in ("duel", "rush", "charge", "bounce", "swap", "coach", "crease"))
    GLIDE, CARRY, STRIDE = hockey.POSES["glide"], hockey.SHOT["carryDeg"], hockey.RUSH["strideHz"]
    goalie, shooter = hockey.Goalie("goalie", CFG["goalieM"], DARK), hockey.Skater("shooter", CFG["menM"], GREEN)
    defender, coach = hockey.Skater("defender", CFG["menM"] + 0.05, DARK), Figure("coach", CFG["coachM"], SUIT)
    puck, high = hockey.puck(), D["puckM"][1] / 2

    def place(p):
        """A place given as (side, metres out from the goal line)."""
        return (p[0], gl - p[1])

    duel = hockey.Rush(shooter, place(U["start"]), place(U["at"]), (U["to"][0], gl - CFG["aheadM"], U["to"][1]))
    rush = hockey.Rush(shooter, place(R["start"]), place(R["at"]), (*place(C["stop"]), C["chestM"]))
    crease, net = (0.0, gl - CFG["aheadM"]), place(C["from"])
    r, a = D["creaseRadiusM"], math.asin((D["goalWidthM"] / 2 + D["creaseOutsidePostM"]) / D["creaseRadiusM"])
    arc = [(r * math.sin(x), gl - r * math.cos(x), E["liftM"]) for x in (a * (i / 20 - 1) for i in range(41))]
    outline = draw.tube("his crease", [(arc[0][0], gl, E["liftM"]), *arc, (arc[-1][0], gl, E["liftM"])], E["radiusM"], draw.glow("crease glow", E))

    # the coach at the boards, reading the rule book
    coach_at = (hockey.half_width(gl - K["y"]) - K["inM"], gl - K["y"])
    coach.place((*coach_at, 0.0), facing_deg((-1.0, 0.0)))
    coach.pose(K["body"])
    coach.plant()
    coach.hands_to(K["hands"], K["elbows"])
    hands = [Vector(coach.position(f"wrist{s}")) for s in ("_l", "_r")]
    book = mesh.box("rule book", (0, 0, 0), K["book"], hockey.plain("paper", K["paper"], 0.6))
    book.location = (hands[0] + hands[1]) / 2 + Vector((-0.12, 0.0, 0.06))
    book.rotation_euler = (0.0, math.radians(38.0), 0.0)

    def put_away(*men):
        for i, man in enumerate(men):
            at = (CFG["away"][0] + 2 * i, CFG["away"][1])
            man.set(at, OUT) if man is goalie else man.set(at, OUT, GLIDE, CARRY)

    def duel_play(t, tau):
        """The usual penalty shot: he waits in his crease, and gets a glove on it."""
        put_away(defender)
        save = ease(progress(tau, -0.05, duel.seconds))
        goalie.set((0.12 * math.sin(1.6 * tau), crease[1]), OUT, {k: tuple(c * save for c in v) for k, v in U["save"].items()})
        at = duel.play(tau)
        return at if tau < duel.seconds else goalie.fig.position("wrist_l")

    def charge(t, tau):
        """The defenseman leaves the net as the shooter crosses the blue line, and the shot stops on him."""
        put_away(goalie)
        end = place(C["stop"])
        k = progress(tau, C["startS"], C["hitS"])
        here = lerp3((*net, 0), (*end, 0), k ** 1.35)[:2]
        moving = 1.0 - ease(progress(tau, C["hitS"] - 0.2, C["hitS"] + 0.1)) if k > 0 else 0.0
        brace = ease(progress(tau, C["hitS"] - 0.3, C["hitS"]))
        defender.set(here, OUT, poses.mix(hockey.stride(GLIDE, tau, STRIDE * 1.3, moving), C["pose"], brace), CARRY)
        at = rush.play(tau)
        if tau < rush.seconds:
            return at
        s = progress(tau, rush.seconds, rush.seconds + B["seconds"])
        hop = max(0.0, 1.0 - 3.0 * s) ** 2
        return (*lerp3(rush.target, (*place(B["to"]), 0), 1 - (1 - s) ** 1.6)[:2], high + (C["chestM"] - high) * hop)

    def swap(t, tau):
        """The goalkeeper skates off; the defenseman takes his place."""
        put_away(shooter)
        s = t - starts["swap"]
        k, j = ease(progress(s, 0.0, S["seconds"])), ease(progress(s, S["waitS"], S["waitS"] + S["seconds"]))
        off, on = place(S["off"]), place(S["on"])
        goalie.play(lerp3((*crease, 0), (*off, 0), k)[:2], _unit(crease, off), hockey.stride(GLIDE, t, STRIDE, 0.8), CARRY)
        way = Vector(_unit(on, net)).lerp(Vector(OUT), ease(progress(j, 0.75, 1.0))).normalized()
        defender.set(lerp3((*on, 0), (*net, 0), j)[:2], tuple(way), hockey.stride(GLIDE, t, STRIDE, 0.8 * (1 - j)), CARRY)
        return CFG["hide"]

    def reading(t, tau):
        put_away(shooter, defender)
        goalie.set(crease, OUT)
        coach.pose({**K["body"], "head": (3.0 * math.sin(1.4 * t), 0.0, 7.0 * math.sin(0.8 * t))})
        coach.hands_to(K["hands"], K["elbows"])
        return CFG["hide"]

    pictures = {"duel": duel_play, "charge": charge, "swap": swap, "coach": reading}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    starts = {p: s for s, p in reversed(takes)}
    clock = Track(timing, CFG["clock"])
    glow_from, glow_to = (when(timing, m) for m in CFG["glowing"])
    def seen(k):
        """A camera key with its places turned from (side, out) to the rink's axes."""
        base = 0.0 if "on" in k else gl
        return {**k, **{f: (k[f][0], base - k[f][1], k[f][2]) for f in ("eye", "look")}}

    shots = [seen(k) for k in CFG["camera"]]
    cam = Camera(timing, shots, CFG["fStop"], {"shooter": lambda: (*shooter.fig.root.location[:2], 0.0), "coach": lambda: (*coach_at, 0.0)})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        puck.location = pictures[play](t, clock.at(t))
        draw.reveal(outline, 0.0, ease(progress(t, glow_from, glow_from + 0.5)) if t < glow_to else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(puck, ("location",)), *cam.targets(), *draw.reveal_targets(outline), *[x for m in (goalie, shooter, defender, coach) for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), glow_to, *(k["t"] for k in clock.keys if k.get("cut"))])
