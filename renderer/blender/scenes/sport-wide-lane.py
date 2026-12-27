"""sport-wide-lane: the paint under the +Y basket, 6 feet wide, then 12, then 16, to move 2 tall men away.

The star (light kit) waits right beside the lane and shoots over his man; each time the lane grows he has
to start farther out (CFG["shots"]). Lane is the painted area and its lines at any width (CFG["width"], in
feet); they glow while they move."""
import bpy

from lib import draw, lighting, mesh, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease
from lib.nodes import material
from lib.timing import progress
from sports import basketball as bb

LIGHT, DARK, FT = (0.55, 0.55, 0.53), (0.05, 0.055, 0.07), 0.3048
CFG = {
    "gravityMs2": 9.81, "starM": 2.12, "guardM": 2.03, "menM": 1.93,
    # where he shoots from at each width (metres from the point under the basket: x, y toward the baseline), his man, his jump, the ball's time in the air
    "shots": {"six": {"at": (1.30, -0.55), "guard": (0.45, -0.30), "jumpM": 0.32, "airS": 0.72}, "twelve": {"at": (2.25, -0.85), "guard": (1.35, -0.60), "jumpM": 0.36, "airS": 0.85},
              "sixteen": {"at": (2.95, -1.20), "guard": (2.05, -0.90), "jumpM": 0.40, "airS": 0.95}},
    "others": [{"at": (-5.4, -1.2), "kit": LIGHT}, {"at": (-4.4, -1.5), "kit": DARK}, {"at": (-3.6, -6.4), "kit": LIGHT}, {"at": (-3.0, -5.4), "kit": DARK},
               {"at": (4.6, -6.6), "kit": LIGHT}, {"at": (3.9, -5.6), "kit": DARK}],
    "width": [                                               # feet
        {"when": ("scene", "hook"), "v": 12.0}, {"when": ("word", "moves", "hook"), "v": 12.0}, {"when": ("word", "to stop", "hook", 0.2), "v": 16.0},
        {"when": ("scene", "paint"), "v": 6.0, "cut": True}, {"when": ("word", "12", "twelve", -0.2), "v": 6.0}, {"when": ("word", "12", "twelve", 0.5), "v": 12.0},
        {"when": ("word", "16", "wilt", -0.2), "v": 12.0}, {"when": ("word", "16", "wilt", 0.5), "v": 16.0},
    ],
    "glows": [(("word", "moves", "hook"), ("scene", "paint")), (("word", "just", "paint"), ("scene", "mikan")), (("word", "12", "twelve", -0.2), ("word", "He", "twelve")),
              (("word", "16", "wilt", -0.2), ("scene", "result")), (("word", "line", "close", -0.2), ("word", "You cannot", "close"))],
    "takes": [
        {"when": ("scene", "hook"), "play": "twelve"}, {"when": ("scene", "paint"), "play": "six"}, {"when": ("scene", "twelve"), "play": "six"},
        {"when": ("word", "He", "twelve"), "play": "twelve"}, {"when": ("scene", "result"), "play": "sixteen"},
    ],
    "clock": [                                               # seconds from when the ball leaves his hands
        {"when": ("scene", "hook"), "v": -0.75}, {"when": ("word", "so the", "hook"), "v": 0.0}, {"when": ("word", "moves", "hook"), "v": 1.1, "hold": True},
        {"when": ("word", "But", "hook"), "v": -0.9, "cut": True}, {"when": ("sceneEnd", "hook"), "v": 0.35},
        {"when": ("scene", "paint"), "v": -1.6, "cut": True}, {"when": ("scene", "mikan"), "v": -1.5, "cut": True}, {"when": ("word", "1 step", "mikan"), "v": -0.75},
        {"when": ("word", "1 shot", "mikan"), "v": 0.0}, {"when": ("sceneEnd", "mikan"), "v": 1.6},
        {"when": ("scene", "twelve"), "v": -1.6, "cut": True}, {"when": ("word", "He", "twelve", -0.001), "v": -1.4, "hold": True},
        {"when": ("word", "He", "twelve"), "v": -0.8, "cut": True}, {"when": ("sceneEnd", "twelve"), "v": 0.9},
        {"when": ("scene", "wilt"), "v": -1.6, "cut": True}, {"when": ("sceneEnd", "wilt"), "v": -1.3, "hold": True},
        {"when": ("scene", "result"), "v": -1.1, "cut": True}, {"when": ("word", "with", "result"), "v": 0.0}, {"when": ("sceneEnd", "result"), "v": 1.5},
        {"when": ("scene", "close"), "v": -1.3, "cut": True}, {"when": ("word", "Follow", "close"), "v": 0.35}, {"when": ("sceneEnd", "close"), "v": 1.5},
    ],
    "paint": {"color": (0.045, 0.115, 0.25), "rough": 0.24, "coat": 0.7, "liftM": 0.0003},
    "glow": {"color": (1.0, 0.42, 0.02), "strength": 2.4, "alpha": 0.95, "widthM": 0.16, "liftM": 0.004, "fadeS": 0.2},
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.8, "radiusM": 0.028, "samples": 60},
    "spinRadS": 11.0, "fStop": 5.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "rim", "eye": (4.9, -4.6, 1.5), "look": (1.5, -0.6, 1.95), "fov": 46.0},
        {"when": ("word", "moves", "hook", -0.001), "on": "rim", "eye": (4.5, -4.4, 1.6), "look": (1.2, -0.5, 2.15), "fov": 46.0},
        {"when": ("word", "moves", "hook"), "on": "rim", "eye": (0.0, -13.4, 7.8), "look": (0.0, -2.0, 0.6), "fov": 48.0, "cut": True},
        {"when": ("word", "But", "hook", -0.001), "on": "rim", "eye": (0.0, -12.6, 7.0), "look": (0.0, -1.8, 0.7), "fov": 48.0},
        {"when": ("word", "But", "hook"), "on": "rim", "eye": (5.4, -4.2, 1.3), "look": (1.9, -0.8, 1.75), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "rim", "eye": (5.0, -4.0, 1.3), "look": (1.7, -0.7, 1.95), "fov": 46.0},
        {"when": ("scene", "paint"), "on": "rim", "eye": (0.6, -10.4, 6.6), "look": (0.0, -2.4, 0.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "paint"), "on": "rim", "eye": (0.0, -7.6, 3.4), "look": (0.0, -1.6, 0.4), "fov": 50.0},
        {"when": ("scene", "mikan"), "on": "rim", "eye": (3.6, -3.4, 1.2), "look": (0.85, -0.35, 1.45), "fov": 44.0, "cut": True},
        {"when": ("word", "1 step", "mikan"), "on": "rim", "eye": (3.3, -3.3, 1.2), "look": (0.85, -0.35, 1.65), "fov": 46.0},
        {"when": ("sceneEnd", "mikan"), "on": "rim", "eye": (3.0, -3.6, 1.1), "look": (0.55, -0.25, 2.25), "fov": 56.0},
        {"when": ("scene", "twelve"), "on": "rim", "eye": (0.0, -9.4, 5.6), "look": (0.0, -2.2, 0.1), "fov": 50.0, "cut": True},
        {"when": ("word", "He", "twelve", -0.001), "on": "rim", "eye": (0.0, -9.0, 5.0), "look": (0.0, -2.2, 0.2), "fov": 50.0},
        {"when": ("word", "He", "twelve"), "on": "rim", "eye": (5.0, -4.4, 1.4), "look": (1.5, -0.6, 1.95), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "twelve"), "on": "rim", "eye": (4.6, -4.4, 1.4), "look": (1.2, -0.5, 2.15), "fov": 50.0},
        {"when": ("scene", "wilt"), "on": "rim", "eye": (4.6, -3.0, 0.9), "look": (2.1, -0.8, 1.35), "fov": 44.0, "cut": True},
        {"when": ("word", "In 1964", "wilt", -0.001), "on": "rim", "eye": (4.4, -2.9, 0.8), "look": (2.1, -0.8, 1.60), "fov": 44.0},
        {"when": ("word", "In 1964", "wilt"), "on": "rim", "eye": (0.0, -12.6, 7.8), "look": (0.0, -2.0, 0.6), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "wilt"), "on": "rim", "eye": (0.0, -13.2, 7.6), "look": (0.0, -1.8, 0.7), "fov": 48.0},
        {"when": ("scene", "result"), "on": "rim", "eye": (5.6, -4.6, 1.3), "look": (1.8, -0.7, 1.95), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "result"), "on": "rim", "eye": (4.8, -4.8, 1.3), "look": (1.2, -0.5, 2.25), "fov": 52.0},
        {"when": ("scene", "close"), "on": "rim", "eye": (1.0, -11.6, 4.8), "look": (0.6, -1.4, 1.3), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "rim", "eye": (6.0, -3.7, 1.4), "look": (1.7, -0.8, 1.95), "fov": 48.0},
    ],
}


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


class Lane:
    """The painted lane at the +Y end: set(feet, glow) moves its two side lines apart, with the paint and
    the free-throw line between them; glow (0..1) lights the lines up."""

    def __init__(self, built_ft):
        P, G = CFG["paint"], CFG["glow"]
        base, line_y = bb.baseline_y(1), bb.free_throw_spot(1)[1]
        self.built = built_ft
        self.sides = {s: bpy.data.objects[f"lane 1 {s}"] for s in (-1, 1)}
        self.across = bpy.data.objects["free throw 1"]
        paint = material("lane paint", lambda g: g.principled(Base_Color=(*P["color"], 1), Roughness=P["rough"], Coat_Weight=P["coat"], Coat_Roughness=0.04))
        self.floor = mesh.mesh_object("painted lane", [(-0.5, line_y, P["liftM"]), (0.5, line_y, P["liftM"]), (0.5, base, P["liftM"]), (-0.5, base, P["liftM"])], [(0, 1, 2, 3)], paint)
        mat = draw.glow("lane glow", G)
        self.lights = {s: mesh.strip(f"lane light {s}", (0.0, line_y), (0.0, base), G["widthM"], G["liftM"], mat) for s in (-1, 1)}

    def set(self, feet, glow):
        half = feet * FT / 2
        for s, line in self.sides.items():
            line.location.x = s * (half - self.built * FT / 2)
            self.lights[s].location.x = s * half
            self.lights[s].scale = (glow, 1.0, 1.0) if glow > 0 else (0.0, 0.0, 0.0)
        self.across.scale.x = feet / self.built
        self.floor.scale.x = 2 * half

    def targets(self):
        return [*((o, ("location",)) for o in self.sides.values()), *((o, ("location", "scale")) for o in self.lights.values()), (self.across, ("scale",)), (self.floor, ("scale",))]


def build(timing):
    nets = bb.court("nba1962")
    lighting.indoor_arena()
    lane, ball, rim, P, T, G = Lane(bb.RULES["nba1962"]["laneWidthM"] / FT), bb.ball(), bb.basket_center(1), bb.POSES, CFG["trail"], CFG["glow"]
    star, guard = Figure("star", CFG["starM"], LIGHT, outfit=bb.OUTFIT), Figure("guard", CFG["guardM"], DARK, outfit=bb.OUTFIT)
    others = [Figure(f"other {i}", CFG["menM"] + 0.02 * i, o["kit"], outfit=bb.OUTFIT) for i, o in enumerate(CFG["others"])]

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    def shoot(name, tau):
        S = CFG["shots"][name]
        at, man = floor(S["at"]), floor(S["guard"])
        bb.guard_shot(guard, man, _toward(man, at), tau, 0.6 * S["jumpM"])
        return bb.jump_shot(star, at, _toward(at, rim), tau, S["jumpM"])

    flights = {name: Flight(shoot(name, 0.0), rim, (0.0, 0.0, -CFG["gravityMs2"]), S["airS"]) for name, S in CFG["shots"].items()}
    mat = draw.glow("trail", T)
    trails = {name: draw.trail(name, f.at, f.seconds, T["samples"], T["radiusM"], mat) for name, f in flights.items()}
    clock, width = Track(timing, CFG["clock"]), Track(timing, CFG["width"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    glows = [(when(timing, a), when(timing, b)) for a, b in CFG["glows"]]
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"rim": lambda: (*floor((0.0, 0.0)), 0.0)})

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        held, f = shoot(play, tau), flights[play]
        since = tau - f.seconds
        ball.location = held if tau < 0 else f.at(tau) if since < 0 else bb.through_net(1, since)
        ball.rotation_euler = (CFG["spinRadS"] * max(0.0, tau), 0.0, 0.3 * CFG["spinRadS"] * max(0.0, tau))
        bb.swing(nets[1], since if since >= 0 else None)
        for man, o in zip(others, CFG["others"]):
            at = floor(o["at"])
            bb.stand(man, at, _toward(at, ball.location), P["lane"])
        for name, trail in trails.items():
            draw.reveal(trail, 0.0, progress(tau, 0.0, flights[name].seconds) if name == play else 0.0)
        lane.set(width.at(t), max((ease(progress(t, a, a + G["fadeS"])) for a, b in glows if a <= t < b), default=0.0))
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *lane.targets(), *cam.targets(),
                              *[x for m in (star, guard, *others) for x in m.targets()], *[x for c in trails.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(b for _, b in glows), *(k["t"] for tr in (clock, width) for k in tr.keys if k.get("cut"))])
