"""sport-half-foot: the 63-yard field goal of 1970, kicked by a man born without toes on that foot.

The kick goes toward -X, from the 37 to posts that still stand on the goal line. One kick, on its own
clock (seconds from when the foot meets the ball), serves every shot; the kicker's right shoe ends
in a flat plate. A glowing strip measures the 63 yards on the turf and a shorter one the old 56."""
import math

from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Flight, ease
from lib.nodes import material
from lib.timing import progress
from sports import football

LIGHT, DARK = None, (0.05, 0.055, 0.07)
CFG = {
    "yards": 63, "recordYards": 56, "snapAheadYards": 8, "end": -1,      # held 63 yards out, snapped 8 yards nearer
    "kickerM": 1.88, "menM": 1.88, "ballTiltDeg": 10.0, "gravityMs2": 9.81,
    # the flat front of his shoe: how far ahead of the ankle, its size (across, thick, high) and colour
    "plate": {"aheadM": 0.196, "zM": 0.040, "size": (0.112, 0.050, 0.092), "bevelM": 0.008, "color": (0.62, 0.40, 0.10), "rough": 0.35},
    "flight": {"seconds": 4.0, "overBarM": 1.6, "beyondS": 0.5, "spinRadS": 14.0},
    "line": {"count": 7, "spacingM": 0.95, "backM": 0.55, "wingBackM": 1.3, "wingOutM": 1.0, "rushGapM": 1.05},
    "clock": [
        {"when": ("scene", "hook"), "v": -0.75},
        {"when": ("word", "kicking", "hook"), "v": 0.0},
        {"when": ("word", "So", "hook"), "v": 0.45},
        {"when": ("sceneEnd", "hook"), "v": 3.4},
        {"when": ("scene", "moment"), "v": -6.0, "cut": True},
        {"when": ("scene", "kick"), "v": -1.6, "cut": True},
        {"when": ("word", "The kick", "kick"), "v": -0.35},
        {"when": ("word", "The kick", "kick", 0.4), "v": 0.0},
        {"when": ("word", "good", "kick"), "v": 4.0},
        {"when": ("sceneEnd", "kick"), "v": 4.5},
        {"when": ("scene", "final"), "v": 6.0, "cut": True},
        {"when": ("scene", "record"), "v": 1.0, "cut": True},
        {"when": ("word", "2013", "record"), "v": 4.0},
        {"when": ("sceneEnd", "record"), "v": 4.5},
        {"when": ("scene", "loop"), "v": -1.3, "cut": True},
        {"when": ("sceneEnd", "loop"), "v": -0.75},
    ],
    "cheerScene": "final", "hop": {"m": 0.16, "s": 0.62},
    "strips": {"look": {"color": (1.0, 0.72, 0.08), "strength": 4.0, "alpha": 0.9}, "oldLook": {"color": (0.10, 0.65, 1.0), "strength": 4.0, "alpha": 0.9},
               "widthM": 0.55, "liftM": 0.02, "growS": 0.7, "asideM": 1.4,
               "new": ("word", "63", "far"), "old": ("word", "56", "far"), "to": ("scene", "shoe")},
    "trail": {"color": (1.0, 0.80, 0.30), "strength": 5.0, "alpha": 0.9, "radiusM": 0.06, "samples": 140, "fromS": 0.2},
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "kicker", "eye": (-3.5, -2.3, 0.60), "look": (-0.7, 0.05, 0.85), "fov": 44.0},
        {"when": ("word", "So", "hook", -0.001), "on": "spot", "eye": (-1.3, -2.6, 0.50), "look": (0.1, 0.0, 0.55), "fov": 42.0},
        {"when": ("word", "So", "hook"), "on": "spot", "eye": (6.5, 1.3, 1.5), "look": (-14.0, 0.0, 4.6), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "spot", "eye": (6.0, 1.2, 1.7), "look": (-34.0, 0.0, 10.0), "fov": 42.0},
        {"when": ("scene", "moment"), "on": "spot", "eye": (15.0, -4.6, 3.2), "look": (0.6, 0.0, 0.8), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "moment"), "on": "spot", "eye": (13.0, -2.6, 2.5), "look": (0.2, 0.0, 0.9), "fov": 40.0},
        {"when": ("scene", "far"), "on": "spot", "eye": (15.0, -9.0, 15.0), "look": (-26.0, 0.0, 0.0), "fov": 52.0, "cut": True},
        {"when": ("word", "The longest", "far"), "on": "spot", "eye": (7.0, -13.0, 20.0), "look": (-34.0, 0.0, 0.0), "fov": 54.0},
        {"when": ("sceneEnd", "far"), "on": "posts", "eye": (22.0, -14.0, 13.0), "look": (3.0, 0.0, 1.0), "fov": 52.0},
        {"when": ("scene", "shoe"), "on": "shoe", "eye": (-1.05, -0.75, 0.34), "look": (0.0, 0.0, 0.04), "fov": 34.0, "cut": True},
        {"when": ("word", "He runs", "shoe", -0.001), "on": "shoe", "eye": (-0.80, -0.80, 0.26), "look": (0.0, 0.0, 0.04), "fov": 34.0},
        {"when": ("word", "He runs", "shoe"), "on": "spot", "eye": (-4.4, -1.5, 0.75), "look": (2.0, 0.0, 0.85), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "shoe"), "on": "spot", "eye": (-3.4, -1.6, 0.65), "look": (1.6, 0.0, 0.85), "fov": 42.0},
        {"when": ("scene", "kick"), "on": "spot", "eye": (8.6, -3.2, 1.7), "look": (-1.0, 0.0, 1.0), "fov": 46.0, "cut": True},
        {"when": ("word", "63", "kick", -0.101), "on": "spot", "eye": (7.0, -2.4, 1.6), "look": (-5.0, 0.0, 2.4), "fov": 46.0},
        {"when": ("word", "63", "kick", -0.1), "on": "posts", "eye": (-13.0, -2.6, 1.8), "look": (3.0, 0.0, 5.2), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "kick"), "on": "posts", "eye": (-12.0, -2.2, 1.7), "look": (0.5, 0.0, 5.0), "fov": 56.0},
        {"when": ("scene", "final"), "on": "spot", "eye": (-3.6, -2.2, 0.9), "look": (3.0, 0.6, 1.25), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "final"), "on": "spot", "eye": (-3.0, -1.2, 0.8), "look": (3.0, 0.6, 1.35), "fov": 46.0},
        {"when": ("scene", "record"), "on": "spot", "eye": (20.0, -17.0, 15.0), "look": (-24.0, 0.0, 6.0), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "record"), "on": "spot", "eye": (12.0, -19.0, 14.0), "look": (-34.0, 0.0, 7.0), "fov": 58.0},
        {"when": ("scene", "loop"), "on": "kicker", "eye": (-4.6, -1.4, 0.80), "look": (-0.3, 0.05, 0.95), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "kicker", "eye": (-3.5, -2.3, 0.60), "look": (-0.7, 0.05, 0.85), "fov": 44.0},
    ],
}
KICK_WAY, RUSH_WAY = (-1.0, 0.0), (1.0, 0.0)


def _flat_shoe(man):
    """The plate that ends his right shoe, carried on that foot (built round the rest pose)."""
    P, fig = CFG["plate"], man.fig
    x, y, _ = fig.rest("ankle_r")
    mat = material("shoe plate", lambda g: g.principled(Base_Color=(*P["color"], 1), Roughness=P["rough"], Coat_Weight=0.3))
    plate = mesh.box("shoe plate", (x, y - P["aheadM"], P["zM"]), P["size"], mat)
    soft = plate.modifiers.new("soft", "BEVEL")
    soft.width, soft.segments = P["bevelM"], 3
    fig.hang(plate, "foot.R")


def _lines(snap_x):
    """The kicking team's line and its two wings (light), and the men across from them (dark)."""
    L, n = CFG["line"], CFG["line"]["count"]
    ys = [(i - (n - 1) / 2) * L["spacingM"] for i in range(n)]
    edge = (n - 1) / 2 * L["spacingM"] + L["wingOutM"]
    light = [(snap_x + L["backM"], y) for y in ys] + [(snap_x + L["wingBackM"], y) for y in (-edge, edge)]
    dark = [(snap_x + L["backM"] - L["rushGapM"], y + L["spacingM"] / 2) for y in ys]
    for name, kit, spots, way in (("blocker", LIGHT, light, KICK_WAY), ("rusher", DARK, dark, RUSH_WAY)):
        for i, xy in enumerate(spots):
            football.Player(f"{name} {i}", CFG["menM"], kit).stand(xy, way, football.POSES["block"])


def _measure(name, look, start, yards, y):
    """A strip on the turf from the spot of the hold toward the posts, growing from the spot."""
    S = CFG["strips"]
    length, w = yards * football.DIMENSIONS["yardM"], S["widthM"] / 2
    strip = mesh.mesh_object(name, [(0, -w, 0), (-length, -w, 0), (-length, w, 0), (0, w, 0)], [(0, 1, 2, 3)], draw.glow(name, look), smooth=False)
    strip.location = (start, y, S["liftM"])
    return strip


def build(timing):
    football.field(posts_on_goal_line=True)
    lighting.stadium_day(football.DAY)
    end, F, S, T = CFG["end"], CFG["flight"], CFG["strips"], CFG["trail"]
    spot = (football.yard_line_x(CFG["yards"], end), 0.0)
    posts_x, bar_z = football.goal_line_x(end), football.DIMENSIONS["crossbarTopM"]
    half, tilt = football.DIMENSIONS["ballLengthM"] / 2, math.radians(CFG["ballTiltDeg"])
    lean = Vector((math.sin(tilt), 0.0, math.cos(tilt)))                      # the held ball leans back toward the kicker
    rest = Vector((*spot, 0.0)) + lean * half
    ball = football.ball()
    football.holder(LIGHT, CFG["menM"], spot, tuple(Vector((*spot, 0.0)) + lean * 2 * half), KICK_WAY)
    _lines(football.yard_line_x(CFG["yards"] - CFG["snapAheadYards"], end))
    kicker = football.Kicker(LIGHT, spot, 0.0, CFG["kickerM"])
    _flat_shoe(kicker.man)
    flight = Flight(rest, (posts_x, 0.0, bar_z + F["overBarM"]), (0.0, 0.0, -CFG["gravityMs2"]), F["seconds"])

    def flown(tau):
        """The ball tau seconds after the kick, on past the bar along the same path."""
        s = min(max(tau, 0.0), F["seconds"] + F["beyondS"])
        return [p + v * s + 0.5 * a * s * s for p, v, a in zip(flight.start, flight.v0, flight.accel)]

    seconds = F["seconds"] + F["beyondS"]
    trail = draw.trail("kick", flown, seconds, T["samples"], T["radiusM"], draw.glow("trail", T))
    strips = {"new": _measure("63 yards", S["look"], spot[0], CFG["yards"], S["asideM"]),
              "old": _measure("56 yards", S["oldLook"], spot[0], CFG["recordYards"], -S["asideM"])}
    shown = {k: when(timing, S[k]) for k in (*strips, "to")}
    clock, cheer = Track(timing, CFG["clock"]), timing.scene(CFG["cheerScene"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"spot": lambda: (*spot, 0.0), "posts": lambda: (posts_x, 0.0, 0.0),
                                                       "kicker": lambda: (*kicker.man.fig.root.location[:2], 0.0),
                                                       "shoe": lambda: kicker.man.fig.position("ankle_r")})

    def update(t):
        tau = clock.at(t)
        if cheer[0] <= t < cheer[1]:
            kicker.man.stand((spot[0] + 1.6, 0.6), KICK_WAY, poses.CELEBRATE)
            kicker.man.fig.plant(CFG["hop"]["m"] * abs(math.sin(math.pi * (t - cheer[0]) / CFG["hop"]["s"])))
        else:
            kicker.update(tau)
        away = tau > 0
        football.point_ball(ball, flown(tau) if away else rest,
                            (math.sin(tilt + F["spinRadS"] * tau), 0.0, math.cos(tilt + F["spinRadS"] * tau)) if away else lean)
        draw.reveal(trail, T["fromS"] / seconds if tau > T["fromS"] else 0.0, min(1.0, tau / seconds) if tau > T["fromS"] else 0.0)
        for name, strip in strips.items():
            k = ease(progress(t, shown[name], shown[name] + S["growS"])) if t < shown["to"] else 0.0
            strip.scale = (k, 1.0, 1.0) if k > 0 else (0.0, 0.0, 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *[(s, ("scale",)) for s in strips.values()], *cam.targets(),
                              *kicker.man.targets(), *draw.reveal_targets(trail)],
             cuts=[*cam.cuts(), *cheer, shown["to"]])
