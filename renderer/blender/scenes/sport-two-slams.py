"""sport-two-slams: who hit two grand slams in one inning? A quiz with three clues and a countdown.

One at-bat (a clock in seconds from the hit) serves every hit: seen from home plate, then from
over the infield as the loaded bases empty, then twice into the seats in left for the clues. For
the clue about his son a small figure with a bat stands beside the big one."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg
from lib.timing import progress
from sports import baseball

CFG = {
    "contact": (0.02, 0.50, 0.90), "pitchMs": 38.0, "windupS": 1.3, "swingS": 0.16, "gravityMs2": 9.81,
    "releaseShortM": 1.9,                                  # his hand lets go this far in front of the rubber
    # the two home runs: degrees to the left of dead centre, how far (m), how long in the air, where they land (z)
    "homers": [{"deg": -24.0, "m": 121.0, "seconds": 4.6, "z": 6.5}, {"deg": -15.0, "m": 124.0, "seconds": 4.9, "z": 7.5}],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.30},
        {"when": ("word", "hit", "hook"), "v": 0.0},
        {"when": ("sceneEnd", "hook"), "v": 2.3},
        {"when": ("scene", "slam"), "v": -0.9, "cut": True},
        {"when": ("word", "4", "slam"), "v": 0.0},
        {"when": ("sceneEnd", "slam"), "v": 2.2},
        {"when": ("scene", "clue1"), "v": 0.2, "cut": True},
        {"when": ("sceneEnd", "clue1"), "v": 4.6},
        {"when": ("scene", "clue2"), "v": -1.5, "cut": True},
        {"when": ("word", "both", "clue2"), "v": 0.05},
        {"when": ("sceneEnd", "clue2"), "v": 4.9},
        {"when": ("scene", "clue3"), "v": -9.0, "cut": True},
        {"when": ("scene", "answer"), "v": 0.35, "cut": True},
        {"when": ("sceneEnd", "answer"), "v": 3.0},
        {"when": ("scene", "loop"), "v": -1.1, "cut": True},
        {"when": ("sceneEnd", "loop"), "v": -0.30},
    ],
    "secondFrom": ("scene", "clue2"), "firstAgain": ("scene", "clue3"),     # which of the two flies when
    "runners": {"heightM": 1.85, "kit": None, "leadM": 2.2, "startS": 0.25, "speedMs": 5.6, "ringM": 2.4,
                "ringFrom": ("scene", "slam", 0.3), "ringTo": ("word", "4", "slam", 0.1)},
    "fielderKit": (0.05, 0.055, 0.07),
    "son": {"scene": "clue3", "heightM": 1.22, "at": (-0.55, 1.55, 0.004), "facingDeg": 105.0, "batScale": 0.66,
            "grip": {"_r": (-0.10, -0.24, 0.80), "_l": (-0.02, -0.26, 0.76)}, "batWay": (-0.30, 0.25, 1.0)},
    "ball": {"color": (1.0, 0.92, 0.6), "strength": 8.0, "alpha": 1.0, "radiusM": 0.42, "growS": 0.5},
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 6.0, "alpha": 0.95, "radiusM": 0.07, "samples": 160, "lengthS": 1.2, "fromS": 0.4},
    "ring": {"color": (1.0, 0.72, 0.10), "strength": 5.0, "alpha": 0.95, "radiusM": 0.2, "liftM": 0.2},
    "fStop": 8.0,
    "camera": [
        {"when": ("scene", "hook"), "eye": (3.3, 2.9, 1.10), "look": (-0.75, 0.25, 1.55), "fov": 38.0},
        {"when": ("word", "hit", "hook", 0.2), "eye": (2.9, 2.7, 1.05), "look": (-0.75, 0.25, 1.50), "fov": 38.0},
        {"when": ("word", "hit", "hook", 0.201), "eye": (1.5, -5.4, 1.8), "look": (-5.0, 16.0, 5.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "eye": (1.6, -5.8, 1.8), "look": (-9.0, 22.0, 8.5), "fov": 48.0},
        {"when": ("scene", "slam"), "eye": (0.0, -26.0, 40.0), "look": (0.0, 20.5, 0.0), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "slam"), "eye": (0.0, -29.0, 44.0), "look": (0.0, 20.5, 0.0), "fov": 58.0},
        {"when": ("scene", "clue1"), "eye": (9.0, -13.0, 9.0), "look": (-26.0, 60.0, 14.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "clue1"), "eye": (-10.0, 44.0, 24.0), "look": (-49.0, 111.0, 5.0), "fov": 44.0},
        {"when": ("scene", "clue2"), "eye": (1.6, 12.4, 1.35), "look": (0.0, 17.4, 1.30), "fov": 44.0, "cut": True},
        {"when": ("word", "both", "clue2"), "eye": (1.4, 11.9, 1.25), "look": (0.0, 17.2, 1.45), "fov": 44.0},
        {"when": ("sceneEnd", "clue2"), "eye": (1.6, 9.8, 1.4), "look": (-3.6, 23.0, 5.4), "fov": 50.0},
        {"when": ("scene", "clue3"), "eye": (4.3, 2.9, 1.15), "look": (-0.75, 0.85, 1.10), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "clue3"), "eye": (3.8, 2.8, 1.05), "look": (-0.75, 0.85, 1.15), "fov": 36.0},
        {"when": ("scene", "ask"), "eye": (2.6, 3.4, 0.8), "look": (-0.95, 0.2, 1.45), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "ask"), "eye": (1.3, 2.7, 1.0), "look": (-0.95, 0.2, 1.80), "fov": 40.0},
        {"when": ("scene", "answer"), "eye": (1.7, 4.2, 1.0), "look": (-0.9, 0.2, 1.35), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "answer"), "eye": (2.8, 4.0, 1.1), "look": (-0.9, 0.2, 1.40), "fov": 42.0},
        {"when": ("scene", "loop"), "eye": (3.7, 3.1, 1.15), "look": (-0.75, 0.25, 1.55), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "eye": (3.3, 2.9, 1.10), "look": (-0.75, 0.25, 1.55), "fov": 38.0},
    ],
    "hide": (0.0, 0.0, -50.0),
}
NEXT = {1: 2, 2: 3, 3: 0}                                 # the base each runner heads for (0: home)


def _homer(spec):
    a = math.radians(spec["deg"])
    end = (spec["m"] * math.sin(a), spec["m"] * math.cos(a), spec["z"])
    return Flight(CFG["contact"], end, (0.0, 0.0, -CFG["gravityMs2"]), spec["seconds"])


class Runner:
    """A man on base: he takes his lead and goes at the hit, on past the next base's line."""

    def __init__(self, base):
        R = CFG["runners"]
        self.fig = Figure(f"runner {base}", R["heightM"], R["kit"])
        baseball.dress(self.fig, "batter")
        self.start = baseball.base_at(base)
        x, y = baseball.base_at(NEXT[base]) if NEXT[base] else (0.0, 0.0)
        d = math.dist(self.start, (x, y))
        self.way = ((x - self.start[0]) / d, (y - self.start[1]) / d)

    def update(self, tau):
        R = CFG["runners"]
        gone = R["leadM"] + R["speedMs"] * max(0.0, tau - R["startS"])
        xy = (self.start[0] + self.way[0] * gone, self.start[1] + self.way[1] * gone)
        going = min(1.0, max(0.0, tau - R["startS"]) * R["speedMs"] / 2.0)
        self.fig.place((*xy, 0.0), facing_deg(self.way))
        self.fig.pose(poses.mix(baseball.POSES["lead"], poses.sprint(gone / poses.STRIDE_M), going))
        self.fig.plant()


def _son():
    """The small figure beside him, a bat on his shoulder."""
    S = CFG["son"]
    son = Figure("son", S["heightM"], None, location=S["at"], facing_deg=S["facingDeg"])
    baseball.dress(son, "batter")
    son.pose({**poses.STAND, "fingers_l": (75, 45, 0), "fingers_r": (75, 45, 0)})
    son.plant(S["at"][2])
    bat = baseball.bat(son.mats["accent"])
    bat.scale = [S["batScale"]] * 3
    frame = son.root.matrix_basis
    for side, hand in S["grip"].items():
        son.reach(side, frame @ Vector(hand), frame.to_3x3() @ Vector((0.4 if side == "_l" else -0.8, 0.2, -1.0)))
    bat.location = frame @ Vector(S["grip"]["_l"])
    way = frame.to_3x3() @ Vector(S["batWay"])
    bat.rotation_euler = Vector((0.0, 0.0, 1.0)).rotation_difference(way).to_euler()
    return [(part, part.location.copy()) for part in (son.root, bat)]


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lighting.stadium_day()
    pitcher = baseball.Pitcher(baseball.rubber_front()[1] - CFG["releaseShortM"], kit=CFG["fielderKit"])
    batter = baseball.Batter(CFG["contact"])
    at_bat = baseball.AtBat(pitcher, batter, CFG["contact"], CFG["pitchMs"], CFG["windupS"], CFG["swingS"], CFG["gravityMs2"])
    baseball.catcher()
    runners = [Runner(b) for b in NEXT]
    family = _son()
    ball = baseball.ball()
    B, T, G, R = CFG["ball"], CFG["trail"], CFG["ring"], CFG["runners"]
    far_ball = draw.sphere("far ball", B["radiusM"], draw.glow("far ball", B))
    homers = [_homer(h) for h in CFG["homers"]]
    trail_mat, ring_mat = draw.glow("trail", T), draw.glow("ring", G)
    trails = [draw.trail(f"homer {i}", h.at, h.seconds, T["samples"], T["radiusM"], trail_mat) for i, h in enumerate(homers)]
    around = [(math.cos(2 * math.pi * i / 48), math.sin(2 * math.pi * i / 48)) for i in range(49)]
    rings = [draw.tube(f"on base {b}", [(baseball.base_at(b)[0] + R["ringM"] * x, baseball.base_at(b)[1] + R["ringM"] * y, G["liftM"])
                                        for x, y in around], G["radiusM"], ring_mat) for b in NEXT]

    clock = Track(timing, CFG["clock"])
    second, again = when(timing, CFG["secondFrom"]), when(timing, CFG["firstAgain"])
    ring_s = [when(timing, R[k]) for k in ("ringFrom", "ringTo")]
    son_s = timing.scene(CFG["son"]["scene"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"])

    def update(t):
        tau = clock.at(t)
        which = int(second <= t < again)
        flight = homers[which]
        held = at_bat.pose(tau)
        ball.location = held or flight.at(tau)
        far_ball.location = CFG["hide"] if held else flight.at(tau)
        far_ball.scale = [ease(progress(tau, 0.0, B["growS"]))] * 3
        for i, trail in enumerate(trails):
            on = i == which and tau > 0
            draw.reveal(trail, max(T["fromS"], tau - T["lengthS"]) / flight.seconds if on else 0.0, min(1.0, tau / flight.seconds) if on else 0.0)
        for r in runners:
            r.update(tau)
        k = ease(progress(t, ring_s[0], ring_s[0] + 0.4)) if t < ring_s[1] else 0.0
        for ring in rings:
            draw.reveal(ring, 0.0, k)
        for part, place in family:
            part.location = place if son_s[0] <= t < son_s[1] else CFG["hide"]
        cam.update(t)

    curves = [*trails, *rings]
    rig.bake(timing, update, [(ball, ("location",)), (far_ball, ("location", "scale")), *cam.targets(), *at_bat.targets(),
                              *[x for r in runners for x in r.fig.targets()], *[(part, ("location",)) for part, _ in family],
                              *[x for c in curves for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), second, again, *son_s])
