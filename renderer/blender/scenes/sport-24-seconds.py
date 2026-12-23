"""sport-24-seconds: why an NBA shot clock starts at 24.

Five against five at the +Y basket, with a shot clock over its backboard that only exists in the
scenes set after 1954. Before it, one man simply holds the ball. The sum is laid out on the floor:
120 basketballs, 60 a team, popping up in two blocks round the man who counted them."""
import math

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease
from lib.nodes import material
from lib.timing import progress
from sports import basketball as bb

LIGHT, DARK = (0.55, 0.55, 0.53), (0.05, 0.055, 0.07)
CFG = {
    "gravityMs2": 9.81, "heightsM": {"light": (1.98, 1.90, 1.96, 2.03, 2.08), "dark": (1.96, 1.93, 1.98, 2.04, 2.07)},
    # the shots: whose, from where (metres from the point under the basket: x, y toward the baseline), his man, his jump, the ball's time in the air
    "shots": {
        "top": {"by": "light", "at": (0.9, -5.2), "guard": (0.7, -4.1), "jumpM": 0.42, "airS": 1.05},
        "left": {"by": "light", "at": (-4.3, -3.6), "guard": (-3.4, -2.9), "jumpM": 0.42, "airS": 1.05},
        "right": {"by": "dark", "at": (4.2, -3.0), "guard": (3.3, -2.4), "jumpM": 0.42, "airS": 1.0},
    },
    "spots": {"light": [(-5.6, -1.3), (5.7, -1.2), (2.8, -1.1), (-2.2, -7.4)], "dark": [(-4.6, -1.5), (4.8, -1.6), (1.9, -1.6), (-1.7, -6.3)]},
    # 1950: the man who holds the ball, his guard standing off him, everyone waiting (from the same point; the first two are those men)
    "stall": {"light": [(0.0, -8.6), (-5.4, -4.2), (5.2, -4.6), (3.0, -1.6), (-3.2, -1.8)], "dark": [(0.35, -6.4), (-4.2, -3.6), (4.0, -3.8), (1.9, -1.8), (-2.0, -2.0)],
              "bored": {**poses.STAND, "hip_l": (-4, -6, 0), "hip_r": (-4, 6, 0), "fingers_l": (35, 20, 0), "fingers_r": (35, 20, 0)},
              "onHips": {"_l": (0.098, -0.022, 0.555), "_r": (-0.098, -0.022, 0.555)}, "elbows": {"_l": (1.0, 0.35, -0.1), "_r": (-1.0, 0.35, -0.1)},
              "swayHz": 0.22, "swayDeg": 7.0},
    "takes": [
        {"when": ("scene", "hook"), "play": "clock"}, {"when": ("word", "Why", "hook"), "play": "top"}, {"when": ("scene", "game"), "play": "stall"},
        {"when": ("scene", "count"), "play": "sum"}, {"when": ("scene", "after"), "play": "left"}, {"when": ("word", "Scoring", "after"), "play": "right"},
        {"when": ("scene", "loop"), "play": "top"}, {"when": ("word", "you", "loop"), "play": "clock"},
    ],
    "clock": [                                               # seconds from when the ball leaves the hands
        {"when": ("scene", "hook"), "v": 0.0}, {"when": ("word", "Why", "hook"), "v": -0.7, "cut": True}, {"when": ("sceneEnd", "hook"), "v": 1.9},
        {"when": ("scene", "after"), "v": -0.9, "cut": True}, {"when": ("word", "Scoring", "after", -0.001), "v": 1.5, "hold": True},
        {"when": ("word", "Scoring", "after"), "v": -0.5, "cut": True}, {"when": ("sceneEnd", "after"), "v": 1.8},
        {"when": ("scene", "loop"), "v": -0.9, "cut": True}, {"when": ("word", "sounds", "loop"), "v": 0.9}, {"when": ("word", "you", "loop"), "v": 1.6},
    ],
    "shotClock": {
        "aboveBoardM": 0.42, "boxM": (0.80, 0.16, 0.58), "digitM": 0.36, "case": (0.012, 0.012, 0.014), "red": (1.0, 0.06, 0.03), "glow": 0.9, "from": 24,
        "shown": [{"from": ("scene", "hook"), "to": ("scene", "game")}, {"from": ("word", "Divide", "math"), "to": ("sceneEnd", "loop", 1.0)}],
        "reads": [{"when": ("scene", "hook"), "v": 24.0}, {"when": ("word", "24", "hook"), "v": 24.0}, {"when": ("sceneEnd", "hook"), "v": 19.6},
                  {"when": ("word", "Divide", "math"), "v": 24.0, "cut": True}, {"when": ("scene", "after"), "v": 24.0}, {"when": ("sceneEnd", "after"), "v": 18.0},
                  {"when": ("scene", "loop"), "v": 3.99, "cut": True}, {"when": ("word", "sounds", "loop"), "v": 0.0, "hold": True},
                  {"when": ("word", "you", "loop"), "v": 24.0, "cut": True}],
    },
    "counted": {"rows": 12, "columns": 5, "stepM": 0.30, "asideM": 0.62, "firstY": -9.1, "from": ("word", "Each", "count"), "overS": 1.5, "popS": 0.18,
                "to": ("scene", "after"), "man": {"at": (0.0, -7.4), "heightM": 1.70, "suit": (0.06, 0.055, 0.05),
                                                  "pose": {**poses.STAND, "neck": (14, 0, 0), "fingers_l": (45, 20, 0), "fingers_r": (60, 30, 0)},
                                                  "hands": {"_l": (-0.055, -0.135, 0.635), "_r": (-0.012, -0.135, 0.815)}, "elbows": {"_l": (1.0, -0.2, -0.7), "_r": (-0.7, -0.3, -1.0)}}},
    "spinRadS": 11.0,
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.8, "radiusM": 0.028, "samples": 80},
    "fStop": 4.5,
    "camera": [
        {"when": ("scene", "hook"), "on": "clock", "eye": (0.30, -3.3, -0.70), "look": (0.0, 0.0, -0.10), "fov": 34.0},
        {"when": ("word", "Why", "hook", -0.001), "on": "clock", "eye": (0.20, -2.75, -0.58), "look": (0.0, 0.0, -0.06), "fov": 34.0},
        {"when": ("word", "Why", "hook"), "on": "floor", "eye": (2.4, -8.2, 1.2), "look": (0.35, -1.5, 2.75), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "floor", "eye": (1.8, -7.8, 1.2), "look": (0.25, -1.0, 3.10), "fov": 48.0},
        {"when": ("scene", "game"), "on": "floor", "eye": (-3.6, -16.2, 5.0), "look": (0.0, -5.6, 0.9), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "game"), "on": "floor", "eye": (-1.8, -15.2, 3.4), "look": (0.0, -5.8, 1.1), "fov": 42.0},
        {"when": ("scene", "stall"), "on": "floor", "eye": (-2.7, -10.4, 1.5), "look": (0.0, -8.3, 1.28), "fov": 40.0, "cut": True},
        {"when": ("word", "Minute", "stall", -0.001), "on": "floor", "eye": (-2.9, -9.4, 1.4), "look": (0.0, -8.3, 1.28), "fov": 40.0},
        {"when": ("word", "Minute", "stall"), "on": "floor", "eye": (-1.7, -5.2, 1.70), "look": (0.0, -8.6, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "stall"), "on": "floor", "eye": (-1.3, -4.9, 1.70), "look": (0.0, -8.6, 1.35), "fov": 40.0},
        {"when": ("scene", "count"), "on": "floor", "eye": (0.9, -10.6, 1.4), "look": (0.0, -7.4, 1.25), "fov": 40.0, "cut": True},
        {"when": ("word", "Each", "count"), "on": "floor", "eye": (0.6, -11.2, 2.3), "look": (0.0, -7.4, 1.0), "fov": 44.0},
        {"when": ("sceneEnd", "count"), "on": "floor", "eye": (0.2, -12.4, 5.4), "look": (0.0, -7.4, 0.2), "fov": 46.0},
        {"when": ("scene", "math"), "on": "floor", "eye": (3.6, -9.6, 1.0), "look": (-0.4, -7.2, 0.35), "fov": 46.0, "cut": True},
        {"when": ("word", "That", "math"), "on": "floor", "eye": (0.6, -10.4, 7.2), "look": (0.0, -7.4, 0.0), "fov": 48.0},
        {"when": ("word", "Divide", "math", -0.001), "on": "floor", "eye": (0.0, -9.8, 8.6), "look": (0.0, -7.4, 0.0), "fov": 48.0},
        {"when": ("word", "Divide", "math"), "on": "clock", "eye": (-0.5, -3.4, -0.9), "look": (0.0, 0.0, -0.05), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "math"), "on": "clock", "eye": (-0.2, -2.9, -0.6), "look": (0.0, 0.0, -0.05), "fov": 34.0},
        {"when": ("scene", "after"), "on": "floor", "eye": (-6.9, -7.2, 1.2), "look": (-2.5, -1.8, 2.45), "fov": 48.0, "cut": True},
        {"when": ("word", "Scoring", "after", -0.001), "on": "floor", "eye": (-6.5, -6.8, 1.2), "look": (-1.8, -1.1, 2.75), "fov": 46.0},
        {"when": ("word", "Scoring", "after"), "on": "floor", "eye": (-1.2, -3.2, 1.9), "look": (0.4, -0.2, 3.0), "fov": 52.0, "cut": True},
        {"when": ("sceneEnd", "after"), "on": "floor", "eye": (-1.0, -2.8, 1.8), "look": (0.2, -0.1, 3.0), "fov": 50.0},
        {"when": ("scene", "loop"), "on": "floor", "eye": (2.5, -7.9, 1.2), "look": (0.45, -1.7, 2.75), "fov": 50.0, "cut": True},
        {"when": ("word", "you", "loop", -0.001), "on": "floor", "eye": (1.9, -7.6, 1.2), "look": (0.30, -1.0, 3.05), "fov": 48.0},
        {"when": ("word", "you", "loop"), "on": "clock", "eye": (0.38, -3.8, -0.80), "look": (0.0, 0.0, -0.12), "fov": 34.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "clock", "eye": (0.30, -3.3, -0.70), "look": (0.0, 0.0, -0.10), "fov": 34.0},
    ],
    "away": (0.0, 0.0, -50.0), "parked": 40.0,
}


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


class ShotClock:
    """The clock over the +Y backboard; read(seconds) shows a whole number, None takes it away."""

    def __init__(self):
        C, D = CFG["shotClock"], bb.DIMENSIONS
        face = bb.baseline_y(1) - D["boardFromBaselineM"]
        self.at = (0.0, face + C["boxM"][1] / 2, D["rimTopM"] - D["boardBelowRimM"] + D["boardM"][1] + C["aboveBoardM"])
        self.case = mesh.box("shot clock", (0.0, 0.0, 0.0), C["boxM"], material("clock case", lambda g: g.principled(Base_Color=(*C["case"], 1), Roughness=0.4)))
        red = material("clock digits", lambda g: g.principled(Base_Color=(*C["red"], 1), Emission_Color=(*C["red"], 1), Emission_Strength=C["glow"]))
        front = self.at[1] - C["boxM"][1] / 2 - 0.012
        self.numbers = [draw.text(f"clock {n}", str(n), C["digitM"], (0.0, front, self.at[2]), red) for n in range(C["from"] + 1)]

    def read(self, seconds):
        self.case.location = self.at if seconds is not None else CFG["away"]
        for n, obj in enumerate(self.numbers):
            obj.scale = [float(seconds is not None and n == math.ceil(seconds - 1e-6))] * 3

    def targets(self):
        return [(self.case, ("location",)), *[(o, ("scale",)) for o in self.numbers]]


def build(timing):
    nets = bb.court("nba")
    lighting.indoor_arena()
    ball, rim, P, C, Q, K = bb.ball(), bb.basket_center(1), bb.POSES, CFG["shotClock"], CFG["stall"], CFG["counted"]
    radius, g = bb.DIMENSIONS["ballDiameterM"] / 2, (0.0, 0.0, -CFG["gravityMs2"])
    teams = {side: [Figure(f"{side} {i}", h, kit, outfit=bb.OUTFIT) for i, h in enumerate(CFG["heightsM"][side])]
             for side, kit in (("light", LIGHT), ("dark", DARK))}
    owner, shot_clock = Figure("owner", K["man"]["heightM"], K["man"]["suit"]), ShotClock()

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    counted = []
    for row in range(K["rows"]):
        for column in range(K["columns"]):
            for side in (-1, 1):
                one = mesh.link(ball.copy())
                one.location = (*floor((side * (K["asideM"] + column * K["stepM"]), K["firstY"] + row * K["stepM"])), radius)
                counted.append(one)

    def shoot(name, tau):
        S = CFG["shots"][name]
        shooter, guard = (teams[side][0] for side in (S["by"], "dark" if S["by"] == "light" else "light"))
        at, man = floor(S["at"]), floor(S["guard"])
        bb.guard_shot(guard, man, _toward(man, at), tau, S["jumpM"])
        return bb.jump_shot(shooter, at, _toward(at, rim), tau, S["jumpM"])

    flights = {name: Flight(shoot(name, 0.0), rim, g, S["airS"]) for name, S in CFG["shots"].items()}
    T = CFG["trail"]
    mat = draw.glow("trail", T)
    trails = {name: draw.trail(name, f.at, f.seconds, T["samples"], T["radiusM"], mat) for name, f in flights.items()}

    def play_shot(name, tau):
        held, f = shoot(name, tau), flights[name]
        since = tau - f.seconds
        at = held if tau < 0 else f.at(tau) if since < 0 else bb.through_net(1, since)
        for side, spots in CFG["spots"].items():
            for man, spot in zip(teams[side][1:], spots):
                here = floor(spot)
                bb.stand(man, here, _toward(here, at), P["lane"])
        return at, since if since >= 0 else None

    def stall(t):
        """1950: the ball goes nowhere."""
        holder = floor(Q["light"][0])
        for side, spots in ((s, Q[s]) for s in ("light", "dark")):
            for i, (man, spot) in enumerate(zip(teams[side], spots)):
                here, sway = floor(spot), Q["swayDeg"] * math.sin(2 * math.pi * Q["swayHz"] * t + 1.7 * i)
                pose = P["hold"] if side == "light" and i == 0 else Q["bored"]
                way = _toward(here, holder) if (side, i) != ("light", 0) else _toward(here, rim)
                bb.stand(man, here, way, {**pose, "head": (0.0, 0.0, 2 * sway), "waist": (4.0, 0.0, 0.6 * sway)})
                if pose is Q["bored"]:
                    man.hands_to(Q["onHips"], Q["elbows"])
        return bb.in_hands(teams["light"][0])

    def clear():
        for men in teams.values():
            for i, man in enumerate(men):
                bb.stand(man, (CFG["parked"] + i, 0.0), (0.0, 1.0), poses.STAND)
        return CFG["away"]

    track, reads = Track(timing, CFG["clock"]), Track(timing, C["reads"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    shown = [(when(timing, s["from"]), when(timing, s["to"])) for s in C["shown"]]
    pop, gone = when(timing, K["from"]), when(timing, K["to"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"floor": lambda: (*floor((0.0, 0.0)), 0.0), "clock": lambda: shot_clock.at})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau, since = track.at(t), None
        if play in flights:
            ball.location, since = play_shot(play, tau)
        else:
            ball.location = stall(t) if play == "stall" else clear()
        ball.rotation_euler = (CFG["spinRadS"] * tau, 0.0, 0.3 * CFG["spinRadS"] * tau) if play in flights else (0.4, 0.2, 0.0)
        bb.stand(owner, floor(K["man"]["at"]) if play == "sum" else (CFG["parked"], 3.0), (0.0, -1.0), K["man"]["pose"])
        owner.hands_to(K["man"]["hands"], K["man"]["elbows"])
        bb.swing(nets[1], since)
        shot_clock.read(reads.at(t) if any(a <= t < b for a, b in shown) else None)
        for i, one in enumerate(counted):
            a = pop + i / len(counted) * K["overS"]
            one.scale = [ease(progress(t, a, a + K["popS"])) if t < gone else 0.0] * 3
        for name, trail in trails.items():
            draw.reveal(trail, 0.0, progress(tau, 0.0, flights[name].seconds) if name == play else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *[(o, ("scale",)) for o in counted], *shot_clock.targets(),
                              *cam.targets(), *owner.targets(), *[x for men in teams.values() for m in men for x in m.targets()],
                              *[x for c in trails.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for tr in (track, reads) for k in tr.keys if k.get("cut")), *(x for s in shown for x in s), gone])
