"""sport-steal-first: a man who steals second, and then, because no rule says he may not, steals first.

Between first and second one runner goes there and back (CFG["runs"], on the narration's clock); a
team-mate waits on third for a throw that never comes. In 1911 nobody wears a helmet. A manager and an
umpire argue about it, and today the umpire's fist goes up: out."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import ease, facing_deg
from lib.timing import progress
from sports import baseball

LIGHT, DARK, BLUE = (0.55, 0.55, 0.53), (0.05, 0.055, 0.07), (0.03, 0.045, 0.09)
CFG = {
    "menM": 1.80, "catcherBallM": (0.10, -0.52, 0.66),
    # where the runner is between first (0) and second (1); he leads off a little way from the base he is on
    "runs": [
        {"when": ("scene", "hook"), "v": 0.96}, {"when": ("word", "but you", "hook", -0.1), "v": 0.93}, {"when": ("word", "In 1911", "hook"), "v": 0.35}, {"when": ("sceneEnd", "hook"), "v": 0.02},
        {"when": ("scene", "setup"), "v": 0.10, "cut": True}, {"when": ("scene", "plan"), "v": 0.12}, {"when": ("word", "If", "plan"), "v": 0.62}, {"when": ("sceneEnd", "plan"), "v": 0.97},
        {"when": ("scene", "hold"), "v": 0.99, "cut": True}, {"when": ("scene", "back"), "v": 0.93, "cut": True}, {"when": ("word", "goes", "back"), "v": 0.90}, {"when": ("word", "just", "back"), "v": 0.02},
        {"when": ("scene", "legal"), "v": 0.02}, {"when": ("scene", "rule"), "v": 0.80, "cut": True}, {"when": ("word", "and you", "rule"), "v": 0.03}, {"when": ("scene", "loop"), "v": 0.97, "cut": True},
    ],
    "gait": {"fullPerS": 0.12, "leadPerS": 0.02, "lookS": 0.06},                       # shares of the way per second: at a sprint, standing still
    # the man on third: his lead, and how he edges toward home when the trap is set
    "third": {"leadM": 2.6, "edgeM": 1.6, "from": ("word", "the man on third", "plan"), "s": 0.8},
    "home": {"from": ("word", "runs home", "plan", -0.2), "to": ("scene", "hold"), "growS": 0.8, "look": {"color": (1.0, 0.72, 0.08), "strength": 4.0, "alpha": 0.95}, "radiusM": 0.13, "liftM": 0.12},
    "rings": {"from": ("word", "a man on third", "setup"), "to": ("scene", "plan"), "radiusM": 0.12, "ringM": 1.8, "liftM": 0.10, "growS": 0.3},
    # the fielders: metres from their base (x toward the first-base side, y toward centre field)
    "fielders": {"first": (1, (-3.4, -0.4)), "second": (2, (1.5, 1.4)), "short": (2, (-7.0, 1.0)), "third": (3, (1.2, 2.2))},
    # the argument beside first base, and the umpire's call
    "argue": {"umpire": (1.6, 3.2), "manager": (0.35, 2.55), "umpireM": 1.80, "managerM": 1.74, "hz": 1.5,
              "wild": {"shoulder_l": (-62, -30, 0), "elbow_l": (-62, 0, 0), "shoulder_r": (-88, 24, 0), "elbow_r": (-40, 0, 0), "waist": (12, 0, 0), "neck": (-6, 0, 0), "fingers_l": (30, 20, 0), "fingers_r": (50, 30, 0)},
              "calm": {**poses.STAND, "shoulder_l": (-24, -6, 0), "elbow_l": (-96, 0, 18), "shoulder_r": (-24, 6, 0), "elbow_r": (-96, 0, -18)}},
    "out": {"at": (-0.6, 2.7), "faces": (0.8, -0.6), "from": ("word", "and you", "rule", 0.05), "s": 0.3,
            "pose": {**poses.STAND, "waist": (10, 0, 8), "shoulder_r": (-118, 28, 0), "elbow_r": (-92, 0, 0), "fingers_r": (85, 50, 0), "hip_l": (-14, -6, 0), "knee_l": (22, 0, 0)}},
    "takes": [{"when": ("scene", "hook"), "play": "run"}, {"when": ("scene", "legal"), "play": "argue"}, {"when": ("scene", "rule"), "play": "out"}, {"when": ("scene", "loop"), "play": "run"}],
    "fStop": 6.3,
    "camera": [
        {"when": ("scene", "hook"), "on": "runner", "eye": (4.4, -2.4, 1.3), "look": (-0.2, 0.1, 1.05), "fov": 42.0},
        {"when": ("word", "but you", "hook"), "on": "runner", "eye": (4.4, -2.9, 1.2), "look": (0.0, 0.0, 1.05), "fov": 42.0},
        {"when": ("word", "In 1911", "hook", -0.001), "on": "runner", "eye": (4.2, -3.0, 1.1), "look": (0.0, 0.0, 1.05), "fov": 42.0},
        {"when": ("word", "In 1911", "hook"), "on": "first", "eye": (4.6, -4.0, 1.5), "look": (-1.8, 1.8, 0.85), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "first", "eye": (4.0, -3.6, 1.4), "look": (-0.6, 0.6, 0.90), "fov": 44.0},
        {"when": ("scene", "setup"), "eye": (0.0, -22.0, 66.0), "look": (0.0, 20.0, 0.0), "fov": 56.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "eye": (0.0, -18.0, 60.0), "look": (0.0, 20.0, 0.0), "fov": 56.0},
        {"when": ("scene", "plan"), "on": "runner", "eye": (-3.6, -4.2, 1.4), "look": (0.0, 0.0, 1.05), "fov": 42.0, "cut": True},
        {"when": ("word", "If", "plan", -0.001), "on": "runner", "eye": (-4.0, -3.2, 1.2), "look": (0.0, 0.0, 1.05), "fov": 42.0},
        {"when": ("word", "If", "plan"), "on": "third", "eye": (-3.0, 4.6, 2.0), "look": (2.2, -4.0, 0.5), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "plan"), "on": "third", "eye": (-3.4, 5.4, 2.8), "look": (4.0, -6.0, 0.2), "fov": 50.0},
        {"when": ("scene", "hold"), "eye": (1.3, 2.4, 1.0), "look": (0.0, -1.1, 0.80), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "hold"), "eye": (0.9, 1.5, 0.9), "look": (0.02, -1.1, 0.80), "fov": 38.0},
        {"when": ("scene", "back"), "on": "runner", "eye": (4.6, -2.0, 1.2), "look": (0.0, 0.0, 1.05), "fov": 42.0, "cut": True},
        {"when": ("word", "steals", "back", -0.001), "on": "runner", "eye": (4.4, -3.0, 1.1), "look": (0.0, 0.0, 1.05), "fov": 42.0},
        {"when": ("word", "steals", "back"), "on": "first", "eye": (2.4, -5.2, 1.3), "look": (-2.6, 3.2, 0.85), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "back"), "on": "first", "eye": (2.2, -4.2, 1.3), "look": (-0.4, 0.4, 0.95), "fov": 42.0},
        {"when": ("scene", "legal"), "on": "first", "eye": (4.6, 0.0, 1.5), "look": (1.0, 3.0, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "legal"), "on": "first", "eye": (4.0, 0.7, 1.5), "look": (1.0, 3.0, 1.30), "fov": 40.0},
        {"when": ("scene", "rule"), "on": "runner", "eye": (3.8, -3.8, 1.2), "look": (0.0, 0.0, 1.05), "fov": 42.0, "cut": True},
        {"when": ("word", "and you", "rule", -0.001), "on": "runner", "eye": (3.6, -3.4, 1.2), "look": (0.0, 0.0, 1.05), "fov": 42.0},
        {"when": ("word", "and you", "rule"), "on": "first", "eye": (2.9, 0.9, 1.35), "look": (-0.6, 2.4, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "first", "eye": (2.3, 1.2, 1.35), "look": (-0.6, 2.5, 1.35), "fov": 40.0},
        {"when": ("scene", "loop"), "on": "runner", "eye": (4.4, -1.6, 1.4), "look": (-0.2, 0.1, 1.00), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "runner", "eye": (4.4, -2.4, 1.3), "look": (-0.2, 0.1, 1.05), "fov": 42.0},
    ],
    "away": (0.0, -60.0),
}


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lighting.stadium_day()
    first, second, third = (baseball.base_at(n) for n in (1, 2, 3))
    G, H, R, A, O, TH = (CFG[k] for k in ("gait", "home", "rings", "argue", "out", "third"))
    baseball.Pitcher(baseball.rubber_front()[1] - 1.9, kit=DARK).pose(0.0)
    baseball.Batter((0.02, 0.50, 0.85), kit=LIGHT).pose(0.0)
    baseball.catcher(DARK)
    runner, mate = Figure("runner", CFG["menM"], LIGHT), Figure("mate", CFG["menM"] + 0.03, LIGHT)
    for name, (n, (dx, dy)) in CFG["fielders"].items():
        fig, base = Figure(name, CFG["menM"] + 0.04, DARK), baseball.base_at(n)
        baseball.dress(fig, "pitcher")
        at = (base[0] + dx, base[1] + dy)
        fig.place((*at, 0.0), facing_deg(_unit(at, (0.0, 0.0))))
        fig.pose(baseball.POSES["lead"])
        fig.plant()
    umpire, manager = Figure("umpire", A["umpireM"], BLUE), Figure("manager", A["managerM"], DARK)
    ball = baseball.ball()
    ball.location = Vector(baseball.PLAYERS["catcher"]["at"]) + Vector((CFG["catcherBallM"][0], -CFG["catcherBallM"][1], CFG["catcherBallM"][2]))
    path_m, way = math.dist(first[:2], second[:2]), _unit(first, second)
    glow = draw.glow("gold", H["look"])
    circle = [(R["ringM"] * math.cos(2 * math.pi * i / 48), R["ringM"] * math.sin(2 * math.pi * i / 48), R["liftM"]) for i in range(49)]
    rings = [draw.tube(f"on base {i}", circle, R["radiusM"], glow) for i in range(2)]
    home = draw.tube("the way home", [(*third[:2], H["liftM"]), (0.0, 0.0, H["liftM"])], H["radiusM"], glow)
    runs = Track(timing, CFG["runs"])
    spans = {k: (when(timing, s["from"]), when(timing, s["to"])) for k, s in (("home", H), ("rings", R))}
    trap, called = when(timing, TH["from"]), when(timing, O["from"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    cuts = [k["t"] for k in runs.keys if k.get("cut")]

    def run(t):
        """The runner on his line: his speed says whether he sprints, and its sign which way he faces."""
        share = runs.at(t)
        before = max([t - G["lookS"], *(c for c in cuts if c <= t)])
        after = min([t + G["lookS"], *(c - 1e-3 for c in cuts if c > t)])
        speed = (runs.at(after) - runs.at(before)) / max(1e-6, after - before)
        pace = ease(progress(abs(speed), G["leadPerS"], G["fullPerS"]))
        facing = way if speed > 0 or (pace == 0 and share < 0.5) else tuple(-c for c in way)
        metres = share * path_m
        runner.place((first[0] + way[0] * metres, first[1] + way[1] * metres, 0.0), facing_deg(facing))
        runner.pose(poses.mix(baseball.POSES["lead"], poses.sprint((metres if speed > 0 else -metres) / poses.STRIDE_M), pace))
        runner.plant()

    def official(fig, at, toward, pose):
        fig.place((first[0] + at[0], first[1] + at[1], 0.0), facing_deg(toward))
        fig.pose(pose)
        fig.plant()

    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"runner": lambda: (*runner.root.location[:2], 0.0), "first": lambda: (*first[:2], 0.0), "third": lambda: (*third[:2], 0.0)})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        run(t)
        edge = TH["leadM"] + TH["edgeM"] * ease(progress(t, trap, trap + TH["s"]))
        line = _unit(third, (0.0, 0.0))
        mate.place((third[0] + line[0] * edge, third[1] + line[1] * edge, 0.0), facing_deg(line))
        mate.pose(baseball.POSES["lead"])
        mate.plant()
        hidden = (CFG["away"][0] - first[0], CFG["away"][1] - first[1])
        beat = math.sin(2 * math.pi * A["hz"] * t)
        if play == "argue":
            face = _unit(A["umpire"], A["manager"])
            official(umpire, A["umpire"], face, {**A["calm"], "head": (0.0, 0.0, 10.0 * math.sin(2.2 * t))})
            official(manager, A["manager"], (-face[0], -face[1]), poses.onto(A["wild"], {"shoulder_r": (-60, 24, 0), "elbow_r": (-70, 0, 0), "shoulder_l": (-86, -30, 0)}, 0.5 + 0.5 * beat))
        else:
            official(umpire, O["at"] if play == "out" else hidden, O["faces"], poses.mix(poses.STAND, O["pose"], ease(progress(t, called, called + O["s"]))))
            official(manager, (hidden[0] + 2, hidden[1]), (0.0, -1.0), poses.STAND)
        a, b = spans["home"]
        draw.reveal(home, 0.0, ease(progress(t, a, a + H["growS"])) if t < b else 0.0)
        a, b = spans["rings"]
        for ring, fig in zip(rings, (runner, mate)):
            ring.location = (*fig.root.location[:2], 0.0)
            draw.reveal(ring, 0.0, ease(progress(t, a, a + R["growS"])) if t < b else 0.0)
        cam.update(t)

    rig.bake(timing, update, [*cam.targets(), *[x for f in (runner, mate, umpire, manager) for x in f.targets()], *[(r, ("location",)) for r in rings],
                              *[x for c in (home, *rings) for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *cuts, *(b for _, b in spans.values())])
