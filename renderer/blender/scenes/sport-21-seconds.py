"""sport-21-seconds: the fastest hat trick in NHL history, three rushes at the same net.

The scorer (light kit) attacks the +Y goal. CFG["rushes"] holds each one: the line he skates, the
man he goes around, where he lets go and where the puck goes in, on a clock in seconds from the
shot. Two face-offs at centre ice send him off again."""
import math

from mathutils import Vector

from lib import draw, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import ease, facing_deg, lerp, lerp3
from lib.timing import progress
from sports import hockey

LIGHT, DARK = (0.62, 0.62, 0.60), (0.045, 0.05, 0.06)
CFG = {
    "scorerM": 1.80, "othersM": 1.86, "goalieM": 1.82, "aheadM": 1.2,
    # each rush: from where to where he skates (side, out from the goal line), the swerve on the way
    # (metres to the side), where the puck crosses the line (side, height), his speed, and the man
    # he passes (side, out) with how far that man reaches after him
    "rushes": {
        "one": {"from": (3.4, 19.0), "shoots": (-1.9, 4.4), "swerve": -2.6, "to": (0.62, 0.42), "ms": 7.6, "man": (0.9, 9.6)},
        "two": {"from": (-3.6, 19.5), "shoots": (1.7, 4.6), "swerve": 2.4, "to": (-0.64, 0.34), "ms": 8.2, "man": (-0.8, 10.0)},
        "three": {"from": (2.0, 18.0), "shoots": (0.5, 3.9), "swerve": -1.2, "to": (0.60, 0.98), "ms": 7.8, "man": (-1.9, 8.2)},
    },
    "shot": {"windupS": 0.42, "puckMs": 21.0, "settleS": 0.5, "glideS": 1.1, "followS": 0.6},
    "stride": {"hz": 1.5, "amount": 0.9}, "chase": [(-1.6, 3.4), (1.8, 4.6)], "manLungeM": 1.0,
    "save": {"handM": 0.5, "slideM": -0.26, "beforeS": 0.16, "lateS": 0.12},
    # the face-off: seconds from the drop; the puck goes back to the scorer on his wing
    "faceoff": {"apartM": 1.12, "dropM": 1.0, "dropS": 0.32, "winS": 0.6, "wing": (-3.4, -4.2), "meetsS": 1.35, "leanDeg": 6.0,
                "others": [(-5.2, 1.6, "dark"), (5.4, 1.5, "dark"), (5.2, -1.6, "light"), (0.6, -6.8, "light")]},
    "takes": [
        {"when": ("scene", "hook"), "play": "three"}, {"when": ("word", "you miss", "hook"), "play": "one"},
        {"when": ("word", "NHL", "hook"), "play": "two"}, {"when": ("word", "same", "hook"), "play": "three"},
        {"when": ("scene", "setup"), "play": "faceoff"}, {"when": ("scene", "one"), "play": "one"},
        {"when": ("scene", "two"), "play": "faceoff"}, {"when": ("word", "11", "two"), "play": "two"},
        {"when": ("scene", "three"), "play": "faceoff"}, {"when": ("word", "1 pass", "three"), "play": "three"},
        {"when": ("scene", "since"), "play": "three"}, {"when": ("scene", "loop"), "play": "cheer"},
        {"when": ("word", "So", "loop"), "play": "three"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.95},
        {"when": ("word", "you miss", "hook", -0.001), "v": 0.35, "hold": True},
        {"when": ("word", "you miss", "hook"), "v": -0.25, "cut": True},
        {"when": ("word", "NHL", "hook", -0.001), "v": 0.4, "hold": True},
        {"when": ("word", "NHL", "hook"), "v": -0.25, "cut": True},
        {"when": ("word", "same", "hook", -0.001), "v": 0.5, "hold": True},
        {"when": ("word", "same", "hook"), "v": -0.25, "cut": True},
        {"when": ("sceneEnd", "hook"), "v": 1.1},
        {"when": ("scene", "setup"), "v": -2.2, "cut": True},
        {"when": ("sceneEnd", "setup"), "v": -0.35},
        {"when": ("scene", "one"), "v": -2.1, "cut": True},
        {"when": ("word", "goes", "one"), "v": -1.0},
        {"when": ("word", "scores", "one"), "v": 0.1},
        {"when": ("sceneEnd", "one"), "v": 1.2},
        {"when": ("scene", "two"), "v": -0.5, "cut": True},
        {"when": ("word", "11", "two", -0.001), "v": 1.6, "hold": True},
        {"when": ("word", "11", "two"), "v": -1.5, "cut": True},
        {"when": ("word", "number", "two"), "v": 0.2},
        {"when": ("sceneEnd", "two"), "v": 1.2},
        {"when": ("scene", "three"), "v": -0.4, "cut": True},
        {"when": ("word", "1 pass", "three", -0.001), "v": 1.2, "hold": True},
        {"when": ("word", "1 pass", "three"), "v": -1.2, "cut": True},
        {"when": ("word", "1 shot", "three", 0.2), "v": 0.0},
        {"when": ("word", "glove", "three"), "v": 0.2},
        {"when": ("sceneEnd", "three"), "v": 1.4},
        {"when": ("scene", "since"), "v": -0.55, "cut": True},
        {"when": ("sceneEnd", "since"), "v": 0.5},
        {"when": ("scene", "loop"), "v": 0.0, "cut": True},
        {"when": ("word", "So", "loop", -0.001), "v": 3.0, "hold": True},
        {"when": ("word", "So", "loop"), "v": -1.9, "cut": True},
        {"when": ("sceneEnd", "loop"), "v": -0.95},
    ],
    "cheer": {"at": (0.0, 5.0), "s": 0.5, "stick": (0.35, 0.25, 1.35), "mates": [(-1.7, 5.9, 0.4), (1.7, 5.7, -0.4), (0.9, 3.5, 0.0)]},
    "lampW": 130.0,
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 5.0, "alpha": 0.85, "radiusM": 0.02, "showS": 0.9},
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "scorer", "eye": (2.7, 4.8, 1.2), "look": (0.0, 0.2, 0.95), "fov": 40.0},
        {"when": ("word", "you miss", "hook", -0.001), "on": "scorer", "eye": (2.3, 4.4, 1.1), "look": (0.0, 0.2, 0.95), "fov": 40.0},
        {"when": ("word", "you miss", "hook"), "on": "net", "eye": (3.3, -6.9, 1.5), "look": (-0.35, -1.6, 0.75), "fov": 44.0, "cut": True},
        {"when": ("word", "NHL", "hook"), "on": "net", "eye": (-3.3, -6.9, 1.5), "look": (0.35, -1.6, 0.75), "fov": 44.0, "cut": True},
        {"when": ("word", "same", "hook"), "on": "net", "eye": (-1.5, 2.5, 1.9), "look": (0.2, -3.0, 0.75), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "net", "eye": (-1.2, 2.6, 1.8), "look": (0.2, -2.6, 0.85), "fov": 50.0},
        {"when": ("scene", "setup"), "eye": (4.6, -5.0, 1.9), "look": (0.0, 0.0, 1.05), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "eye": (3.4, -4.2, 1.4), "look": (0.0, 0.0, 0.95), "fov": 42.0},
        {"when": ("scene", "one"), "on": "scorer", "eye": (-3.4, 4.6, 1.5), "look": (0.0, 0.0, 0.95), "fov": 42.0, "cut": True},
        {"when": ("word", "scores", "one", -0.25), "on": "scorer", "eye": (-2.6, 4.0, 1.3), "look": (0.2, 0.4, 0.9), "fov": 44.0},
        {"when": ("word", "scores", "one", -0.249), "on": "net", "eye": (3.4, -7.2, 1.6), "look": (-0.3, -1.6, 0.75), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "one"), "on": "net", "eye": (2.7, -6.2, 1.4), "look": (0.0, -0.9, 0.8), "fov": 42.0},
        {"when": ("scene", "two"), "eye": (3.2, 3.4, 1.0), "look": (-0.6, -0.8, 0.75), "fov": 46.0, "cut": True},
        {"when": ("word", "11", "two", -0.001), "eye": (2.4, 3.8, 1.2), "look": (-1.8, -2.4, 0.8), "fov": 46.0},
        {"when": ("word", "11", "two"), "on": "scorer", "eye": (3.0, 4.6, 1.3), "look": (0.0, 0.0, 0.95), "fov": 42.0, "cut": True},
        {"when": ("word", "goal", "two", -0.05), "on": "scorer", "eye": (2.6, 4.0, 1.2), "look": (-0.2, 0.4, 0.9), "fov": 44.0},
        {"when": ("word", "goal", "two", -0.049), "on": "net", "eye": (-3.4, -7.2, 1.5), "look": (0.3, -1.6, 0.75), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "two"), "on": "net", "eye": (-2.7, -6.2, 1.3), "look": (0.0, -0.9, 0.8), "fov": 42.0},
        {"when": ("scene", "three"), "eye": (-3.3, 2.6, 1.1), "look": (-0.3, -0.8, 0.75), "fov": 46.0, "cut": True},
        {"when": ("word", "1 pass", "three", -0.001), "eye": (-3.0, 3.4, 1.2), "look": (-1.4, -2.2, 0.8), "fov": 46.0},
        {"when": ("word", "1 pass", "three"), "on": "net", "eye": (-3.9, -6.4, 1.7), "look": (0.6, -4.2, 0.85), "fov": 48.0, "cut": True},
        {"when": ("word", "glove", "three", -0.1), "on": "net", "eye": (-3.1, -5.6, 1.3), "look": (0.3, -1.5, 0.85), "fov": 44.0},
        {"when": ("sceneEnd", "three"), "on": "net", "eye": (-2.5, -5.2, 1.2), "look": (0.1, -0.9, 0.85), "fov": 44.0},
        {"when": ("scene", "since"), "on": "net", "eye": (-2.7, -2.5, 0.9), "look": (0.3, -1.0, 0.95), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "since"), "on": "net", "eye": (-2.3, -2.9, 0.8), "look": (0.3, -0.9, 0.95), "fov": 46.0},
        {"when": ("scene", "loop"), "on": "net", "eye": (1.7, -11.2, 1.3), "look": (0.0, -5.0, 1.25), "fov": 42.0, "cut": True},
        {"when": ("word", "So", "loop", -0.001), "on": "net", "eye": (0.2, -10.6, 1.1), "look": (0.0, -5.0, 1.35), "fov": 42.0},
        {"when": ("word", "So", "loop"), "on": "scorer", "eye": (3.0, 5.2, 1.3), "look": (0.0, 0.2, 0.95), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "scorer", "eye": (2.7, 4.8, 1.2), "look": (0.0, 0.2, 0.95), "fov": 40.0},
    ],
    "away": (0.0, 70.0),
}
IN, OUT = (0.0, 1.0), (0.0, -1.0)


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


class Rush:
    """One attack: where the scorer is at tau (0 = he lets go), and where the puck goes."""

    def __init__(self, spec, goal_y):
        self.spec, self.goal = spec, goal_y
        self.start, self.end = ((x, goal_y - out) for x, out in (spec["from"], spec["shoots"]))
        self.seconds = math.dist(self.start, self.end) / spec["ms"]
        self.target = (spec["to"][0], goal_y, spec["to"][1])
        self.man = (spec["man"][0], goal_y - spec["man"][1])
        self.side = "_l" if spec["to"][0] > 0 else "_r"             # the goalkeeper's hand on that side (he faces out)

    def place(self, tau):
        k = 1 + tau / self.seconds
        if k <= 1.0:
            k = max(-0.3, k)
            bend = self.spec["swerve"] * math.sin(math.pi * min(1.0, max(0.0, k))) ** 2
            return (lerp(self.start[0], self.end[0], k) + bend, lerp(self.start[1], self.end[1], k))
        glide = CFG["shot"]["glideS"]
        far = self.spec["ms"] * glide * (1 - math.exp(-tau / glide)) * 0.42
        away = math.copysign(1.0, self.end[0])                      # past the net on his own side
        return (self.end[0] + away * far * 0.62, self.end[1] + far * 0.72)

    def heading(self, tau):
        return _unit(self.place(tau - 0.05), self.place(tau + 0.05))


def build(timing):
    hockey.rink()
    hockey.lights()
    net_back = hockey.goal(1)
    hockey.goal(-1)
    lit, unlit, lamp = hockey.goal_lamp(1)
    gl, puck_z = hockey.goal_line_y(), hockey.DIMENSIONS["puckM"][1] / 2
    puck = hockey.puck()
    goalie = hockey.Goalie("goalie", CFG["goalieM"], DARK)
    scorer = hockey.Skater("scorer", CFG["scorerM"], LIGHT)
    lights = [hockey.Skater(f"mate {i}", CFG["othersM"] + 0.02 * i, LIGHT) for i in range(3)]
    darks = [hockey.Skater(f"man {i}", CFG["othersM"] + 0.02 * i, DARK) for i in range(3)]
    rushes = {name: Rush(spec, gl) for name, spec in CFG["rushes"].items()}
    SH, F, C, T, SV = (CFG[k] for k in ("shot", "faceoff", "cheer", "trail", "save"))
    GLIDE, CARRY = hockey.POSES["glide"], hockey.SHOT["carryDeg"]
    crease = (0.0, gl - CFG["aheadM"])

    def skate(man, xy, heading, tau, base=GLIDE, amount=None):
        return man.set(xy, heading, hockey.stride(base, tau, CFG["stride"]["hz"], CFG["stride"]["amount"] if amount is None else amount), CARRY)

    def carry(rush, tau):
        """The scorer on his rush; returns where the puck lies on his blade."""
        xy, way = rush.place(tau), rush.heading(tau)
        k = progress(tau, -SH["windupS"], 0.0)
        if k <= 0:
            heel, lean = skate(scorer, xy, way, tau, hockey.POSES["carry"])
        else:
            toward = _unit(xy, rush.target)
            turn = ease(k) * (1 - ease(progress(tau, SH["followS"], 2 * SH["followS"])))
            way = [lerp(a, b, turn) for a, b in zip(way, toward)]
            n = math.hypot(*way)
            pose, deg = hockey.wrist_shot(k)
            if tau > 0:
                back = ease(progress(tau, SH["followS"], 2 * SH["followS"]))
                pose, deg = poses.mix(pose, GLIDE, back), lerp(deg, CARRY, back)
            heel, lean = scorer.set(xy, (way[0] / n, way[1] / n), pose, deg)
        return scorer.puck_spot(heel, lean)

    trail_mat, trails, flights = draw.glow("trail", T), {}, {}
    for name, rush in rushes.items():
        origin = carry(rush, 0.0)
        flights[name] = (origin, math.dist(origin, rush.target) / SH["puckMs"])
        trails[name] = draw.tube(f"shot {name}", [origin, rush.target], T["radiusM"], trail_mat)

    def rush_puck(name, tau):
        rush, (origin, seconds) = rushes[name], flights[name]
        if tau < 0:
            return carry(rush, tau), False
        carry(rush, tau)
        k = tau / seconds
        if k <= 1:
            return lerp3(origin, rush.target, k), False
        rest = (rush.target[0] * 0.8, net_back[1], puck_z)
        return lerp3(rush.target, rest, ease(progress(tau, seconds, seconds + SH["settleS"]))), True

    def defend(rush, name, tau):
        """The goalkeeper going the wrong way with a hand after the puck, the man he went around, and two more behind him."""
        seconds = flights[name][1]
        late = ease(progress(tau, seconds - SV["beforeS"], seconds + SV["lateS"]))
        side = math.copysign(1.0, rush.target[0])
        track = lerp(0.35 * rush.place(min(tau, 0.0))[0] * 0.5, side * SV["slideM"], late)
        out = 1.0 if rush.side == "_l" else -1.0
        goalie.set((track, crease[1]), OUT, {rush.side: (out * SV["handM"] * late, 0.0, (rush.target[2] - hockey.GUARD[rush.side][2]) * 0.6 * late)})
        here = rush.place(tau)
        passed = ease(progress(here[1], rush.man[1] - 2.5, rush.man[1] + 1.5))
        reach = math.copysign(CFG["manLungeM"], rush.spec["swerve"]) * passed
        at = (rush.man[0] + reach, rush.man[1] + 0.6 * passed)
        look = _unit(at, here)
        darks[0].set(at, look, GLIDE, CARRY)
        for man, (dx, dy) in zip(darks[1:], CFG["chase"]):
            behind = rush.place(min(tau, 0.3) - 0.1)
            skate(man, (behind[0] + dx, behind[1] - dy), _unit((behind[0] + dx, behind[1] - dy), here), tau + dx)
        for i, man in enumerate(lights):
            skate(man, (CFG["away"][0] + 2 * i, CFG["away"][1]), OUT, 0.0, amount=0.0)

    def faceoff(tau):
        """The drop at centre ice, won back to the scorer on his wing; returns the puck's place."""
        half = F["apartM"] / 2
        win = ease(progress(tau, 0.0, F["winS"]))
        bow = {**hockey.POSES["carry"], "waist": (38, 0, 8)}
        lights[0].set((0.0, -half - 0.35), IN, bow, lerp(CARRY - F["leanDeg"], 60.0, win))
        darks[0].set((0.0, half + 0.35), OUT, bow, CARRY + 10.0 * win)
        rest = {"dark": iter(darks[1:]), "light": iter(lights[1:])}
        for x, y, kit in F["others"]:
            next(rest[kit]).set((x, y), _unit((x, y), (0.0, 0.0)), GLIDE, CARRY)
        goalie.set(crease, OUT)
        off = max(0.0, tau - 0.2)
        at = (F["wing"][0], F["wing"][1] + 2.6 * off ** 2)
        go = ease(progress(tau, 0.3, 1.0))
        way = Vector(_unit(at, (0.0, 0.0))).lerp(Vector((0.1, 1.0)), go).normalized()
        heel, lean = skate(scorer, at, tuple(way), tau, hockey.POSES["carry"], CFG["stride"]["amount"] * go)
        blade = scorer.puck_spot(heel, lean)
        if tau < -F["dropS"]:
            return (0.0, 0.0, F["dropM"])
        if tau < 0:
            return (0.0, 0.0, lerp(F["dropM"], puck_z, progress(tau, -F["dropS"], 0.0) ** 2))
        return lerp3((0.0, 0.0, puck_z), blade, progress(tau, 0.1, F["meetsS"]))

    def cheer(tau):
        k = ease(progress(tau, 0.0, C["s"]))
        at = (C["at"][0], gl - C["at"][1])
        f = scorer.fig
        f.place((*at, 0.0), facing_deg(OUT))
        f.pose(poses.mix(GLIDE, {**poses.CELEBRATE, "fingers_r": (70, 40, 0)}, k))
        f.plant(hockey.skate_height())
        top = Vector(f.position("wrist_r"))
        scorer.stick.hold(top, top + Vector(C["stick"]), (1.0, 0.0))
        for man, (x, out, phase) in zip(lights, C["mates"]):
            spot = (x, gl - out)
            near = lerp3((*spot, 0), (*at, 0), 0.25 * k)[:2]
            skate(man, near, _unit(spot, at), tau + phase, amount=0.4)
        for i, man in enumerate(darks):
            skate(man, (CFG["away"][0] - 2 * i - 2, CFG["away"][1]), OUT, 0.0, amount=0.0)
        goalie.set(crease, OUT)

    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, t["when"]), t["play"]) for t in CFG["takes"]]
    here = {"scorer": (0.0, 0.0, 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"net": lambda: (0.0, gl, 0.0), "scorer": lambda: here["scorer"]})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau, scored = clock.at(t), False
        if play == "faceoff":
            puck.location = faceoff(tau)
        elif play == "cheer":
            cheer(tau)
            puck.location, scored = (rushes["three"].target[0] * 0.8, net_back[1], puck_z), True
        else:
            puck.location, scored = rush_puck(play, tau)
            defend(rushes[play], play, tau)
        here["scorer"] = (*rushes[play].place(tau), 0.0) if play in rushes else (0.0, 0.0, 0.0)
        for name, tube in trails.items():
            on = name == play and 0 < tau < flights[name][1] + T["showS"]
            draw.reveal(tube, 0.0, min(1.0, tau / flights[name][1]) if on else 0.0)
        lit.hide_render, unlit.hide_render = not scored, scored
        lamp.energy = CFG["lampW"] if scored else 0.0
        cam.update(t)

    rig.bake(timing, update, [(puck, ("location",)), (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)),
                              *cam.targets(), *goalie.targets(), *[x for man in (scorer, *lights, *darks) for x in man.targets()],
                              *[x for c in trails.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
