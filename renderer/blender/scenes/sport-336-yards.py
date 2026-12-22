"""sport-336-yards: who caught 336 yards in one game? A quiz with three clues and a countdown.

A deep pass caught over the shoulder is the question and the second clue, each its own angle on one
play (a clock in seconds from the catch). 336 yards is drawn as lanes down the field; the injured
star kneels on the sideline; the ball leaps like the animal in the nickname; the answer turns to the
camera and the close walks the last 7 yards, the margin of the record."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Flight, ease
from lib.timing import progress
from sports import football

CFG = {
    "gravityMs2": 9.81,
    "light": None, "dark": (0.05, 0.055, 0.07), "yards": 336,
    # the play (metres from midfield; attacking +X; 0 s = the catch)
    "pass": {"from": (-30.0, 1.0), "seconds": 2.5, "windupS": 0.7, "followS": 1.0, "spinRadS": 28.0},
    "receiver": {"heightM": 1.83, "caughtAt": (12.0, -7.0), "speedMs": 8.6, "handsM": (0.42, 0.0, 1.72),
                 "reachS": 0.7, "tuckS": 0.4},
    "defender": {"behindM": 1.9, "sideM": 1.0, "heightM": 1.85},
    "clock": [
        {"when": ("scene", "hook"), "v": -0.85},
        {"when": ("word", "336", "hook"), "v": -0.1},
        {"when": ("sceneEnd", "hook"), "v": 1.0},
        {"when": ("scene", "clue2"), "v": -2.75, "cut": True},
        {"when": ("word", "15", "clue2"), "v": -2.1},
        {"when": ("word", "and", "clue2"), "v": 0.0},
        {"when": ("sceneEnd", "clue2"), "v": 2.4},
    ],
    "playScenes": ("hook", "clue2"),
    "lanes": {"scene": "size", "y": (10.5, 3.5, -3.5, -10.5), "from": ("scene", "size", 0.3), "to": ("word", "line.", "size"),
              "radiusM": 0.34, "liftM": 0.4},
    "hurt": {"scene": "clue1", "at": (3.0, -27.6), "facing": (0.45, 1.0), "mates": [(-1.6, -28.6), (5.4, -28.9)],
             "kneel": {"neck": (28, 0, 0), "waist": (32, 0, 0)}},
    "leap": {"scene": "clue3", "from": ("word", "shares", "clue3"), "hopS": 0.6, "hopM": 1.15, "highM": 0.95, "start": (-1.75, 1.5),
             "ringM": 0.42, "ringS": 0.7, "ringTubeM": 0.03},
    "star": {"at": (0.0, 0.0), "facing": (0.25, -1.0)},           # where he stands for the last clue and the answer
    "celebrate": {"from": ("word", "Flipper", "answer"), "seconds": 0.35},
    "last": {"scene": "close", "run": [{"when": ("scene", "close"), "v": -8.6}, {"when": ("word", "since", "close"), "v": 0.4},
                                       {"when": ("sceneEnd", "close"), "v": 8.0}],      # yards past the goal line
             "stripYards": 7, "liftM": 0.09, "radiusM": 0.07, "laneM": 0.0, "from": ("scene", "close", 0.1), "growS": 0.8},
    "glow": {"color": (1.0, 0.72, 0.10), "strength": 5.0, "alpha": 0.95},
    "water": {"color": (0.35, 0.75, 1.0), "strength": 4.0, "alpha": 0.9},
    "trail": {"color": (1.0, 0.85, 0.45), "strength": 5.0, "alpha": 0.85, "radiusM": 0.05, "samples": 120},
    "fStop": 6.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "receiver", "eye": (5.2, -2.6, 1.5), "look": (-0.4, 0.2, 1.62), "fov": 40.0},
        {"when": ("sceneEnd", "hook"), "on": "receiver", "eye": (4.6, 1.6, 1.3), "look": (-0.3, 0.1, 1.55), "fov": 40.0},
        {"when": ("scene", "size"), "eye": (-56.0, 2.0, 21.0), "look": (-14.0, 0.0, 0.0), "fov": 54.0, "cut": True},
        {"when": ("sceneEnd", "size"), "eye": (-54.0, -2.0, 25.0), "look": (-12.0, 0.0, 0.0), "fov": 56.0},
        {"when": ("scene", "clue1"), "on": "hurt", "eye": (2.6, 5.2, 1.0), "look": (0.0, 0.0, 0.95), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "clue1"), "on": "hurt", "eye": (1.6, 3.9, 0.9), "look": (0.0, 0.0, 0.90), "fov": 36.0},
        {"when": ("scene", "clue2"), "on": "passer", "eye": (-4.8, 1.9, 2.3), "look": (4.0, -0.6, 1.8), "fov": 40.0, "cut": True},
        {"when": ("word", "catches", "clue2"), "on": "passer", "eye": (-5.4, 2.0, 2.8), "look": (12.0, -2.4, 4.0), "fov": 42.0},
        {"when": ("word", "catches", "clue2", 0.001), "on": "receiver", "eye": (1.5, 6.2, 1.5), "look": (0.2, 0.0, 1.45), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "clue2"), "on": "receiver", "eye": (3.4, 5.0, 1.3), "look": (-0.2, 0.0, 1.10), "fov": 40.0},
        {"when": ("scene", "clue3"), "on": "star", "eye": (0.5, -9.4, 1.8), "look": (0.0, 0.0, 1.20), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "clue3"), "on": "star", "eye": (0.2, -7.8, 1.5), "look": (0.0, 0.0, 1.10), "fov": 40.0},
        {"when": ("scene", "ask"), "on": "star", "eye": (3.4, -3.2, 0.5), "look": (0.0, 0.0, 1.35), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "ask"), "on": "star", "eye": (1.7, -3.2, 0.8), "look": (0.0, 0.0, 1.72), "fov": 36.0},
        {"when": ("scene", "answer"), "on": "star", "eye": (1.1, -4.6, 1.3), "look": (0.0, 0.0, 1.15), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "answer"), "on": "star", "eye": (1.5, -5.6, 1.1), "look": (0.0, 0.0, 1.25), "fov": 40.0},
        {"when": ("scene", "close"), "on": "star", "eye": (4.6, -4.4, 1.9), "look": (0.3, 0.0, 1.15), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "star", "eye": (5.0, -2.6, 1.5), "look": (-0.2, 0.0, 1.20), "fov": 42.0},
    ],
    "hide": (0.0, 0.0, -50.0), "parked": (0.0, 70.0),         # where a man out of the shot waits: outside the bowl
}
AHEAD = (1.0, 0.0)


class Leaps:
    """The ball leaping over the turf in even arcs, a ring spreading where it goes in and out."""

    def __init__(self, start_s, count, mat):
        L = CFG["leap"]
        self.start_s, self.count = start_s, count
        around = [(math.cos(2 * math.pi * i / 48), math.sin(2 * math.pi * i / 48), 0.0) for i in range(49)]
        self.rings = [draw.tube(f"splash {i}", around, L["ringTubeM"], mat) for i in range(count + 1)]
        for i, r in enumerate(self.rings):
            r.location = (L["start"][0] + i * L["hopM"], -L["start"][1], L["ringTubeM"])

    def at(self, t):
        """The ball's place and heading at video second t, or None before and after the leaps."""
        L = CFG["leap"]
        k = (t - self.start_s) / L["hopS"]
        if not 0 <= k <= self.count:
            return None
        hop = k % 1.0
        place = (L["start"][0] + k * L["hopM"], -L["start"][1], 4 * L["highM"] * hop * (1 - hop))
        return place, (L["hopM"], 0.0, 4 * L["highM"] * (1 - 2 * hop))

    def splash(self, t):
        L = CFG["leap"]
        for i, r in enumerate(self.rings):
            k = progress(t, self.start_s + i * L["hopS"], self.start_s + i * L["hopS"] + L["ringS"])
            size = L["ringM"] * ease(k) if 0 < k < 1 else 0.0
            r.scale = (size, size, size)

    def targets(self):
        return [(r, ("scale",)) for r in self.rings]


def _lanes(mat):
    """336 yards as lanes from goal line to goal line, one after the other: (tube, share of the whole)."""
    L, x = CFG["lanes"], football.goal_line_x()
    left, out = CFG["yards"], []
    for i, y in enumerate(L["y"]):
        yards = min(100, left)
        left -= yards
        out.append((draw.tube(f"lane {i}", [(-x, y, L["liftM"]), (-x + 2 * x * yards / 100, y, L["liftM"])], L["radiusM"], mat),
                    yards / CFG["yards"]))
    return out


def build(timing):
    football.field(dome=True)
    lighting.indoor_arena(football.DOME_LIGHTS)
    R, PS, D, H, S, LA = (CFG[k] for k in ("receiver", "pass", "defender", "hurt", "star", "last"))
    star = football.Player("star", R["heightM"], CFG["light"])
    passer = football.Player("passer", 1.92, CFG["light"])
    defender = football.Player("defender", D["heightM"], CFG["dark"])
    ball = football.ball()
    gold = draw.glow("gold", CFG["glow"])

    hurt = football.Player("hurt", 1.80, CFG["light"])
    hurt.stand(H["at"], H["facing"], {**football.POSES["kneel"], **H["kneel"]})
    for i, at in enumerate(H["mates"]):
        football.Player(f"mate {i}", 1.88, CFG["light"]).stand(at, (0.0, 1.0), football.POSES["stance"])

    aim = (R["caughtAt"][0] - PS["from"][0], R["caughtAt"][1] - PS["from"][1])
    passer.throw(PS["from"], aim, 1.0)
    let_go = list(passer.held_ball()[0])
    hands = [a + b for a, b in zip((*R["caughtAt"], 0.0), R["handsM"])]
    flight = Flight(let_go, hands, (0.0, 0.0, -CFG["gravityMs2"]), PS["seconds"])
    T = CFG["trail"]
    trail = draw.trail("pass", flight.at, flight.seconds, T["samples"], T["radiusM"], draw.glow("trail", T))
    lanes = _lanes(gold)
    gx = football.goal_line_x()
    strip = draw.tube("last yards", [(gx - LA["stripYards"] * football.YD, LA["laneM"], LA["liftM"]), (gx, LA["laneM"], LA["liftM"])],
                      LA["radiusM"], gold)
    first_leap = when(timing, CFG["leap"]["from"])
    leaps = Leaps(first_leap, int((timing.scene("clue3")[1] - first_leap) / CFG["leap"]["hopS"]), draw.glow("water", CFG["water"]))

    clock, run = Track(timing, CFG["clock"]), Track(timing, LA["run"])
    lane_s = [when(timing, CFG["lanes"][k]) for k in ("from", "to")]
    cheer_s, strip_s = when(timing, CFG["celebrate"]["from"]), when(timing, LA["from"])
    spans = {sid: timing.scene(sid) for sid in timing.scenes}
    here = {"star": (0.0, 0.0, 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "receiver": lambda: here["star"], "star": lambda: here["star"], "hurt": lambda: (*H["at"], 0.0),
        "passer": lambda: (*PS["from"], 0.0)})

    def play(tau):
        """The deep pass tau seconds from the catch."""
        x, y = R["caughtAt"][0] + R["speedMs"] * tau, R["caughtAt"][1]
        here["star"] = (x, y, 0.0)
        tuck = ease(progress(tau, 0.0, R["tuckS"]))
        star.run((x, y), AHEAD, x, tucked=tuck)
        up = ease(progress(tau, -R["reachS"], -R["reachS"] / 4)) * (1 - tuck)
        if up > 0:
            body = poses.onto(football.sprint(x / football.RUN["cycleM"]), football.POSES["tuck"], tuck)
            star.stand((x, y), AHEAD, poses.onto(body, football.POSES["catch"], up))
        defender.run((x - D["behindM"], y + D["sideM"]), AHEAD, x + D["behindM"])
        since = tau + PS["seconds"]                          # seconds since the ball left his hand
        passer.throw(PS["from"], aim, 1.0 + since / (PS["windupS"] if since < 0 else PS["followS"]))
        if since < 0:
            football.point_ball(ball, *passer.held_ball())
        elif tau < 0:
            v = [a + b * since for a, b in zip(flight.v0, flight.accel)]
            football.point_ball(ball, flight.at(since), v, spin=PS["spinRadS"] * since)
        else:
            football.point_ball(ball, *star.tucked_ball())
        draw.reveal(trail, 0.0, min(1.0, since / PS["seconds"]) if 0 < since and tau < R["tuckS"] else 0.0)

    def standing(t):
        """The star alone at midfield: the ball leaps past him, then he has it, then he cheers."""
        here["star"] = (*S["at"], 0.0)
        cheer = ease(progress(t, cheer_s, cheer_s + CFG["celebrate"]["seconds"]))
        up = {j: a for j, a in poses.CELEBRATE.items() if j.endswith("_r")}
        leaping = spans["clue3"][0] <= t < spans["clue3"][1]
        body = football.POSES["stance"] if leaping else poses.onto(football.POSES["stance"], football.POSES["tuck"], 1.0)
        star.stand(S["at"], S["facing"], poses.onto(body, up, cheer))
        leap = leaps.at(t) if leaping else None
        if leap:
            football.point_ball(ball, *leap)
        elif leaping:
            ball.location = CFG["hide"]
        else:
            football.point_ball(ball, *star.tucked_ball())

    def last_yards(t):
        x = gx + run.at(t) * football.YD
        here["star"] = (x, LA["laneM"], 0.0)
        star.run((x, LA["laneM"]), AHEAD, x, tucked=1.0)
        football.point_ball(ball, *star.tucked_ball())

    def update(t):
        now = next(sid for sid, (a, b) in reversed(spans.items()) if t >= a)
        draw.reveal(trail, 0.0, 0.0)
        if now in CFG["playScenes"]:
            play(clock.at(t))
        else:
            for man in (passer, defender):
                man.stand(CFG["parked"], AHEAD, football.POSES["stance"])
            last_yards(t) if now == LA["scene"] else standing(t)
        drawn = progress(t, *lane_s) if now == CFG["lanes"]["scene"] else 0.0
        for tube, share in lanes:
            draw.reveal(tube, 0.0, min(1.0, max(0.0, drawn / share)))
            drawn -= share
        draw.reveal(strip, 0.0, ease(progress(t, strip_s, strip_s + LA["growS"])) if now == LA["scene"] else 0.0)
        leaps.splash(t)
        cam.update(t)

    tubes = [trail, strip, *(tube for tube, _ in lanes)]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *cam.targets(), *leaps.targets(),
                              *[x for p in (star, passer, defender) for x in p.targets()],
                              *[x for c in tubes for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values())])
