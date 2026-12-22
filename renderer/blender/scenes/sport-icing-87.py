"""sport-icing-87: a team that shoots the puck the length of the ice again and again.

A shooter near his own net (-Y) sends puck after puck to the far boards; plays (CFG["plays"]) say which
team shoots when and how often. Bottles and paper rain onto the ice, 87 glowing lanes pile up seen from
above, and the far goal line lights up when the rule arrives. New York is the light kit, Boston the dark."""
import math
import random

from lib import draw, mesh, poses, rig
from lib.director import Camera
from lib.keys import when
from lib.motion import Flight, ease, lerp, lerp3
from lib.nodes import material
from lib.timing import progress
from sports import hockey

LIGHT, DARK = (0.62, 0.62, 0.60), (0.045, 0.05, 0.06)
CFG = {
    "menM": 1.85, "goalieM": 1.90, "strideHz": 1.3,
    # who shoots, from when to when, the first shot this long after the start and then every so often (s)
    "plays": [
        {"team": "dark", "from": ("scene", "hook"), "to": ("scene", "before"), "firstS": 0.45, "everyS": 1.55},
        {"team": "light", "from": ("scene", "before"), "to": ("scene", "angry"), "firstS": 1.6, "everyS": 1.5},
        {"team": "light", "from": ("scene", "angry"), "to": ("scene", "revenge"), "firstS": 0.6, "everyS": 30.0},
        {"team": "dark", "from": ("scene", "revenge"), "to": ("scene", "count"), "firstS": 0.7, "everyS": 1.15},
        {"team": "dark", "from": ("scene", "count"), "to": ("scene", "rule"), "firstS": 0.4, "everyS": 30.0},
        {"team": "dark", "from": ("scene", "rule"), "to": ("scene", "loop"), "firstS": 3.1, "everyS": 30.0},
        {"team": "dark", "from": ("scene", "loop"), "to": ("sceneEnd", "loop", 1.0), "firstS": 0.9, "everyS": 1.6},
    ],
    "shot": {"windupS": 0.45, "followS": 0.35, "slideS": 1.9, "slows": 0.45, "beyondM": 0.12, "spreadM": 9.0, "seed": 31},
    "pucks": 4, "streak": {"color": (1.0, 0.78, 0.22), "strength": 5.0, "alpha": 0.85, "radiusM": 0.03, "share": 0.30},
    "shooterAt": (-1.6, 9.0),                                         # side, metres out from his goal line
    "others": {"shooting": [(4.6, 13.0), (-5.2, 17.5), (2.0, 21.0)], "chasing": [(1.4, 15.4), (-3.4, 14.2), (6.2, 19.0), (-0.6, 24.0)]},
    "driftMs": 0.5,
    "crowdThrows": {"from": ("word", "The fans", "angry", 0.1), "to": ("scene", "revenge"), "count": 26, "overS": 1.8, "airS": 1.25,
                    "areaM": ((-2.8, 2.8), (3.0, 10.5)), "sideM": 17.0, "heightM": 6.0, "spinRadS": 9.0, "seed": 5,
                    "bottleM": (0.036, 0.25), "glass": (0.10, 0.22, 0.07), "paperM": 0.075, "paper": (0.82, 0.81, 0.77)},
    "lanes": {"count": 87, "from": ("word", "87", "count"), "to": ("scene", "rule"), "overS": 1.3, "growS": 0.35, "startM": 12.0, "sideM": 8.5, "liftM": 0.05,
              "seed": 87, "look": {"color": (1.0, 0.74, 0.14), "strength": 2.4, "alpha": 0.85}, "radiusM": 0.035},
    "line": {"from": ("word", "far", "rule"), "to": ("scene", "loop"), "growS": 0.5, "widthM": 0.35, "liftM": 0.03,
             "look": {"color": (1.0, 0.12, 0.08), "strength": 5.0, "alpha": 0.95}},
    "fStop": 6.3,
    "camera": [
        {"when": ("scene", "hook"), "on": "shooter", "eye": (2.3, -3.0, 1.0), "look": (-0.1, 0.9, 0.85), "fov": 44.0},
        {"when": ("word", "on purpose", "hook", -0.001), "on": "shooter", "eye": (1.5, -3.8, 1.5), "look": (0.2, 6.0, 0.8), "fov": 44.0},
        {"when": ("word", "on purpose", "hook"), "on": "far", "eye": (3.2, -5.6, 1.1), "look": (-1.2, 1.5, 0.5), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "far", "eye": (2.2, -4.6, 0.9), "look": (-1.2, 2.0, 0.5), "fov": 50.0},
        {"when": ("scene", "before"), "on": "shooter", "eye": (-3.6, 3.4, 1.4), "look": (0.0, 0.0, 0.95), "fov": 42.0, "cut": True},
        {"when": ("word", "If", "before", -0.001), "on": "shooter", "eye": (-3.0, 3.0, 1.2), "look": (0.0, 0.0, 0.95), "fov": 42.0},
        {"when": ("word", "If", "before"), "on": "shooter", "eye": (1.4, -5.2, 2.8), "look": (0.4, 12.0, 0.4), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "before"), "on": "shooter", "eye": (1.0, -4.0, 3.8), "look": (0.2, 16.0, 0.0), "fov": 50.0},
        {"when": ("scene", "angry"), "on": "shooter", "eye": (2.6, 4.2, 1.1), "look": (0.0, 0.0, 1.05), "fov": 42.0, "cut": True},
        {"when": ("word", "The fans", "angry", -0.001), "on": "shooter", "eye": (2.0, 3.6, 1.1), "look": (0.0, 0.0, 1.05), "fov": 42.0},
        {"when": ("word", "The fans", "angry"), "on": "centre", "eye": (1.2, 14.6, 1.5), "look": (0.0, 4.0, 1.0), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "angry"), "on": "centre", "eye": (0.5, 12.8, 0.9), "look": (0.0, 5.0, 0.3), "fov": 48.0},
        {"when": ("scene", "revenge"), "on": "shooter", "eye": (-2.4, -3.4, 1.0), "look": (0.4, 2.4, 0.8), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "revenge"), "on": "shooter", "eye": (-1.4, -3.9, 1.6), "look": (0.6, 7.0, 0.6), "fov": 46.0},
        {"when": ("scene", "count"), "on": "centre", "eye": (0.0, -35.0, 9.5), "look": (0.0, -8.0, 0.0), "fov": 60.0, "cut": True},
        {"when": ("sceneEnd", "count"), "on": "centre", "eye": (0.0, -32.0, 11.0), "look": (0.0, -6.0, 0.0), "fov": 60.0},
        {"when": ("scene", "rule"), "on": "far", "eye": (-5.0, -7.0, 2.6), "look": (0.0, 0.6, 0.3), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "far", "eye": (-3.6, -5.0, 1.7), "look": (0.3, 1.0, 0.3), "fov": 50.0},
        {"when": ("scene", "loop"), "on": "shooter", "eye": (3.4, -1.6, 1.1), "look": (0.0, 0.4, 0.90), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "shooter", "eye": (2.3, -3.0, 1.0), "look": (-0.1, 0.9, 0.85), "fov": 44.0},
    ],
    "hide": (0.0, 0.0, -50.0), "away": (0.0, 70.0),
}
UP, DOWN = (0.0, 1.0), (0.0, -1.0)


def _toward(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


class Thrown:
    """A bottle or a ball of paper from the stands: through the air, then lying where it landed."""

    def __init__(self, i, rng, mats):
        W = CFG["crowdThrows"]
        (x0, x1), (y0, y1) = W["areaM"]
        r, h = W["bottleM"]
        self.bottle = i % 2 == 0
        if self.bottle:
            self.obj = mesh.lathe(f"bottle {i}", [(-h / 2, 0), (-h / 2, r), (h * 0.12, r), (h * 0.30, r * 0.42), (h / 2, r * 0.42), (h / 2, 0)], 20, mats[0])
        else:
            self.obj = draw.sphere(f"paper {i}", W["paperM"] * rng.uniform(0.7, 1.2), mats[1], 7, 9)
        end = (rng.uniform(x0, x1), rng.uniform(y0, y1), r if self.bottle else W["paperM"] * 0.8)
        side = rng.choice((-1, 1))
        self.flight = Flight((side * W["sideM"], end[1] + rng.uniform(-6, 6), W["heightM"]), end, (0.0, 0.0, -9.81), W["airS"])
        self.at, self.turn, self.spin = i / W["count"] * W["overS"], rng.uniform(0, 6.28), rng.uniform(0.6, 1.4) * W["spinRadS"]

    def update(self, since):
        s = since - self.at
        if s < 0:
            self.obj.location = CFG["hide"]
            return
        air = min(s, self.flight.seconds)
        self.obj.location = self.flight.at(air)
        down = air >= self.flight.seconds
        self.obj.rotation_euler = (math.pi / 2, 0.0, self.turn) if down and self.bottle else (math.pi / 2 + self.spin * (air - self.flight.seconds), 0.0, self.turn)


def build(timing):
    hockey.rink()
    hockey.lights()
    hockey.goal(1)
    hockey.goal(-1)
    S, K, W, L, G, A = (CFG[k] for k in ("shot", "streak", "crowdThrows", "lanes", "line", "others"))
    gl, end_y, puck_z = hockey.goal_line_y(), hockey.half_length() - S["beyondM"], hockey.DIMENSIONS["puckM"][1] / 2
    goalies = {"light": hockey.Goalie("light goalie", CFG["goalieM"], LIGHT), "dark": hockey.Goalie("dark goalie", CFG["goalieM"], DARK)}
    men = {side: [hockey.Skater(f"{side} {i}", CFG["menM"] + 0.02 * (i % 3), kit) for i in range(len(A["chasing"]))]
           for side, kit in (("light", LIGHT), ("dark", DARK))}
    spot = (CFG["shooterAt"][0], -gl + CFG["shooterAt"][1])
    plays = [{**p, "a": when(timing, p["from"]), "b": when(timing, p["to"])} for p in CFG["plays"]]
    rng = random.Random(S["seed"])
    ends = [(rng.uniform(-S["spreadM"], S["spreadM"]) * 0.5, end_y, puck_z) for _ in range(CFG["pucks"])]
    pucks = [hockey.puck() for _ in ends]

    def shoot(man, tau):
        """The shooter tau seconds from a shot; returns where the puck lies on his blade."""
        pose, deg = hockey.wrist_shot(progress(tau, -S["windupS"], 0.0))
        back = ease(progress(tau, S["followS"], 2 * S["followS"]))
        return man.puck_spot(*man.set(spot, UP, poses.mix(pose, hockey.POSES["carry"], back), lerp(deg, hockey.SHOT["carryDeg"], back)))

    released = shoot(men["dark"][0], 0.0)

    def slid(i, tau):
        """Share of its way puck i has come tau seconds after its shot."""
        k = progress(tau, 0.0, S["slideS"])
        return k * (1 + S["slows"] * (1 - k))

    mat = draw.glow("streak", K)
    streaks = [draw.tube(f"streak {i}", [lerp3(released, e, j / 20) for j in range(21)], K["radiusM"], mat) for i, e in enumerate(ends)]
    glass = material("bottle", lambda g: g.principled(Base_Color=(*W["glass"], 1), Roughness=0.08, Coat_Weight=1.0))
    paper = material("paper", lambda g: g.principled(Base_Color=(*W["paper"], 1), Roughness=0.8))
    rng = random.Random(W["seed"])
    thrown = [Thrown(i, rng, (glass, paper)) for i in range(W["count"])]
    rng = random.Random(L["seed"])
    lane_mat = draw.glow("lanes", L["look"])
    lanes = [draw.tube(f"lane {i}", [(rng.uniform(-1, 1) * L["sideM"] * 0.7, -gl + rng.uniform(2.0, L["startM"]), L["liftM"]),
                                     (rng.uniform(-1, 1) * L["sideM"], end_y, L["liftM"])], L["radiusM"], lane_mat) for i in range(L["count"])]
    half = hockey.half_width(gl)
    line = mesh.strip("icing line", (-half, gl), (half, gl), G["widthM"], G["liftM"], draw.glow("icing line", G["look"]))
    span = {k: [when(timing, spec[e]) for e in ("from", "to")] for k, spec in (("thrown", W), ("lanes", L), ("line", G))}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"shooter": lambda: (*spot, 0.0), "far": lambda: (0.0, gl, 0.0), "centre": lambda: (0.0, 0.0, 0.0)})

    def place_men(play, t, tau):
        team, foes = men[play["team"]], men["light" if play["team"] == "dark" else "dark"]
        held = shoot(team[0], tau)
        for man, places in ((team[1:], A["shooting"]), (foes, A["chasing"])):
            for m, (x, out) in zip(man, places):
                here = (x, -gl + out + CFG["driftMs"] * (t - play["a"]))
                way = UP if man is not foes else _toward(here, spot)
                m.set(here, way, hockey.stride(hockey.POSES["glide"], t + x, CFG["strideHz"], 0.5), hockey.SHOT["carryDeg"])
        goalies[play["team"]].set((0.0, -gl + 1.2), UP)
        goalies["light" if play["team"] == "dark" else "dark"].set((0.0, gl - 1.2), DOWN)
        return held

    def update(t):
        play = next((p for p in reversed(plays) if t >= p["a"]), plays[0])
        since = t - play["a"] - play["firstS"]
        n = max(0, math.floor((since + S["windupS"]) / play["everyS"]))               # the shot he is taking or has just taken
        held = place_men(play, t, since - n * play["everyS"])
        shown = {}
        for i in (n - 2, n - 1, n):
            tau = since - i * play["everyS"]
            if i >= 0 and tau < play["everyS"] * 3:
                shown[i % len(pucks)] = tau
        for j, (puck, streak) in enumerate(zip(pucks, streaks)):
            tau = shown.get(j)
            k = slid(j, tau) if tau is not None and tau > 0 else 0.0
            puck.location = CFG["hide"] if tau is None else held if tau <= 0 else lerp3(released, ends[j], k)
            draw.reveal(streak, max(0.0, k - K["share"]), k if 0 < k < 1 else 0.0)
        for w in thrown:
            w.update(t - span["thrown"][0] if t < span["thrown"][1] else -1.0)
        for i, lane in enumerate(lanes):
            a = span["lanes"][0] + i / len(lanes) * L["overS"]
            draw.reveal(lane, 0.0, ease(progress(t, a, a + L["growS"])) if t < span["lanes"][1] else 0.0)
        k = ease(progress(t, span["line"][0], span["line"][0] + G["growS"])) if t < span["line"][1] else 0.0
        line.scale = (k, 1.0, 1.0) if k > 0 else (0.0, 0.0, 0.0)
        cam.update(t)

    everyone = [*goalies.values(), *men["light"], *men["dark"]]
    rig.bake(timing, update, [*[(p, ("location",)) for p in pucks], *[(w.obj, ("location", "rotation_euler")) for w in thrown], (line, ("scale",)),
                              *cam.targets(), *[x for m in everyone for x in m.targets()], *[x for c in (*streaks, *lanes) for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(p["a"] for p in plays), *(b for _, b in span.values())])
