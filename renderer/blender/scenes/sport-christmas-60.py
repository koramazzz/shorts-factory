"""sport-christmas-60: 60 points on Christmas Day, the most ever, in a game his team lost.

Five against five at the +Y basket. The shots are in CFG["shots"] (the same jump shot from other
spots, by the light team's star or by the dark team), on a clock in seconds from the ball leaving
the hands. Between them two pictures: the star in front of his four teammates, and the end of the
game, the dark team celebrating behind him."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease
from lib.timing import progress
from sports import basketball as bb

LIGHT, DARK = (0.55, 0.55, 0.53), (0.05, 0.055, 0.07)
CFG = {
    "gravityMs2": 9.81, "heightsM": {"light": (2.01, 1.90, 1.96, 2.06, 2.11), "dark": (2.01, 1.93, 1.98, 2.08, 2.10)},
    # every shot: whose, from where (metres from the point under the basket: x, y toward the baseline),
    # where his man stands, how high he jumps and how long the ball is in the air
    "shots": {
        "top": {"by": "light", "at": (0.7, -5.4), "guard": (0.5, -4.3), "jumpM": 0.42, "airS": 1.05},
        "left": {"by": "light", "at": (-4.3, -3.6), "guard": (-3.4, -2.9), "jumpM": 0.42, "airS": 1.05},
        "right": {"by": "light", "at": (4.4, -2.7), "guard": (3.5, -2.1), "jumpM": 0.42, "airS": 1.0},
        "free": {"by": "light", "at": (0.0, -4.32), "guard": None, "jumpM": 0.04, "airS": 0.95},
        "theirs": {"by": "dark", "at": (3.3, -4.7), "guard": (2.6, -3.8), "jumpM": 0.42, "airS": 1.1},
        "theirsToo": {"by": "dark", "at": (-3.4, -3.4), "guard": (-2.6, -2.7), "jumpM": 0.42, "airS": 1.0},
    },
    # where the other four of each team wait during a shot
    "spots": {"light": [(-5.6, -1.3), (5.7, -1.2), (2.8, -1.1), (-1.5, -7.2)], "dark": [(-4.6, -1.5), (4.8, -1.6), (1.9, -1.6), (-1.2, -6.1)]},
    # the star (first) and his teammates; the end: the star walking off, his team apart, the winners together (at, faces)
    "lineup": {"light": [((0.0, -7.6), (0, -1)), ((-1.75, -5.6), (0, -1)), ((-0.65, -5.4), (0, -1)), ((0.65, -5.4), (0, -1)), ((1.75, -5.6), (0, -1))]},
    "end": {"light": [((-1.0, -7.4), (-0.25, -1)), ((-4.4, -3.2), (-1, 0.4)), ((4.8, -3.6), (1, 0.2)), ((-5.4, -5.2), (-1, 0)), ((5.6, -5.6), (1, 0))],
            "dark": [((0.8, -3.0), (0.1, -1)), ((2.1, -3.9), (-1, -0.5)), ((-0.5, -3.9), (1, -0.5)), ((-0.1, -2.2), (0.4, -1)), ((1.8, -2.2), (-0.4, -1))]},
    "sad": {"neck": (38, 0, 0), "waist": (12, 0, 0), "shoulder_l": (-14, -34, 0), "shoulder_r": (-14, 34, 0),
            "elbow_l": (-78, 0, 40), "elbow_r": (-78, 0, -40), "fingers_l": (30, 20, 0), "fingers_r": (30, 20, 0)},
    "cheer": {"hopM": 0.16, "hopS": 0.62},
    "takes": [
        {"when": ("scene", "hook"), "play": "top"}, {"when": ("word", "but", "hook"), "play": "end"}, {"when": ("scene", "when"), "play": "top"},
        {"when": ("scene", "half"), "play": "left"}, {"when": ("word", "From the right", "half"), "play": "right"},
        {"when": ("word", "By", "half"), "play": "top"}, {"when": ("scene", "rest"), "play": "lineup"},
        {"when": ("scene", "nets"), "play": "theirs"}, {"when": ("word", "takes", "nets", -0.3), "play": "theirsToo"},
        {"when": ("scene", "sixty"), "play": "right"}, {"when": ("word", "and 22", "sixty"), "play": "free"},
        {"when": ("scene", "final"), "play": "end"}, {"when": ("scene", "close"), "play": "end"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.3},
        {"when": ("word", "Christmas", "hook"), "v": 0.45},
        {"when": ("word", "but", "hook", -0.001), "v": 1.6, "hold": True},
        {"when": ("word", "but", "hook"), "v": 0.4, "cut": True},
        {"when": ("sceneEnd", "hook"), "v": 2.4},
        {"when": ("scene", "when"), "v": -3.0, "cut": True},
        {"when": ("sceneEnd", "when"), "v": -0.9},
        {"when": ("scene", "half"), "v": -0.7, "cut": True},
        {"when": ("word", "left", "half"), "v": 1.1},
        {"when": ("word", "From the right", "half", -0.001), "v": 1.5, "hold": True},
        {"when": ("word", "From the right", "half"), "v": 0.0, "cut": True},
        {"when": ("word", "By", "half", -0.001), "v": 1.5, "hold": True},
        {"when": ("word", "By", "half"), "v": -0.4, "cut": True},
        {"when": ("word", "40", "half"), "v": 1.05},
        {"when": ("sceneEnd", "half"), "v": 1.9},
        {"when": ("scene", "rest"), "v": 0.0, "cut": True},
        {"when": ("sceneEnd", "rest"), "v": 3.0},
        {"when": ("scene", "nets"), "v": -0.6, "cut": True},
        {"when": ("word", "takes", "nets", -0.301), "v": 1.5, "hold": True},
        {"when": ("word", "takes", "nets", -0.3), "v": -0.1, "cut": True},
        {"when": ("sceneEnd", "nets"), "v": 1.6},
        {"when": ("scene", "sixty"), "v": -0.8, "cut": True},
        {"when": ("word", "baskets", "sixty"), "v": 1.0},
        {"when": ("word", "and 22", "sixty", -0.001), "v": 1.5, "hold": True},
        {"when": ("word", "and 22", "sixty"), "v": -0.7, "cut": True},
        {"when": ("word", "That", "sixty"), "v": 0.95},
        {"when": ("sceneEnd", "sixty"), "v": 2.3},
        {"when": ("scene", "final"), "v": 0.0, "cut": True},
        {"when": ("sceneEnd", "final"), "v": 2.8},
        {"when": ("scene", "close"), "v": 2.8, "cut": True},
        {"when": ("sceneEnd", "close"), "v": 8.0},
    ],
    "spinRadS": 11.0,
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.8, "radiusM": 0.028, "samples": 80},
    "fStop": 4.5,
    "camera": [
        {"when": ("scene", "hook"), "on": "top", "eye": (2.3, 3.0, 1.0), "look": (0.0, 0.2, 1.75), "fov": 46.0},
        {"when": ("word", "but", "hook", -0.001), "on": "top", "eye": (1.9, 3.2, 0.9), "look": (0.0, 0.2, 1.80), "fov": 46.0},
        {"when": ("word", "but", "hook"), "on": "floor", "eye": (-1.4, -11.2, 1.3), "look": (-0.5, -6.0, 1.35), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "floor", "eye": (-1.2, -10.5, 1.2), "look": (-0.5, -6.0, 1.35), "fov": 42.0},
        {"when": ("scene", "when"), "on": "floor", "eye": (7.2, -13.5, 5.6), "look": (0.0, -3.0, 1.5), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "when"), "on": "floor", "eye": (3.4, -12.4, 3.0), "look": (0.0, -3.0, 1.9), "fov": 44.0},
        {"when": ("scene", "half"), "on": "left", "eye": (-1.5, -4.2, 1.5), "look": (1.5, 1.8, 2.0), "fov": 48.0, "cut": True},
        {"when": ("word", "From the right", "half"), "on": "right", "eye": (0.6, -4.4, 1.6), "look": (-1.8, 1.4, 2.2), "fov": 50.0, "cut": True},
        {"when": ("word", "By", "half"), "on": "rim", "eye": (-1.5, -3.1, -1.0), "look": (0.1, -0.2, 0.05), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "half"), "on": "rim", "eye": (-1.2, -2.7, -1.2), "look": (0.1, -0.1, -0.05), "fov": 48.0},
        {"when": ("scene", "rest"), "on": "floor", "eye": (0.9, -12.4, 1.5), "look": (0.0, -6.4, 1.75), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "rest"), "on": "floor", "eye": (-0.7, -11.9, 1.4), "look": (0.0, -6.4, 1.75), "fov": 44.0},
        {"when": ("scene", "nets"), "on": "theirs", "eye": (0.9, -4.3, 1.4), "look": (-1.4, 2.0, 2.1), "fov": 48.0, "cut": True},
        {"when": ("word", "takes", "nets", -0.3), "on": "theirsToo", "eye": (-1.4, -4.0, 1.5), "look": (1.5, 1.8, 2.2), "fov": 48.0, "cut": True},
        {"when": ("scene", "sixty"), "on": "right", "eye": (-2.6, -2.8, 1.0), "look": (-0.2, 0.2, 1.60), "fov": 46.0, "cut": True},
        {"when": ("word", "19", "sixty"), "on": "right", "eye": (-2.4, -3.2, 1.2), "look": (-0.7, 0.4, 2.0), "fov": 50.0},
        {"when": ("word", "and 22", "sixty"), "on": "free", "eye": (1.9, -3.2, 1.6), "look": (-0.2, 1.4, 2.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "sixty"), "on": "free", "eye": (1.4, -2.9, 1.5), "look": (-0.1, 1.8, 2.25), "fov": 48.0},
        {"when": ("scene", "final"), "on": "floor", "eye": (2.6, -8.8, 1.2), "look": (0.8, -3.2, 1.95), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "final"), "on": "floor", "eye": (1.8, -8.4, 1.1), "look": (0.8, -3.2, 1.95), "fov": 44.0},
        {"when": ("scene", "close"), "on": "floor", "eye": (-2.6, -11.6, 1.4), "look": (-0.8, -7.0, 1.85), "fov": 40.0, "cut": True},
        {"when": ("word", "It takes", "close"), "on": "floor", "eye": (-1.9, -11.4, 1.3), "look": (-0.6, -6.6, 1.85), "fov": 40.0},
        {"when": ("sceneEnd", "close"), "on": "floor", "eye": (1.3, -9.4, 1.2), "look": (0.8, -3.2, 1.65), "fov": 42.0},
    ],
}


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


def build(timing):
    nets = bb.court("nba")
    lighting.indoor_arena()
    ball = bb.ball()
    rim, P, H = bb.basket_center(1), bb.POSES, CFG["cheer"]
    radius, g = bb.DIMENSIONS["ballDiameterM"] / 2, (0.0, 0.0, -CFG["gravityMs2"])
    teams = {side: [Figure(f"{side} {i}", h, kit, outfit=bb.OUTFIT) for i, h in enumerate(CFG["heightsM"][side])]
             for side, kit in (("light", LIGHT), ("dark", DARK))}

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    def shoot(name, tau):
        """The shot and the man guarding it (the first of each team); returns where the shooter's hands hold the ball."""
        S = CFG["shots"][name]
        shooter, guard = (teams[side][0] for side in ((S["by"], "dark" if S["by"] == "light" else "light")))
        at = floor(S["at"])
        if S["guard"]:
            man = floor(S["guard"])
            bb.guard_shot(guard, man, _toward(man, at), tau, S["jumpM"])
        else:
            side = floor((S["at"][0] + 2.2, S["at"][1] - 2.4))
            bb.stand(guard, side, _toward(side, rim), P["lane"])
        return bb.jump_shot(shooter, at, _toward(at, rim), tau, S["jumpM"])

    flights = {name: Flight(shoot(name, 0.0), rim, g, S["airS"]) for name, S in CFG["shots"].items()}
    T = CFG["trail"]
    mat = draw.glow("trail", T)
    trails = {name: draw.trail(name, f.at, f.seconds, T["samples"], T["radiusM"], mat) for name, f in flights.items()}

    def play_shot(name, tau):
        """The ball's place, and how long ago it went through the net (or None)."""
        held, f = shoot(name, tau), flights[name]
        since = tau - f.seconds
        at = held if tau < 0 else f.at(tau) if since < 0 else bb.through_net(1, since)
        for side, spots in CFG["spots"].items():
            for man, spot in zip(teams[side][1:], spots):
                here = floor(spot)
                bb.stand(man, here, _toward(here, at), P["lane"])
        return at, since if since >= 0 else None

    def picture(name, tau):
        """The two pictures between the shots: the star and his four teammates, or the end of the game."""
        for side, men in teams.items():
            places = CFG[name].get(side, [((40.0 + i, 0.0), (0, 1)) for i in range(len(men))])
            for i, (man, (spot, way)) in enumerate(zip(men, places)):
                if name == "lineup":
                    pose, lift = poses.STAND, 0.0
                elif side == "light":
                    pose, lift = CFG["sad"], 0.0
                else:
                    hop = math.sin(math.pi * ((tau + 0.17 * i) / H["hopS"] % 1.0))
                    pose, lift = poses.mix(poses.STAND, poses.CELEBRATE, 0.75 + 0.25 * hop), H["hopM"] * hop
                bb.stand(man, floor(spot), way, pose, lift)
        star, way = CFG[name]["light"][0]
        if name == "lineup":                                   # the ball at his feet
            return (*floor((star[0] + 0.42, star[1] - 0.2)), radius)
        return (*floor((2.4, -5.6)), radius)

    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, t["when"]), t["play"]) for t in CFG["takes"]]
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "rim": lambda: rim, "floor": lambda: (*floor((0.0, 0.0)), 0.0),
        **{name: (lambda S=S: (*floor(S["at"]), 0.0)) for name, S in CFG["shots"].items()}})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau = clock.at(t)
        ball.location, since = play_shot(play, tau) if play in flights else (picture(play, tau), None)
        ball.rotation_euler = (CFG["spinRadS"] * tau, 0.0, 0.3 * CFG["spinRadS"] * tau) if play in flights else (0.4, 0.2, 0.0)
        bb.swing(nets[1], since)
        for name, trail in trails.items():
            draw.reveal(trail, 0.0, progress(tau, 0.0, flights[name].seconds) if name == play else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *cam.targets(),
                              *[x for men in teams.values() for m in men for x in m.targets()],
                              *[x for c in trails.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
