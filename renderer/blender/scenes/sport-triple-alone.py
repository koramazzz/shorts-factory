"""sport-triple-alone: a second baseman makes all three outs on one swing.

One play on its own clock (seconds from the hit): both runners go with the pitch, the line drive comes
up the middle to the fielder near second base, he catches it, steps on the bag and tags the man coming
from first. Glowing rings mark the two men on base."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp
from lib.timing import progress
from sports import baseball

LIGHT, DARK = None, (0.05, 0.055, 0.07)
CFG = {
    "contact": (0.02, 0.50, 0.85), "pitchMs": 38.0, "windupS": 1.3, "swingS": 0.16, "gravityMs2": 9.81, "releaseShortM": 1.9,
    "menM": 1.85,
    # the fielder's play: where he waits, catches, touches second and tags (metres from second base: x toward
    # first base's side, y toward centre field), and when (s after the hit)
    "fielder": {"path": [(-9.0, (3.6, 2.6)), (-0.35, (3.0, 2.4)), (1.05, (1.3, 0.75)), (1.75, (0.15, 0.10)), (2.0, (0.10, 0.05)), (2.75, (0.70, -0.50)), (9.0, (0.75, -0.55))],
                "catchS": 1.05, "glove": (0.18, -0.42, 1.45), "low": (0.20, -0.55, 1.05), "reachS": 0.3, "tagS": 2.75, "pole": (0.6, 0.3, -0.8)},
    # the runners: the base each leaves, his lead, when he goes and how fast, and where he gives up
    "runners": [{"from": 2, "to": 3, "leadM": 3.4, "ms": 6.4, "stopM": 14.0}, {"from": 1, "to": 2, "leadM": 3.4, "ms": 7.0, "stopM": 26.0}],
    "goS": -0.75, "slowM": 4.0,
    "clock": [
        {"when": ("scene", "hook"), "v": 0.45},
        {"when": ("word", "1 man", "hook"), "v": 1.35},
        {"when": ("word", "How", "hook"), "v": 2.75},
        {"when": ("sceneEnd", "hook"), "v": 3.0},
        {"when": ("scene", "setup"), "v": -3.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "v": -2.4},
        {"when": ("scene", "go"), "v": -1.5, "cut": True},
        {"when": ("word", "hits", "go"), "v": 0.0},
        {"when": ("sceneEnd", "go"), "v": 0.55},
        {"when": ("scene", "one"), "v": 0.45, "cut": True},
        {"when": ("word", "catches", "one"), "v": 1.05},
        {"when": ("sceneEnd", "one"), "v": 1.25},
        {"when": ("scene", "two"), "v": 1.15, "cut": True},
        {"when": ("word", "steps", "two"), "v": 1.80},
        {"when": ("sceneEnd", "two"), "v": 2.05},
        {"when": ("scene", "three"), "v": 1.95, "cut": True},
        {"when": ("word", "Tag", "three"), "v": 2.75},
        {"when": ("sceneEnd", "three"), "v": 4.2},
        {"when": ("scene", "rare"), "v": 5.0, "cut": True},
        {"when": ("scene", "close"), "v": -0.2, "cut": True},
        {"when": ("word", "1 man", "close"), "v": 2.75},
        {"when": ("sceneEnd", "close"), "v": 4.4},
    ],
    "cheerFromS": 3.1, "hop": {"m": 0.14, "s": 0.62},
    "rings": {"look": {"color": (1.0, 0.72, 0.08), "strength": 5.0, "alpha": 0.95}, "radiusM": 0.12, "ringM": 1.7, "liftM": 0.10, "growS": 0.3,
              "runners": (("word", "2", "setup", 0.0), ("scene", "go"))},
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 6.0, "alpha": 0.95, "radiusM": 0.024, "samples": 90, "fromS": 0.08},
    "farBall": {"color": (1.0, 0.92, 0.6), "strength": 8.0, "alpha": 1.0, "radiusM": 0.07},
    "fStop": 8.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "fielder", "eye": (-1.5, -3.6, 1.0), "look": (0.0, 0.0, 1.20), "fov": 44.0},
        {"when": ("word", "1 man", "hook"), "on": "fielder", "eye": (-1.2, -3.0, 1.0), "look": (0.0, 0.0, 1.25), "fov": 44.0},
        {"when": ("word", "1 man", "hook", 0.001), "on": "second", "eye": (-2.9, -4.4, 1.6), "look": (0.8, -0.3, 0.9), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "second", "eye": (-2.6, -4.8, 1.4), "look": (1.3, -1.1, 1.0), "fov": 50.0},
        {"when": ("scene", "setup"), "eye": (0.0, -27.0, 42.0), "look": (0.0, 20.0, 0.0), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "eye": (0.0, -23.0, 37.0), "look": (0.0, 21.0, 0.0), "fov": 58.0},
        {"when": ("scene", "go"), "on": "from first", "eye": (-5.4, 1.4, 1.5), "look": (0.0, 0.0, 0.85), "fov": 42.0, "cut": True},
        {"when": ("word", "The batter", "go", -0.001), "on": "from first", "eye": (-4.6, -0.6, 1.2), "look": (0.0, 0.0, 0.95), "fov": 42.0},
        {"when": ("word", "The batter", "go"), "eye": (3.2, 2.4, 1.15), "look": (-0.75, 0.25, 1.35), "fov": 40.0, "cut": True},
        {"when": ("word", "hits", "go", 0.2), "eye": (2.9, 2.2, 1.10), "look": (-0.70, 0.25, 1.35), "fov": 40.0},
        {"when": ("word", "hits", "go", 0.201), "eye": (1.6, -5.2, 1.9), "look": (0.6, 16.0, 1.7), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "go"), "eye": (1.4, -4.8, 1.9), "look": (0.8, 18.0, 1.7), "fov": 40.0},
        {"when": ("scene", "one"), "on": "fielder", "eye": (-1.8, -4.4, 1.5), "look": (0.0, 0.0, 1.20), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "one"), "on": "fielder", "eye": (-1.3, -3.2, 1.4), "look": (0.0, 0.0, 1.25), "fov": 42.0},
        {"when": ("scene", "two"), "on": "second", "eye": (2.8, 4.6, 1.6), "look": (-1.4, -2.2, 0.7), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "two"), "on": "second", "eye": (2.0, 3.6, 1.2), "look": (-0.8, -1.4, 0.6), "fov": 48.0},
        {"when": ("scene", "three"), "on": "second", "eye": (-2.6, -4.8, 1.4), "look": (1.35, -1.1, 1.0), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "three"), "on": "second", "eye": (-2.2, -4.5, 1.1), "look": (1.2, -1.0, 1.15), "fov": 48.0},
        {"when": ("scene", "rare"), "on": "fielder", "eye": (-1.9, -3.4, 0.8), "look": (0.0, 0.0, 1.45), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "rare"), "on": "fielder", "eye": (-2.9, -2.4, 0.9), "look": (0.0, 0.0, 1.45), "fov": 44.0},
        {"when": ("scene", "close"), "on": "second", "eye": (-4.6, -7.4, 3.8), "look": (1.4, 0.0, 0.5), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "second", "eye": (-2.8, -5.0, 1.9), "look": (0.9, -0.6, 1.0), "fov": 44.0},
    ],
    "hide": (0.0, 0.0, -50.0),
}


class Runner:
    """A man on base who goes with the pitch: at full speed from the start, easing up where he gives up."""

    def __init__(self, spec):
        self.spec = spec
        self.fig = Figure(f"runner {spec['from']}", CFG["menM"], DARK)
        baseball.dress(self.fig, "batter")
        self.start, goal = baseball.base_at(spec["from"]), baseball.base_at(spec["to"])
        d = math.dist(self.start[:2], goal[:2])
        self.way = ((goal[0] - self.start[0]) / d, (goal[1] - self.start[1]) / d)

    def update(self, tau):
        R = self.spec
        run = R["ms"] * max(0.0, tau - CFG["goS"])
        room, slow = R["stopM"] - R["leadM"], CFG["slowM"]
        gone = run if run < room - slow else room - slow * math.exp(-(run - room + slow) / slow)
        pace = min(1.0, run / 2.0) * (1.0 if run < room - slow else math.exp(-(run - room + slow) / slow))
        at = R["leadM"] + gone
        self.fig.place((self.start[0] + self.way[0] * at, self.start[1] + self.way[1] * at, 0.0), facing_deg(self.way))
        still = baseball.POSES["lead"] if tau < 0.5 else poses.STAND
        self.fig.pose(poses.mix(still, poses.sprint(at / poses.STRIDE_M), pace))
        self.fig.plant()


class Fielder:
    """The second baseman through his whole play; the ball sits in his glove once he has caught it."""

    def __init__(self):
        self.fig = Figure("fielder", CFG["menM"], LIGHT)
        baseball.dress(self.fig, "pitcher")
        self.base = baseball.base_at(2)
        self.metres = [0.0]
        path = CFG["fielder"]["path"]
        for (_, a), (_, b) in zip(path, path[1:]):
            self.metres.append(self.metres[-1] + math.dist(a, b))

    def place(self, tau):
        """(where he is on the field, how many metres he has run, his speed) at tau."""
        path = CFG["fielder"]["path"]
        i = max([j for j, (s, _) in enumerate(path[:-1]) if s <= tau] or [0])
        (s0, a), (s1, b) = path[i], path[i + 1]
        k = progress(tau, s0, s1)
        at = (self.base[0] + lerp(a[0], b[0], k), self.base[1] + lerp(a[1], b[1], k))
        return at, lerp(self.metres[i], self.metres[i + 1], k), math.dist(a, b) / (s1 - s0)

    def update(self, tau, runner_at):
        F = CFG["fielder"]
        at, metres, speed = self.place(tau)
        caught = tau >= F["catchS"]
        aim = (0.0, 0.0) if tau < F["catchS"] + 0.15 else self.base[:2] if tau < 1.9 else runner_at
        way = (aim[0] - at[0], aim[1] - at[1])
        if tau >= F["catchS"] and math.hypot(*way) < 0.5:
            way = (runner_at[0] - at[0], runner_at[1] - at[1])
        self.fig.place((*at, 0.0), facing_deg(way))
        ready = poses.mix(baseball.POSES["lead"], poses.sprint(metres / poses.STRIDE_M), min(1.0, speed / 3.0))
        joy = ease(progress(tau, CFG["cheerFromS"], CFG["cheerFromS"] + 0.4))
        self.fig.pose(poses.mix(ready, poses.CELEBRATE, joy))
        self.fig.plant(joy * CFG["hop"]["m"] * abs(math.sin(math.pi * tau / CFG["hop"]["s"])))
        frame = self.fig.root.matrix_basis
        up = ease(progress(tau, F["catchS"] - F["reachS"], F["catchS"])) * (1 - ease(progress(tau, F["catchS"] + 0.15, F["catchS"] + 0.5)))
        tag = ease(progress(tau, F["tagS"] - F["reachS"], F["tagS"])) * (1 - joy)
        for share, hand in ((up, F["glove"]), (tag, F["low"])):
            if share > 0:
                rest = self.fig.position("wrist_l")
                want = frame @ Vector(hand)
                self.fig.reach("_l", [lerp(r, w, share) for r, w in zip(rest, want)], frame.to_3x3() @ Vector(F["pole"]))
        return self.fig.position("wrist_l") if caught else None


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lighting.stadium_day()
    pitcher = baseball.Pitcher(baseball.rubber_front()[1] - CFG["releaseShortM"], kit=LIGHT)
    batter = baseball.Batter(CFG["contact"], kit=DARK)
    at_bat = baseball.AtBat(pitcher, batter, CFG["contact"], CFG["pitchMs"], CFG["windupS"], CFG["swingS"], CFG["gravityMs2"])
    baseball.catcher()
    runners, fielder = [Runner(r) for r in CFG["runners"]], Fielder()
    ball = baseball.ball()
    F, G, T, B = CFG["fielder"], CFG["rings"], CFG["trail"], CFG["farBall"]
    second = baseball.base_at(2)
    fielder.update(F["catchS"], second[:2])
    liner = Flight(CFG["contact"], fielder.fig.position("wrist_l"), (0.0, 0.0, -CFG["gravityMs2"]), F["catchS"])
    trail = draw.trail("liner", liner.at, liner.seconds, T["samples"], T["radiusM"], draw.glow("trail", T))
    far_ball = draw.sphere("far ball", B["radiusM"], draw.glow("far ball", B))
    circle = [(G["ringM"] * math.cos(2 * math.pi * i / 48), G["ringM"] * math.sin(2 * math.pi * i / 48), G["liftM"]) for i in range(49)]
    rings = [draw.tube(f"on base {i}", circle, G["radiusM"], draw.glow("ring", G["look"])) for i in range(len(runners))]
    ring_s = [when(timing, k) for k in G["runners"]]
    clock = Track(timing, CFG["clock"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"second": lambda: (second[0], second[1], 0.0),
                                                       "from first": lambda: tuple(runners[1].fig.root.location),
                                                       "fielder": lambda: tuple(fielder.fig.root.location)})

    def update(t):
        tau = clock.at(t)
        held = at_bat.pose(tau)
        for r in runners:
            r.update(tau)
        here = tuple(runners[1].fig.root.location)[:2]
        glove = fielder.update(tau, here)
        flying = not held and not glove
        ball.location = held or glove or liner.at(tau)
        far_ball.location = liner.at(tau) if flying and tau > T["fromS"] else CFG["hide"]
        on = tau > T["fromS"] and tau < F["catchS"] + 0.3
        draw.reveal(trail, T["fromS"] / liner.seconds if on else 0.0, min(1.0, tau / liner.seconds) if on else 0.0)
        k = ease(progress(t, ring_s[0], ring_s[0] + G["growS"])) if t < ring_s[1] else 0.0
        for ring, r in zip(rings, runners):
            ring.location = tuple(r.fig.root.location)[:2] + (0.0,)
            draw.reveal(ring, 0.0, k)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location",)), (far_ball, ("location",)), *[(r, ("location",)) for r in rings], *cam.targets(),
                              *at_bat.targets(), *fielder.fig.targets(), *[x for r in runners for x in r.fig.targets()],
                              *[x for c in (trail, *rings) for x in draw.reveal_targets(c)]],
             cuts=cam.cuts())
