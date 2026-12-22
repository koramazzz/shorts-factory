"""sport-goalie-goal: a goalkeeper shoots the length of the ice into an empty net.

The goalkeeper (light kit) leaves the -Y net for a puck sent in deep and shoots it at the +Y net:
through the air to the far blue line, then along the ice. The clock ("shot", "miss") counts seconds
from the moment the puck leaves his blade. The other pictures: the dark goalkeeper leaving his net
for an extra attacker, the face-off after an icing, and the light team round its goalkeeper."""
import math

from mathutils import Vector

from lib import draw, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp, lerp3
from lib.timing import progress
from sports import hockey

LIGHT, DARK = (0.62, 0.62, 0.60), (0.045, 0.05, 0.06)
CFG = {
    "gravityMs2": 9.81, "goalieM": 1.90, "skatersM": 1.85, "aheadM": 1.35,
    # his way to the puck and the shot (side, out from his goal line), where the puck comes from, when it reaches him
    "play": {"from": (0.0, 1.3), "at": (2.3, 3.0), "leavesS": -3.0, "puckFrom": (9.5, 24.0), "getsS": -1.3, "windupS": 0.55, "followS": 0.7},
    # the puck: in the air as far as the far blue line, then sliding into the net (or past it)
    "puck": {"airS": 1.8, "landX": 0.35, "slideS": 2.1, "slows": 0.55, "in": (0.25, 0.75), "miss": (1.75, 3.1)},
    "skaters": {
        # where each is as he shoots (side, out from his goal line) and how he goes on (m/s)
        "light": [(-4.6, 12.0, 1.4), (5.2, 17.0, 2.2), (-2.4, 27.0, 3.0)],
        "dark": [(3.6, 8.6, -0.6), (-3.0, 9.4, -0.4), (0.4, 14.5, 0.6), (6.0, 24.0, 5.2)],
    },
    # the dark goalkeeper going to the bench as another attacker comes on (x, y): from, to, m/s
    "change": {"goalie": ((0.0, 1.35), (-11.8, 21.0), 5.4), "extra": ((-6.5, 7.0), (3.0, 13.0), 5.2), "waitS": 1.0},
    "faceoff": {"apartM": 1.12, "others": {"light": [(3.2, 9.6), (10.2, 6.2)], "dark": [(4.4, 11.0), (9.9, 7.5), (2.0, 13.5)]}, "leanDeg": 6.0},
    "cheer": {"s": 0.5, "stick": (0.35, 0.25, 1.35), "mates": [(-1.8, 2.2, 0.4), (1.85, 2.1, -0.4), (2.7, 3.3, 0.0)]},
    "lampW": 130.0, "strideHz": 1.4,
    "takes": [
        {"when": ("scene", "hook"), "play": "shot"}, {"when": ("scene", "empty"), "play": "change"}, {"when": ("scene", "chance"), "play": "shot"},
        {"when": ("scene", "first"), "play": "cheer"}, {"when": ("scene", "risk"), "play": "miss"},
        {"when": ("word", "the next", "risk"), "play": "faceoff"}, {"when": ("scene", "close"), "play": "shot"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -1.2},
        {"when": ("word", "But", "hook"), "v": -0.25},
        {"when": ("word", "score", "hook"), "v": 0.25},
        {"when": ("sceneEnd", "hook"), "v": 1.7},
        {"when": ("scene", "empty"), "v": -0.6, "cut": True},
        {"when": ("word", "leaves", "empty"), "v": 0.4},
        {"when": ("sceneEnd", "empty"), "v": 4.6},
        {"when": ("scene", "chance"), "v": -3.4, "cut": True},
        {"when": ("sceneEnd", "chance"), "v": -0.75},
        {"when": ("scene", "shot"), "v": -0.55},
        {"when": ("word", "lifts", "shot", 0.15), "v": 0.0},
        {"when": ("word", "120", "shot"), "v": 0.55},
        {"when": ("word", "then", "shot"), "v": 1.8},
        {"when": ("word", "Goal", "shot"), "v": 3.9},
        {"when": ("sceneEnd", "shot"), "v": 4.7},
        {"when": ("scene", "first"), "v": 0.0, "cut": True},
        {"when": ("sceneEnd", "first"), "v": 3.0},
        {"when": ("scene", "risk"), "v": 2.3, "cut": True},
        {"when": ("word", "the net", "risk"), "v": 3.75},
        {"when": ("word", "the next", "risk", -0.001), "v": 4.9, "hold": True},
        {"when": ("word", "the next", "risk"), "v": 0.0, "cut": True},
        {"when": ("sceneEnd", "risk"), "v": 2.5},
        {"when": ("scene", "close"), "v": 2.6, "cut": True},
        {"when": ("word", "12", "close"), "v": 3.9},
        {"when": ("sceneEnd", "close"), "v": 6.0},
    ],
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 5.0, "alpha": 0.85, "radiusM": 0.035, "samples": 90},
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "goalie", "eye": (-1.6, 4.3, 1.1), "look": (0.0, 0.0, 1.15), "fov": 42.0},
        {"when": ("word", "But", "hook", -0.001), "on": "goalie", "eye": (-1.3, 3.9, 1.0), "look": (0.0, 0.0, 1.10), "fov": 42.0},
        {"when": ("word", "But", "hook"), "on": "goalie", "eye": (0.9, -4.6, 2.1), "look": (-0.6, 6.0, 1.6), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "goalie", "eye": (0.6, -4.0, 2.4), "look": (-0.7, 8.0, 2.0), "fov": 44.0},
        {"when": ("scene", "empty"), "on": "net", "eye": (3.6, -7.0, 1.7), "look": (-0.2, -0.8, 0.95), "fov": 42.0, "cut": True},
        {"when": ("word", "leaves", "empty", 0.25), "on": "net", "eye": (3.2, -8.0, 1.8), "look": (-1.2, -1.4, 0.95), "fov": 46.0},
        {"when": ("word", "extra", "empty", -0.2), "on": "net", "eye": (1.4, -16.0, 1.5), "look": (-3.0, -8.6, 1.0), "fov": 48.0, "cut": True},
        {"when": ("word", "Now", "empty", -0.05), "on": "net", "eye": (1.6, -16.0, 1.4), "look": (-0.6, -9.6, 1.0), "fov": 48.0},
        {"when": ("word", "Now", "empty"), "on": "net", "eye": (1.6, -7.4, 1.4), "look": (0.0, 0.0, 0.75), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "empty"), "on": "net", "eye": (0.8, -5.2, 1.2), "look": (0.0, 0.0, 0.75), "fov": 42.0},
        {"when": ("scene", "chance"), "on": "own", "eye": (-3.4, 2.6, 2.0), "look": (2.6, 4.4, 0.8), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "chance"), "on": "goalie", "eye": (-3.0, 3.4, 1.4), "look": (0.0, 0.2, 0.95), "fov": 46.0},
        {"when": ("scene", "shot"), "on": "goalie", "eye": (-2.4, 3.6, 1.1), "look": (0.0, 0.2, 1.00), "fov": 44.0},
        {"when": ("word", "it over", "shot"), "on": "puck", "eye": (1.6, -7.0, 0.8), "look": (-0.2, 2.0, -0.2), "fov": 46.0, "cut": True},
        {"when": ("word", "then", "shot"), "on": "puck", "eye": (1.2, -5.6, 1.8), "look": (-0.1, 4.0, 0.2), "fov": 44.0},
        {"when": ("word", "ice", "shot"), "on": "puck", "eye": (0.6, -4.6, 1.5), "look": (0.0, 3.0, 0.2), "fov": 44.0},
        {"when": ("word", "Goal", "shot", -0.35), "on": "net", "eye": (-1.5, 2.4, 1.9), "look": (0.1, -2.6, 0.55), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "shot"), "on": "net", "eye": (-1.3, 2.5, 1.7), "look": (0.1, -1.6, 0.55), "fov": 50.0},
        {"when": ("scene", "first"), "on": "own", "eye": (1.6, 7.6, 1.2), "look": (0.0, 1.8, 1.40), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "first"), "on": "own", "eye": (-1.0, 6.9, 1.0), "look": (0.0, 1.8, 1.50), "fov": 44.0},
        {"when": ("scene", "risk"), "on": "net", "eye": (0.4, -9.6, 1.5), "look": (0.5, 0.0, 0.70), "fov": 40.0, "cut": True},
        {"when": ("word", "the next", "risk", -0.001), "on": "net", "eye": (0.6, -8.0, 1.4), "look": (0.7, 0.0, 0.70), "fov": 40.0},
        {"when": ("word", "the next", "risk"), "on": "own", "eye": (-2.0, -1.6, 2.3), "look": (3.4, 4.2, 0.8), "fov": 54.0, "cut": True},
        {"when": ("sceneEnd", "risk"), "on": "own", "eye": (-1.6, -1.7, 2.1), "look": (3.8, 4.2, 0.8), "fov": 52.0},
        {"when": ("scene", "close"), "on": "net", "eye": (3.0, -6.4, 1.3), "look": (0.0, -0.9, 0.80), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "net", "eye": (1.4, -4.8, 1.0), "look": (0.0, 0.0, 0.85), "fov": 44.0},
    ],
    "away": (0.0, 70.0),
}
UP, DOWN = (0.0, 1.0), (0.0, -1.0)                       # the way he shoots, and back


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    hockey.rink()
    hockey.lights()
    net_back = hockey.goal(1)
    hockey.goal(-1)
    lit, unlit, lamp = hockey.goal_lamp(1)
    gl, puck_z, D = hockey.goal_line_y(), hockey.DIMENSIONS["puckM"][1] / 2, hockey.DIMENSIONS
    puck = hockey.puck()
    goalie, rival = hockey.Goalie("goalie", CFG["goalieM"], LIGHT), hockey.Goalie("rival", CFG["goalieM"], DARK)
    men = {side: [hockey.Skater(f"{side} {i}", CFG["skatersM"] + 0.02 * i, kit) for i in range(len(CFG["skaters"][side]))]
           for side, kit in (("light", LIGHT), ("dark", DARK))}
    A, K, X, F, C, T = (CFG[k] for k in ("play", "puck", "change", "faceoff", "cheer", "trail"))
    GLIDE, CARRY, SHOOT = hockey.POSES["glide"], hockey.SHOT["carryDeg"], hockey.POSES["carry"]

    def out(place, end=-1):
        """A place given as (side, metres out from a goal line)."""
        return (place[0], end * (gl - place[1]))

    crease, spot, goal = out((0.0, CFG["aheadM"])), out(A["at"]), (0.0, gl)

    def skate(man, xy, way, tau, amount=0.8, base=GLIDE):
        man.set(xy, way, hockey.stride(base, tau, CFG["strideHz"], amount), CARRY)

    def shooter(tau):
        """The goalkeeper out to the puck and through his shot; returns where the puck is on his blade."""
        k = ease(progress(tau, A["leavesS"], A["getsS"]))
        at = lerp3((*out(A["from"]), 0), (*spot, 0), k)[:2]
        if tau < A["getsS"]:
            way = Vector(UP).lerp(Vector(_unit(out(A["from"]), spot)), math.sin(math.pi * k)).normalized()
            return goalie.play(at, tuple(way), hockey.stride(SHOOT, tau, CFG["strideHz"], 0.8 * math.sin(math.pi * k)), CARRY)
        pose, deg = hockey.wrist_shot(progress(tau, -A["windupS"], 0.0))
        back = ease(progress(tau, A["followS"], 2 * A["followS"]))
        return goalie.play(at, _unit(spot, goal), poses.mix(pose, SHOOT, back), lerp(deg, CARRY, back))

    released = shooter(0.0)
    blue = (K["landX"], gl - D["blueFromGoalLineM"], puck_z)
    air = Flight(released, blue, (0.0, 0.0, -CFG["gravityMs2"]), K["airS"])

    def slide(name, tau):
        """Along the ice from the far blue line, slowing, into the net or past it to the boards."""
        side, past = K["in" if name == "shot" else "miss"]
        k = progress(tau, K["airS"], K["airS"] + K["slideS"])
        return lerp3(blue, (side, gl + past, puck_z), k * (1 + K["slows"] * (1 - k)))

    def struck(name, tau):
        return air.at(tau) if tau < K["airS"] else slide(name, tau)

    mat, seconds = draw.glow("trail", T), K["airS"] + K["slideS"]
    trails = {name: draw.trail(name, lambda s, name=name: struck(name, s), seconds, T["samples"], T["radiusM"], mat) for name in ("shot", "miss")}

    def the_play(name, tau):
        """His shot, everyone else on the ice, and the puck."""
        held = shooter(tau)
        came = progress(tau, A["getsS"] - 2.2, A["getsS"])
        at = lerp3((*out(A["puckFrom"]), puck_z), held, 1 - (1 - came) ** 1.6) if tau < A["getsS"] else held if tau < 0 else struck(name, tau)
        for side, team in men.items():
            for man, (x, y, speed) in zip(team, CFG["skaters"][side]):
                here = out((x, y + speed * tau))
                skate(man, here, _unit(here, at), tau + x, 0.5)
        rival.set(CFG["away"], DOWN)
        return at

    def change(tau):
        """The dark goalkeeper off to the bench, the extra attacker on."""
        (a, b, speed), (c, d, fast) = ([out(p, 1) if isinstance(p, tuple) else p for p in X[k]] for k in ("goalie", "extra"))
        gone = max(0.0, speed * tau) if tau > 0 else 0.0
        way = _unit(a, b)
        if gone > 0:
            rival.play((a[0] + way[0] * gone, a[1] + way[1] * gone), way, hockey.stride(SHOOT, tau, CFG["strideHz"], 0.9), CARRY)
        else:
            rival.set(a, DOWN)
        on, extra = max(0.0, fast * (tau - X["waitS"])), men["dark"][0]
        way = _unit(c, d)
        skate(extra, (c[0] + way[0] * on, c[1] + way[1] * on), way, tau)
        goalie.set(crease, UP)
        for i, man in enumerate([*men["light"], *men["dark"][1:]]):
            skate(man, (CFG["away"][0] + 2 * i, CFG["away"][1]), UP, 0.0, 0.0)
        return (*out((3.0, 20.0)), puck_z)

    def faceoff(tau):
        """The face-off in the end of the team that iced the puck, its goalkeeper behind it."""
        dot, half = out((D["endSpotSideM"], D["endSpotFromGoalLineM"])), F["apartM"] / 2
        bow = {**SHOOT, "waist": (38, 0, 8)}
        men["light"][0].set((dot[0], dot[1] - half - 0.35), UP, bow, CARRY - F["leanDeg"])
        men["dark"][0].set((dot[0], dot[1] + half + 0.35), DOWN, bow, CARRY)
        for side, places in F["others"].items():
            for man, place in zip(men[side][1:], places):
                here = out(place)
                skate(man, here, _unit(here, dot), tau, 0.15)
        goalie.set(crease, _unit(crease, dot))
        rival.set(CFG["away"], DOWN)
        return (*dot, puck_z)

    def cheer(tau):
        k, f = ease(progress(tau, 0.0, C["s"])), goalie.fig
        f.place((*crease, 0.0), facing_deg(UP))
        f.pose(poses.mix(hockey.POSES["ready"], {**poses.CELEBRATE, "fingers_r": (70, 40, 0)}, k))
        f.plant(hockey.skate_height())
        top = Vector(f.position("wrist_r"))
        goalie.stick.hold(top, top + Vector(C["stick"]), (1.0, 0.0))
        for man, (x, y, phase) in zip(men["light"], C["mates"]):
            here = lerp3((*out((x, y)), 0), (*crease, 0), 0.12 * k)[:2]
            skate(man, here, _unit(here, crease), tau + phase, 0.35)
        for i, man in enumerate(men["dark"]):
            skate(man, (CFG["away"][0] + 2 * i, CFG["away"][1]), UP, 0.0, 0.0)
        rival.set((CFG["away"][0] - 3, CFG["away"][1]), DOWN)
        return (*out((4.0, 9.0)), puck_z)

    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, t["when"]), t["play"]) for t in CFG["takes"]]
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "net": lambda: (0.0, gl, 0.0), "own": lambda: (0.0, -gl, 0.0), "puck": lambda: tuple(puck.location),
        "goalie": lambda: (*goalie.fig.root.location[:2], 0.0)})
    pictures = {"change": change, "faceoff": faceoff, "cheer": cheer}

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau = clock.at(t)
        puck.location = pictures[play](tau) if play in pictures else the_play(play, tau)
        for name, tube in trails.items():
            draw.reveal(tube, 0.0, progress(tau, 0.0, seconds) if name == play else 0.0)
        scored = play == "shot" and puck.location.y > gl
        lit.hide_render, unlit.hide_render = not scored, scored
        lamp.energy = CFG["lampW"] if scored else 0.0
        cam.update(t)

    rig.bake(timing, update, [(puck, ("location",)), (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)),
                              *cam.targets(), *goalie.targets(), *rival.targets(),
                              *[x for team in men.values() for man in team for x in man.targets()],
                              *[x for c in trails.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
