"""sport-goaltend: a block counts while the shot goes up; once it comes down it is a basket.

Every shot at the +Y basket is in CFG["shots"], on a clock in seconds from the moment the ball leaves
the shooter's hands. The part of its path where it may be blocked glows green, the rest red. One very
tall man blocks: he is placed so that his hand meets the ball at the shot's "touchS"."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Bounce, Flight, ease
from lib.timing import progress
from sports import basketball as bb

LIGHT, DARK = (0.55, 0.55, 0.53), (0.05, 0.055, 0.07)
CFG = {
    "gravityMs2": 9.81, "shooterM": 1.98, "blockerM": 2.08,
    # where he shoots from (metres from the point under the basket: x, y toward the baseline), how high he
    # jumps, how long the ball is in the air ("glass": first to the board, at a point given from the
    # ring); when the block meets it, which way the blocker faces, and how the ball leaves his hand (m/s)
    "shots": {
        "bad": {"at": (3.4, -4.3), "jumpM": 0.40, "airS": 1.05, "touchS": 0.92, "faces": (0.75, -0.65), "swat": (4.2, -5.2, 1.0)},
        "good": {"at": (3.4, -4.3), "jumpM": 0.40, "airS": 1.05, "touchS": 0.10, "faces": (0.62, -0.78), "swat": (3.6, -5.4, 2.0)},
        "open": {"at": (-3.6, -4.4), "jumpM": 0.40, "airS": 1.30},
        "glass": {"at": (2.7, -1.9), "jumpM": 0.40, "airS": 0.34, "glass": {"to": (0.34, 0.26, 0.50), "s": 0.45},
                  "touchS": 0.56, "faces": (0.9, -0.45), "swat": (5.0, -3.6, 0.8)},
        "tall": {"at": (-3.0, -4.0), "jumpM": 0.40, "airS": 1.00, "touchS": 0.87, "faces": (-0.62, -0.78), "swat": (-4.6, -4.6, 0.6)},
        "deep": {"at": (-4.3, -6.3), "jumpM": 0.42, "airS": 1.30, "touchS": 1.16, "faces": (-0.75, -0.65), "swat": (-3.8, -5.6, 1.0)},
    },
    # the block: he crouches, leaves the floor when gravity says he must, and swats
    "block": {"crouchS": 0.38, "swatS": 0.16, "landS": 0.35, "palmM": (0.10, 0.13)},      # past his wrist, in front of it
    "loose": {"restitution": 0.72, "grip": 0.85},
    "takes": [
        {"when": ("scene", "hook"), "play": "bad"}, {"when": ("scene", "up"), "play": "good"}, {"when": ("scene", "down"), "play": "open"},
        {"when": ("word", "Touch", "down"), "play": "bad"}, {"when": ("scene", "glass"), "play": "glass"},
        {"when": ("scene", "mikan"), "play": "tall"}, {"when": ("scene", "three"), "play": "deep"}, {"when": ("scene", "loop"), "play": "bad"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": 0.68},
        {"when": ("word", "block", "hook"), "v": 0.92},
        {"when": ("word", "cost", "hook"), "v": 1.1},
        {"when": ("sceneEnd", "hook"), "v": 1.9},
        {"when": ("scene", "up"), "v": -0.9, "cut": True},
        {"when": ("word", "block", "up"), "v": 0.10},
        {"when": ("word", "Send", "up"), "v": 0.22},
        {"when": ("sceneEnd", "up"), "v": 1.0},
        {"when": ("scene", "down"), "v": -0.1, "cut": True},
        {"when": ("word", "drop", "down"), "v": 0.66},
        {"when": ("word", "Touch", "down", -0.001), "v": 1.15, "hold": True},
        {"when": ("word", "Touch", "down"), "v": 0.45, "cut": True},
        {"when": ("word", "now", "down"), "v": 0.92},
        {"when": ("word", "counts", "down"), "v": 1.15},
        {"when": ("sceneEnd", "down"), "v": 1.9},
        {"when": ("scene", "glass"), "v": -0.6, "cut": True},
        {"when": ("word", "hit", "glass"), "v": 0.38},
        {"when": ("word", "backboard", "glass"), "v": 0.46},
        {"when": ("word", "Hands", "glass"), "v": 0.56},
        {"when": ("sceneEnd", "glass"), "v": 1.1},
        {"when": ("scene", "mikan"), "v": -1.4, "cut": True},
        {"when": ("word", "At", "mikan"), "v": -0.45},
        {"when": ("word", "knocking", "mikan"), "v": 0.87},
        {"when": ("sceneEnd", "mikan"), "v": 1.7},
        {"when": ("scene", "three"), "v": -0.4, "cut": True},
        {"when": ("word", "your block", "three"), "v": 1.16},
        {"when": ("sceneEnd", "three"), "v": 2.0},
        {"when": ("scene", "loop"), "v": -1.3, "cut": True},
        {"when": ("sceneEnd", "loop"), "v": 0.68},
    ],
    # the others, both teams, round the lane and turned to the ball
    "others": [{"at": (-5.4, -1.4), "kit": LIGHT}, {"at": (-4.3, -1.6), "kit": DARK}, {"at": (5.6, -1.2), "kit": LIGHT},
               {"at": (1.2, -6.6), "kit": LIGHT}, {"at": (0.6, -5.2), "kit": DARK}],
    "spinRadS": 11.0,
    "paths": {"up": {"color": (0.10, 0.85, 0.30), "strength": 5.0, "alpha": 0.9}, "down": {"color": (1.0, 0.06, 0.04), "strength": 6.0, "alpha": 0.9}},
    "path": {"radiusM": 0.032, "samples": 60}, "fStop": 5.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "rim", "eye": (-3.0, -3.9, -1.2), "look": (0.5, -0.5, 0.05), "fov": 46.0},
        {"when": ("sceneEnd", "hook"), "on": "rim", "eye": (-2.4, -4.3, -1.4), "look": (0.7, -0.7, -0.25), "fov": 48.0},
        {"when": ("scene", "up"), "on": "good", "eye": (3.2, 2.0, 1.1), "look": (-0.2, 0.2, 1.65), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "up"), "on": "good", "eye": (3.0, 2.6, 1.0), "look": (0.1, -0.2, 1.50), "fov": 48.0},
        {"when": ("scene", "down"), "on": "rim", "eye": (4.6, -7.6, -1.2), "look": (-1.7, -2.1, 0.0), "fov": 64.0, "cut": True},
        {"when": ("word", "Touch", "down", -0.001), "on": "rim", "eye": (4.2, -7.0, -1.1), "look": (-1.6, -2.0, 0.1), "fov": 64.0},
        {"when": ("word", "Touch", "down"), "on": "rim", "eye": (2.9, 0.9, -1.3), "look": (0.35, -0.7, 0.1), "fov": 56.0, "cut": True},
        {"when": ("sceneEnd", "down"), "on": "rim", "eye": (2.7, 1.2, -1.4), "look": (0.6, -0.9, -0.1), "fov": 58.0},
        {"when": ("scene", "glass"), "on": "rim", "eye": (-2.6, -3.2, -0.4), "look": (0.4, -0.2, 0.15), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "glass"), "on": "rim", "eye": (-2.1, -3.1, -0.3), "look": (0.5, -0.2, 0.10), "fov": 46.0},
        {"when": ("scene", "mikan"), "on": "tall", "eye": (-2.1, -4.1, 1.0), "look": (0.1, 0.0, 1.55), "fov": 42.0, "cut": True},
        {"when": ("word", "At", "mikan"), "on": "tall", "eye": (-1.7, -4.2, 0.9), "look": (0.1, 0.0, 1.75), "fov": 44.0},
        {"when": ("sceneEnd", "mikan"), "on": "tall", "eye": (-1.3, -4.4, 0.9), "look": (0.0, 0.0, 2.35), "fov": 58.0},
        {"when": ("scene", "three"), "on": "deep", "eye": (-1.6, -4.0, 1.7), "look": (1.5, 2.4, 2.1), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "three"), "on": "deep", "eye": (-0.6, -3.2, 1.9), "look": (2.2, 3.4, 2.4), "fov": 44.0},
        {"when": ("scene", "loop"), "on": "rim", "eye": (-3.6, -3.5, -1.0), "look": (0.4, -0.5, -0.45), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "rim", "eye": (-3.0, -3.9, -1.2), "look": (0.5, -0.5, 0.05), "fov": 46.0},
    ],
    "away": (0.0, 60.0),
}


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


class Shot:
    """One shot from CFG["shots"]: its flight (over the glass or straight in), and the block that ends it."""

    def __init__(self, spec, released, rim):
        self.spec, g = spec, (0.0, 0.0, -CFG["gravityMs2"])
        if "glass" in spec:
            board = [a + b for a, b in zip(rim, spec["glass"]["to"])]
            self.legs = [Flight(released, board, g, spec["glass"]["s"]), Flight(board, rim, g, spec["airS"])]
            self.turns = self.legs[0].seconds
        else:
            self.legs = [Flight(released, rim, g, spec["airS"])]
            self.turns = self.legs[0].v0[2] / CFG["gravityMs2"]               # the top of its path
        self.seconds = sum(leg.seconds for leg in self.legs)
        self.ends = spec.get("touchS", self.seconds)
        self.loose = Bounce(self.at(self.ends), spec["swat"], bb.DIMENSIONS["ballDiameterM"] / 2, **CFG["loose"]) if "touchS" in spec else None

    def at(self, tau):
        """The ball on its way to the basket, tau seconds after it left his hands."""
        for leg in self.legs[:-1]:
            if tau < leg.seconds:
                return leg.at(tau)
            tau -= leg.seconds
        return self.legs[-1].at(tau)


def build(timing):
    nets = bb.court("nba")
    lighting.indoor_arena()
    ball = bb.ball()
    rim, P, B = bb.basket_center(1), bb.POSES, CFG["block"]
    shooter = Figure("shooter", CFG["shooterM"], LIGHT, outfit=bb.OUTFIT)
    blocker = Figure("blocker", CFG["blockerM"], DARK, outfit=bb.OUTFIT)
    others = [Figure(f"other {i}", CFG["shooterM"] + 0.02 * i, o["kit"], outfit=bb.OUTFIT) for i, o in enumerate(CFG["others"])]

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    def shoot(name, tau):
        S = CFG["shots"][name]
        at = floor(S["at"])
        return bb.jump_shot(shooter, at, _toward(at, rim), tau, S["jumpM"])

    shots = {name: Shot(S, shoot(name, 0.0), rim) for name, S in CFG["shots"].items()}

    def meeting(shot):
        """Where the blocker stands and how high he jumps for his palm to meet the ball."""
        way, (past, front) = shot.spec["faces"], B["palmM"]
        bb.stand(blocker, (0.0, 0.0), way, P["block"])
        wrist, elbow = blocker.position("wrist_r"), blocker.position("elbow_r")
        n, f = math.dist(wrist, elbow), math.hypot(*way)
        palm = [w + (w - e) / n * past + d / f * front for w, e, d in zip(wrist, elbow, (*way, 0.0))]
        ball_at = shot.at(shot.spec["touchS"])
        return (ball_at[0] - palm[0], ball_at[1] - palm[1]), max(0.0, ball_at[2] - palm[2])

    meets = {name: meeting(s) for name, s in shots.items() if s.loose}
    print("jumps", {name: round(h, 2) for name, (_, h) in meets.items()}, flush=True)

    def block(name, tau):
        if name not in meets:
            bb.stand(blocker, CFG["away"], (0, 1), poses.STAND)
            return
        S, (at, high) = CFG["shots"][name], meets[name]
        since, half = tau - S["touchS"], math.sqrt(2 * high / CFG["gravityMs2"])
        pose = poses.mix(P["guard"], P["load"], ease(progress(since, -half - B["crouchS"], -half - 0.1)))
        pose = poses.mix(pose, P["block"], ease(progress(since, -half - 0.1, -0.05)))
        pose = poses.mix(pose, P["swat"], ease(progress(since, 0.0, B["swatS"])))
        pose = poses.mix(pose, P["guard"], ease(progress(since, half - 0.1, half + B["landS"])))
        bb.stand(blocker, at, S["faces"], pose, max(0.0, high - 0.5 * CFG["gravityMs2"] * since ** 2))

    mats = {part: draw.glow(f"path {part}", look) for part, look in CFG["paths"].items()}

    def path(name, part, a, b):
        return draw.trail(f"{name} {part}", lambda s: shots[name].at(a + s), b - a, CFG["path"]["samples"], CFG["path"]["radiusM"], mats[part])

    paths = {name: [(path(name, "up", 0.0, min(s.turns, s.ends)), 0.0, min(s.turns, s.ends))]
             + ([(path(name, "down", s.turns, s.ends), s.turns, s.ends)] if s.ends > s.turns else []) for name, s in shots.items()}
    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, t["when"]), t["play"]) for t in CFG["takes"]]
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "rim": lambda: rim, "tall": lambda: (*meets["tall"][0], 0.0),
        **{name: (lambda S=CFG["shots"][name]: (*floor(S["at"]), 0.0)) for name in ("good", "deep")}})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau, shot = clock.at(t), shots[play]
        held, since = shoot(play, tau), None
        block(play, tau)
        if tau < 0:
            ball.location = held
        elif tau < shot.ends:
            ball.location = shot.at(tau)
        elif shot.loose:
            ball.location = shot.loose.at(tau - shot.ends)
        else:
            since = tau - shot.ends
            ball.location = bb.through_net(1, since)
        ball.rotation_euler = (CFG["spinRadS"] * tau, 0.0, 0.3 * CFG["spinRadS"] * tau)
        bb.swing(nets[1], since)
        for name, parts in paths.items():
            for tube, a, b in parts:
                draw.reveal(tube, 0.0, progress(tau, a, b) if name == play else 0.0)
        for man, o in zip(others, CFG["others"]):
            at = floor(o["at"])
            bb.stand(man, at, _toward(at, ball.location), P["lane"])
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *cam.targets(),
                              *[x for m in (shooter, blocker, *others) for x in m.targets()],
                              *[x for parts in paths.values() for tube, _, _ in parts for x in draw.reveal_targets(tube)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
