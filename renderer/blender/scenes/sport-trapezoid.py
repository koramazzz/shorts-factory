"""sport-trapezoid: the shape behind the +Y net that shows a goalie where he may play the puck.

One play on its own clock (seconds; 0 = the puck reaches the goalie behind his net): it is shot in, two
men chase it, and he has already passed it out again. In the corner the same touch is a penalty.
The two areas are laid over the ice as glowing sheets: gold inside the shape, red in the corners."""
import math

from lib import draw, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import ease, facing_deg, lerp, lerp3
from lib.timing import progress
from sports import hockey

LIGHT, DARK, GREY = (0.62, 0.62, 0.60), (0.045, 0.05, 0.06), (0.16, 0.17, 0.18)
CFG = {
    "menM": 1.84, "goalieM": 1.85, "refM": 1.82, "aheadM": 1.0,
    # places are metres (side, out from the goal line; behind the net is negative)
    "dump": {"from": (-5.0, 19.0), "at": (1.5, -1.9), "seconds": 1.45, "followM": 6.0},
    "goalie": {"path": [(-1.9, (0.0, 1.0)), (-1.1, (1.9, 0.5)), (-0.35, (2.1, -1.35)), (0.75, (1.7, -1.55)), (1.9, (2.1, 0.2)), (2.8, (0.0, 1.0))], "passS": 0.55, "way": (0.9, -0.35)},
    "out": {"to": (9.8, 15.0), "seconds": 1.35},
    "chasers": [{"from": (-2.6, 15.5), "to": (0.9, 1.9), "startS": -1.5, "endS": 1.0}, {"from": (3.6, 17.5), "to": (4.6, 2.6), "startS": -1.5, "endS": 1.1}],
    "mates": [(9.6, 14.2), (-8.6, 8.0)],
    "corner": {"at": (6.7, -1.35), "way": (0.55, -0.6), "puckS": 0.5, "from": (4.6, -0.2), "ref": (4.3, 1.9)},
    "refArm": {**hockey.POSES["glide"], "waist": (6, 0, 0), "hips": (6, 0, 0), "neck": (-6, 0, 0), "shoulder_r": (-172, 6, 0), "elbow_r": (-6, 0, 0), "shoulder_l": (4, -10, 0), "elbow_l": (-20, 0, 0),
               "hip_l": (-30, -6, 0), "hip_r": (-30, 6, 0), "knee_l": (36, 0, 0), "knee_r": (36, 0, 0)},
    "arms": {"_l": (0.02, 0.10, 1.10), "_r": (-0.02, 0.14, 1.12)},
    "sheets": {"liftM": 0.004, "inside": {"color": (1.0, 0.60, 0.06), "strength": 1.6, "alpha": 0.62}, "corner": {"color": (1.0, 0.04, 0.02), "strength": 1.5, "alpha": 0.60}},
    "shown": {"inside": [(("word", "paints", "shape"), ("scene", "corner")), (("word", "He also", "close"), ("sceneEnd", "close"))],
              "corner": [(("scene", "hook"), ("scene", "dump")), (("scene", "corner"), ("scene", "wins"))]},
    "takes": [
        {"when": ("scene", "hook"), "play": "corner"}, {"when": ("scene", "dump"), "play": "play"}, {"when": ("scene", "corner"), "play": "corner"}, {"when": ("scene", "wins"), "play": "cheer"},
        {"when": ("scene", "close"), "play": "play"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.7}, {"when": ("word", "but it", "hook"), "v": 0.1}, {"when": ("word", "In 2005", "hook"), "v": 1.4}, {"when": ("sceneEnd", "hook"), "v": 2.4},
        {"when": ("scene", "dump"), "v": -1.9, "cut": True}, {"when": ("word", "shoots", "dump"), "v": -1.45}, {"when": ("sceneEnd", "dump"), "v": -0.25},
        {"when": ("scene", "brodeur"), "v": -1.9, "cut": True}, {"when": ("word", "He leaves", "brodeur"), "v": -1.0}, {"when": ("word", "passes", "brodeur"), "v": 0.5}, {"when": ("sceneEnd", "brodeur"), "v": 1.6},
        {"when": ("scene", "again"), "v": -1.3, "cut": True}, {"when": ("word", "The attack", "again"), "v": 0.65}, {"when": ("sceneEnd", "again"), "v": 1.9},
        {"when": ("scene", "shape"), "v": -1.7, "cut": True}, {"when": ("word", "Inside", "shape"), "v": -0.4}, {"when": ("sceneEnd", "shape"), "v": 1.2},
        {"when": ("scene", "corner"), "v": -0.9, "cut": True}, {"when": ("word", "1 touch", "corner"), "v": 0.0}, {"when": ("sceneEnd", "corner"), "v": 2.0},
        {"when": ("scene", "close"), "v": -0.9, "cut": True}, {"when": ("sceneEnd", "close"), "v": 1.6},
    ],
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "net", "eye": (3.0, 1.9, 1.7), "look": (7.3, -1.6, 0.75), "fov": 48.0},
        {"when": ("word", "In 2005", "hook", -0.001), "on": "net", "eye": (2.6, 2.6, 1.9), "look": (6.7, -1.2, 0.85), "fov": 48.0},
        {"when": ("word", "In 2005", "hook"), "on": "net", "eye": (1.4, 8.4, 7.4), "look": (4.6, -0.9, 0.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "net", "eye": (1.0, 7.4, 6.8), "look": (4.4, -0.9, 0.0), "fov": 48.0},
        {"when": ("scene", "dump"), "on": "net", "eye": (-6.0, 23.5, 2.6), "look": (-1.6, 4.0, 0.6), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "dump"), "on": "net", "eye": (-4.4, 19.5, 2.6), "look": (0.4, 0.5, 0.5), "fov": 42.0},
        {"when": ("scene", "brodeur"), "on": "net", "eye": (5.6, 3.6, 1.7), "look": (0.4, 0.5, 0.90), "fov": 48.0, "cut": True},
        {"when": ("word", "He leaves", "brodeur"), "on": "net", "eye": (5.9, 1.4, 1.6), "look": (1.4, -0.1, 0.85), "fov": 48.0},
        {"when": ("sceneEnd", "brodeur"), "on": "net", "eye": (6.2, 0.6, 1.5), "look": (2.1, -1.2, 0.85), "fov": 50.0},
        {"when": ("scene", "again"), "on": "net", "eye": (1.6, -3.2, 5.6), "look": (1.6, 1.0, 0.0), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "again"), "on": "net", "eye": (1.8, -3.2, 6.4), "look": (3.0, 3.0, 0.0), "fov": 60.0},
        {"when": ("scene", "shape"), "on": "net", "eye": (0.0, 9.6, 14.6), "look": (0.0, -0.8, 0.0), "fov": 56.0, "cut": True},
        {"when": ("word", "Inside", "shape", -0.001), "on": "net", "eye": (0.0, 8.6, 13.6), "look": (0.0, -0.8, 0.0), "fov": 56.0},
        {"when": ("word", "Inside", "shape"), "on": "net", "eye": (-2.6, 2.7, 2.2), "look": (1.7, -1.6, 0.70), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "shape"), "on": "net", "eye": (-2.1, 2.7, 2.1), "look": (1.8, -1.5, 0.75), "fov": 48.0},
        {"when": ("scene", "corner"), "on": "net", "eye": (0.6, 6.6, 6.2), "look": (5.6, -1.2, 0.0), "fov": 46.0, "cut": True},
        {"when": ("word", "1 touch", "corner", -0.001), "on": "net", "eye": (0.9, 6.0, 5.8), "look": (5.6, -1.2, 0.0), "fov": 46.0},
        {"when": ("word", "1 touch", "corner"), "on": "net", "eye": (2.4, 4.9, 1.6), "look": (5.4, -0.3, 1.05), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "corner"), "on": "net", "eye": (2.9, 4.9, 1.5), "look": (5.2, 0.2, 1.20), "fov": 46.0},
        {"when": ("scene", "wins"), "on": "net", "eye": (1.6, 5.0, 1.1), "look": (0.0, 0.9, 1.25), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "wins"), "on": "net", "eye": (-1.0, 4.6, 1.1), "look": (0.0, 0.9, 1.30), "fov": 44.0},
        {"when": ("scene", "close"), "on": "net", "eye": (4.6, 3.9, 1.8), "look": (1.6, -0.7, 0.80), "fov": 48.0, "cut": True},
        {"when": ("word", "He also", "close", -0.001), "on": "net", "eye": (4.9, 3.4, 1.8), "look": (2.0, -0.8, 0.80), "fov": 48.0},
        {"when": ("word", "He also", "close"), "on": "net", "eye": (0.0, 8.6, 13.4), "look": (0.0, -0.8, 0.0), "fov": 56.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "net", "eye": (0.0, 9.6, 14.8), "look": (0.0, -0.8, 0.0), "fov": 56.0},
    ],
    "away": (0.0, 70.0), "hide": (0.0, 0.0, -50.0),
}
OUT = (0.0, -1.0)


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def _along(path, tau):
    """Where he is on a path of (second, place), eased between its places."""
    for (a, p), (b, q) in zip(path, path[1:]):
        if tau <= b:
            return lerp3((*p, 0), (*q, 0), ease(progress(tau, a, b)))[:2]
    return path[-1][1]


def build(timing):
    hockey.rink()
    hockey.lights()
    hockey.goal(1)
    hockey.goal(-1)
    gl, end, D = hockey.goal_line_y(), hockey.half_length(), hockey.DIMENSIONS
    U, G, O, C, S = (CFG[k] for k in ("dump", "goalie", "out", "corner", "sheets"))
    GLIDE, CARRY, STRIDE = hockey.POSES["glide"], hockey.SHOT["carryDeg"], hockey.RUSH["strideHz"]
    goalie = hockey.Goalie("goalie", CFG["goalieM"], DARK)
    shooter = hockey.Skater("shooter", CFG["menM"], LIGHT)
    chasers = [hockey.Skater(f"chaser {i}", CFG["menM"] + 0.02 * i, LIGHT) for i in range(2)]
    mates = [hockey.Skater(f"mate {i}", CFG["menM"] + 0.02, DARK) for i in range(2)]
    ref = Figure("referee", CFG["refM"], GREY, outfit=hockey.LOOK["outfit"])
    hockey.dress(ref)
    puck, high = hockey.puck(), D["puckM"][1] / 2

    def place(p):
        """A place given as (side, metres out from the goal line)."""
        return (p[0], gl - p[1])

    # the areas, as flat sheets just over the ice: the painted shape, and each corner beside it out to the boards
    near, far = D["goalWidthM"] / 2 + D["trapezoidGoalLineM"], D["goalWidthM"] / 2 + D["trapezoidEndM"]
    glow = {k: draw.glow(f"area {k}", S[k]) for k in ("inside", "corner")}
    z = S["liftM"]
    sheets = {"inside": [mesh.mesh_object("inside", [(-near, gl, z), (near, gl, z), (far, end, z), (-far, end, z)], [(0, 1, 2, 3)], glow["inside"], smooth=False)], "corner": []}
    rim = [(hockey.half_width(y), y) for y in (lerp(end, gl, i / 24) for i in range(25))]
    for s in (1, -1):
        edge = [(near, gl), (far, end), *[p for p in rim if p[0] > far]]
        verts = [(s * x, y, z) for x, y in edge]
        sheets["corner"].append(mesh.mesh_object(f"corner {s}", verts, [tuple(range(len(verts)))[::s]], glow["corner"], smooth=False))

    def put_away(*men):
        for i, man in enumerate(men):
            man.set((CFG["away"][0] + 2 * i, CFG["away"][1]), OUT, GLIDE, CARRY)

    def referee(at, arm, watch):
        ref.place((*at, 0.0), facing_deg(_unit(at, watch)))
        ref.pose(poses.mix({**CFG["refArm"], "shoulder_r": (4, 10, 0), "elbow_r": (-20, 0, 0)}, CFG["refArm"], arm))
        ref.plant(hockey.skate_height())

    path = [(s, place(p)) for s, p in G["path"]]
    start, reach, target = place(U["from"]), place(U["at"]), place(O["to"])

    def keeper(tau):
        """Out of his net, round the post to the puck, one touch, and home again; returns the puck on his blade."""
        here, ahead = _along(path, tau), _along(path, tau + 0.12)
        home = tau < path[0][0] or tau > path[-1][0]
        way = OUT if home else G["way"] if -0.45 < tau < G["passS"] + 0.35 else _unit(here, ahead) if math.dist(here, ahead) > 0.02 else G["way"]
        if home:
            goalie.set(here, OUT)
            return None
        return goalie.play(here, way, hockey.stride(GLIDE, tau, STRIDE, 0.7), CARRY)

    def play(t, tau):
        """Shot in, chased, and passed straight back out."""
        gone = progress(tau, -U["seconds"], U["seconds"])
        way = _unit(start, reach)
        shooter.set([a + w * U["followM"] * gone for a, w in zip(start, way)], way, hockey.stride(GLIDE, tau, STRIDE, 0.8), CARRY)
        for man, c in zip(chasers, CFG["chasers"]):
            a, b = place(c["from"]), place(c["to"])
            k = progress(tau, c["startS"], c["endS"])
            man.set(lerp3((*a, 0), (*b, 0), 1 - (1 - k) ** 1.6)[:2], _unit(a, b), hockey.stride(GLIDE, tau, STRIDE, 1 - k), CARRY)
        for man, p in zip(mates, CFG["mates"]):
            man.set(place(p), _unit(place(p), reach), GLIDE, CARRY)
        referee((-9.0, gl - 6.0), 0.0, reach)
        held = keeper(tau)
        if tau < 0:
            return (*lerp3((*start, 0), (*(held or reach)[:2], 0), progress(tau, -U["seconds"], 0.0))[:2], high)
        if tau < G["passS"]:
            return held
        keeper(G["passS"])
        left = goalie.play(_along(path, G["passS"]), G["way"], hockey.stride(GLIDE, G["passS"], STRIDE, 0.7), CARRY)
        keeper(tau)
        return (*lerp3(left, (*target, high), progress(tau, G["passS"], G["passS"] + O["seconds"]))[:2], high)

    def corner(t, tau):
        """The same touch a few steps farther out; the referee's arm goes up."""
        put_away(shooter, *chasers, *mates)
        a, b = place(C["from"]), place(C["at"])
        here = lerp3((*a, 0), (*b, 0), ease(progress(tau, -1.3, -0.05)))[:2]
        held = goalie.play(here, C["way"], hockey.stride(GLIDE, tau, STRIDE, 0.7 * (1 - ease(progress(tau, -0.5, 0.0)))), CARRY)
        referee(place(C["ref"]), ease(progress(tau, 0.45, 0.8)), b)
        return held if tau >= -0.1 else (held[0] + 0.9 * (-0.1 - tau), held[1] + 0.5 * (-0.1 - tau), high)

    def cheer(t, tau):
        """In his crease with both arms in the air."""
        put_away(shooter, *chasers, *mates)
        referee((-9.0, gl - 6.0), 0.0, (0.0, gl))
        up = ease(progress(t, starts["cheer"], starts["cheer"] + 0.5))
        sway = 0.05 * math.sin(2 * math.pi * 0.9 * t)
        goalie.set((sway, gl - CFG["aheadM"]), OUT, {k: tuple(c * up for c in v) for k, v in CFG["arms"].items()})
        return CFG["hide"]

    pictures = {"play": play, "corner": corner, "cheer": cheer}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    starts = {p: s for s, p in reversed(takes)}
    shown = {k: [(when(timing, a), when(timing, b)) for a, b in spans] for k, spans in CFG["shown"].items()}
    clock = Track(timing, CFG["clock"])
    # the camera's places are (side, out) too, so its y runs back from the goal line
    shots = [{**k, **{f: (k[f][0], -k[f][1], k[f][2]) for f in ("eye", "look")}} for k in CFG["camera"]]
    cam = Camera(timing, shots, CFG["fStop"], {"net": lambda: (0.0, gl, 0.0)})

    def update(t):
        play_ = [p for s, p in takes if t >= s][-1]
        puck.location = pictures[play_](t, clock.at(t))
        for k, areas in sheets.items():
            for area in areas:
                area.hide_render = not any(a <= t < b for a, b in shown[k])
        cam.update(t)

    everyone = [goalie, shooter, *chasers, *mates, ref]
    areas = [a for group in sheets.values() for a in group]
    rig.bake(timing, update, [(puck, ("location",)), *[(a, ("hide_render",)) for a in areas], *cam.targets(), *[x for m in everyone for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(b for spans in shown.values() for span in spans for b in span), *(k["t"] for k in clock.keys if k.get("cut"))])
