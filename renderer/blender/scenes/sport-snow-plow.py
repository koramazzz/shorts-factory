"""sport-snow-plow: a tractor sweeps one clean spot in the snow, and wins an NFL game.

The whole field lies under a sheet of snow with one lane left out of it. That lane is filled with
snow slabs that vanish one by one as the sweeper's brush passes, so the turf shows only where it has
been. The tractor drives across the field (along Y) to the spot of the kick, which goes toward -X."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg
from lib.snow import Snowfall, Snowfield
from lib.timing import progress
from lib.tractor import Tractor
from sports import football

LIGHT, DARK = None, (0.05, 0.055, 0.07)
CFG = {
    "yards": 33, "snapAheadYards": 7, "end": -1, "kickerM": 1.83, "menM": 1.88, "gravityMs2": 9.81,
    "lane": {"widthM": 1.75, "fromY": -30.0, "toY": 1.3},
    "drive": [                                               # where the tractor's rear axle is along the field (m)
        {"when": ("scene", "hook"), "v": -15.0}, {"when": ("sceneEnd", "hook"), "v": -6.5, "hold": True},
        {"when": ("scene", "when"), "v": -40.0, "cut": True}, {"when": ("scene", "plow"), "v": -31.5, "cut": True}, {"when": ("word", "He drives", "plow"), "v": -31.5},
        {"when": ("word", "cleans", "plow", -0.05), "v": -14.0, "hold": True}, {"when": ("word", "cleans", "plow"), "v": -9.0, "cut": True},
        {"when": ("word", "right", "plow"), "v": -1.4}, {"when": ("sceneEnd", "plow"), "v": -0.9, "hold": True},
        {"when": ("scene", "kick"), "v": -40.0, "cut": True}, {"when": ("scene", "driver"), "v": -27.0, "cut": True}, {"when": ("sceneEnd", "close"), "v": -25.4},
    ],
    # how far the lane is swept (the brush, along the field) once he has gone, or before he comes
    "swept": [{"scene": "kick", "to": 9.0}, {"scene": "driver", "to": -23.0}, {"scene": "close", "to": -23.0}],
    "line": {"count": 7, "spacingM": 0.95, "backM": 0.55, "wingBackM": 1.3, "wingOutM": 1.0, "rushGapM": 1.05}, "lineScenes": ("slip", "kick"),
    # before the snow stopped them: the last huddles standing about in it
    "waiting": {"scenes": ("hook", "when", "plow"), "light": [(1.6, 2.6), (2.5, 3.8), (1.1, 4.4), (3.1, 2.4)], "dark": [(-2.2, 3.4), (-3.2, 2.4), (-3.6, 4.0), (-2.0, 5.0)]},
    "slip": {"at": ("word", "But", "slip"), "from": (3.4, 0.0), "digHz": 1.3},
    "coach": {"at": (2.3, -28.6), "heightM": 1.80, "kit": (0.06, 0.07, 0.10), "from": ("word", "waves", "plow", -0.2), "to": ("word", "He drives", "plow", 0.6), "hz": 1.6},
    "angry": {"scene": "kick", "at": (-4.2, -4.4), "facing": (0.75, 0.65), "to": ("word", "The kick", "kick"), "heightM": 1.82, "kit": (0.05, 0.055, 0.07), "hz": 2.6},
    "clock": [{"when": ("scene", "kick"), "v": -2.2}, {"when": ("word", "The kick", "kick", 0.1), "v": -0.45}, {"when": ("word", "up", "kick"), "v": 0.35},
              {"when": ("word", "good", "kick"), "v": 1.9}, {"when": ("sceneEnd", "kick"), "v": 3.4}],
    "flight": {"seconds": 2.0, "overBarM": 1.9, "beyondS": 0.35, "spinRadS": 13.0},
    "trail": {"color": (1.0, 0.70, 0.16), "strength": 4.0, "alpha": 0.9, "radiusM": 0.05, "samples": 120, "fromS": 0.12},
    "fStop": 6.3,
    "camera": [
        {"when": ("scene", "hook"), "on": "tractor", "eye": (-3.6, 7.4, 1.5), "look": (0.1, 1.0, 0.95), "fov": 40.0},
        {"when": ("sceneEnd", "hook"), "on": "tractor", "eye": (-2.7, 5.6, 1.1), "look": (0.05, 1.0, 0.95), "fov": 40.0},
        {"when": ("scene", "when"), "on": "spot", "eye": (15.0, -11.0, 7.0), "look": (-0.8, 3.2, 0.9), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "when"), "on": "spot", "eye": (9.5, -7.5, 3.4), "look": (-0.6, 3.2, 1.1), "fov": 46.0},
        {"when": ("scene", "slip"), "on": "spot", "eye": (9.6, -1.3, 1.9), "look": (-10.0, -0.1, 2.1), "fov": 44.0, "cut": True},
        {"when": ("word", "But", "slip", -0.001), "on": "spot", "eye": (8.8, -1.1, 1.8), "look": (-10.0, -0.1, 1.9), "fov": 44.0},
        {"when": ("word", "But", "slip"), "on": "spot", "eye": (1.5, -1.9, 0.95), "look": (3.25, 0.0, 0.22), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "slip"), "on": "spot", "eye": (1.8, -1.5, 0.75), "look": (3.25, 0.0, 0.16), "fov": 34.0},
        {"when": ("scene", "plow"), "on": "bench", "eye": (3.3, 6.4, 1.5), "look": (1.35, -0.4, 1.10), "fov": 44.0, "cut": True},
        {"when": ("word", "He drives", "plow", -0.001), "on": "bench", "eye": (2.9, 5.9, 1.4), "look": (1.25, -0.4, 1.10), "fov": 44.0},
        {"when": ("word", "He drives", "plow"), "on": "tractor", "eye": (3.4, 7.4, 1.5), "look": (0.1, 0.8, 0.95), "fov": 42.0, "cut": True},
        {"when": ("word", "cleans", "plow", -0.05), "on": "tractor", "eye": (2.7, 6.0, 1.4), "look": (0.0, 1.0, 0.95), "fov": 42.0},
        {"when": ("word", "cleans", "plow"), "on": "spot", "eye": (4.6, -11.5, 7.6), "look": (0.0, -2.2, 0.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "plow"), "on": "spot", "eye": (3.4, -7.0, 5.4), "look": (0.0, 0.2, 0.2), "fov": 44.0},
        {"when": ("scene", "kick"), "on": "spot", "eye": (-7.0, -6.9, 1.6), "look": (-3.6, -3.4, 1.40), "fov": 42.0, "cut": True},
        {"when": ("word", "The kick", "kick", -0.001), "on": "spot", "eye": (-6.7, -6.5, 1.6), "look": (-3.8, -3.6, 1.45), "fov": 42.0},
        {"when": ("word", "The kick", "kick"), "on": "spot", "eye": (6.6, -2.0, 1.4), "look": (-4.0, 0.0, 1.9), "fov": 46.0, "cut": True},
        {"when": ("word", "and it", "kick", -0.001), "on": "spot", "eye": (5.8, -1.6, 1.5), "look": (-14.0, 0.0, 5.0), "fov": 44.0},
        {"when": ("word", "and it", "kick"), "on": "posts", "eye": (-9.0, -2.2, 1.7), "look": (3.0, 0.0, 5.0), "fov": 60.0, "cut": True},
        {"when": ("sceneEnd", "kick"), "on": "posts", "eye": (-8.0, -1.8, 1.7), "look": (1.0, 0.0, 4.9), "fov": 58.0},
        {"when": ("scene", "driver"), "on": "tractor", "eye": (-3.4, 3.4, 1.7), "look": (0.0, 0.35, 1.10), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "driver"), "on": "tractor", "eye": (-2.5, 2.9, 1.6), "look": (0.0, 0.20, 1.25), "fov": 38.0},
        {"when": ("scene", "close"), "on": "tractor", "eye": (2.5, 3.0, 1.5), "look": (0.0, 0.15, 1.25), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "tractor", "eye": (3.0, 4.4, 1.6), "look": (0.0, 0.4, 1.10), "fov": 40.0},
    ],
    "away": (0.0, 80.0, 0.0), "hide": (0.0, 0.0, -50.0),
}
KICK_WAY, RUSH_WAY = (-1.0, 0.0), (1.0, 0.0)


def _lines(snap_x):
    """The kicking team's line and wings (light) and the men across from them (dark), with their places."""
    L, n = CFG["line"], CFG["line"]["count"]
    ys = [(i - (n - 1) / 2) * L["spacingM"] for i in range(n)]
    edge = (n - 1) / 2 * L["spacingM"] + L["wingOutM"]
    light = [(snap_x + L["backM"], y) for y in ys] + [(snap_x + L["wingBackM"], y) for y in (-edge, edge)]
    dark = [(snap_x + L["backM"] - L["rushGapM"], y + L["spacingM"] / 2) for y in ys]
    men = []
    for name, kit, spots, way in (("blocker", LIGHT, light, KICK_WAY), ("rusher", DARK, dark, RUSH_WAY)):
        for i, xy in enumerate(spots):
            man = football.Player(f"{name} {i}", CFG["menM"], kit)
            man.stand(xy, way, football.POSES["block"])
            men.append((man.fig, man.fig.root.location.copy()))
    return men


def build(timing):
    football.field()
    lighting.overcast()
    end, F, S, K, A, T, half = CFG["end"], CFG["flight"], CFG["slip"], CFG["coach"], CFG["angry"], CFG["trail"], football.DIMENSIONS["ballLengthM"] / 2
    spot = (football.end_line_x(end) - end * CFG["yards"] * football.DIMENSIONS["yardM"], 0.0)
    bar = football.crossbar_top(end)
    L, straight = CFG["lane"], lambda y: spot[0]
    snow, fall, tractor = Snowfield(straight, L["fromY"], L["toY"], L["widthM"]), Snowfall(), Tractor(straight)
    rest = (*spot, half)
    ball = football.ball()
    holder = football.holder(LIGHT, CFG["menM"], spot, (*spot, 2 * half), KICK_WAY)
    held_at = holder.root.location.copy()
    lines = _lines(spot[0] + end * CFG["snapAheadYards"] * football.DIMENSIONS["yardM"])
    kicker = football.Kicker(LIGHT, spot, 0.0, CFG["kickerM"])
    waiting = []
    for side, kit in (("light", LIGHT), ("dark", DARK)):
        for i, (dx, y) in enumerate(CFG["waiting"][side]):
            man = football.Player(f"waiting {side} {i}", CFG["menM"], kit)
            man.stand((spot[0] + dx, y), (-dx, -y - 6.0), football.POSES["stance"])
            waiting.append((man.fig, man.fig.root.location.copy()))
    coach, angry = (Figure(name, spec["heightM"], spec["kit"]) for name, spec in (("coach", K), ("angry coach", A)))
    flight = Flight(rest, (bar[0], 0.0, bar[2] + F["overBarM"]), (0.0, 0.0, -CFG["gravityMs2"]), F["seconds"])

    def flown(tau):
        s = min(max(tau, 0.0), F["seconds"] + F["beyondS"])
        return [p + v * s + 0.5 * a * s * s for p, v, a in zip(flight.start, flight.v0, flight.accel)]

    seconds = F["seconds"] + F["beyondS"]
    trail = draw.trail("kick", flown, seconds, T["samples"], T["radiusM"], draw.glow("trail", T))
    drive, clock, spans = Track(timing, CFG["drive"]), Track(timing, CFG["clock"]), {sid: timing.scene(sid) for sid in timing.scenes}
    swept = {k["scene"]: k["to"] for k in CFG["swept"]}
    wave, calm, shout_to, slipping = (when(timing, k) for k in (K["from"], K["to"], A["to"], S["at"]))
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "spot": lambda: (*spot, 0.0), "posts": lambda: (bar[0], 0.0, 0.0), "tractor": lambda: tuple(tractor.root.location),
        "bench": lambda: (spot[0], K["at"][1], 0.0)})
    arms = lambda angle, side: {f"shoulder{side}": (angle, (1 if side == "_r" else -1) * 16, 0), f"elbow{side}": (-20, 0, 0)}

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        y = drive.at(t)
        tractor.at(y, t, sweeping=now in ("hook", "plow") and y > L["fromY"] - 1.0)
        snow.sweep(swept.get(now, -99.0) if now not in ("hook", "plow") else tractor.brush_y())
        fall.update(t, cam.focus.location)
        for fig, place in lines:
            fig.root.location = place if now in CFG["lineScenes"] and not (now == "slip" and t >= slipping) else CFG["away"]
        for fig, place in waiting:
            fig.root.location = place if now in CFG["waiting"]["scenes"] else CFG["away"]
        tau = clock.at(t)
        holder.root.location = held_at if now == "kick" else CFG["away"]
        if now == "kick":
            kicker.update(tau)
        elif now == "slip":                                  # he scrapes at the snow with his foot and finds no grass
            dig = math.sin(2 * math.pi * S["digHz"] * (t - slipping)) if t >= slipping else 0.0
            kicker.man.stand((spot[0] + S["from"][0], S["from"][1]), KICK_WAY, {**football.POSES["stance"], "waist": (20, 0, 0), "neck": (26, 0, 0), "hip_r": (-14 + 20 * dig, 0, 0), "knee_r": (14 + 8 * dig, 0, 0)})
        else:
            kicker.man.stand(CFG["away"][:2], KICK_WAY, football.POSES["stance"])
        football.point_ball(ball, flown(tau) if tau > 0 else rest, (math.sin(F["spinRadS"] * tau), 0.0, math.cos(F["spinRadS"] * tau)) if tau > 0 else (0.0, 0.0, 1.0))
        if now != "kick":
            ball.location = CFG["hide"]
        draw.reveal(trail, T["fromS"] / seconds if tau > T["fromS"] and now == "kick" else 0.0, min(1.0, tau / seconds) if tau > T["fromS"] and now == "kick" else 0.0)
        coach.place((spot[0] + K["at"][0], K["at"][1], 0.0) if now == "plow" else CFG["away"], facing_deg((-0.7, -0.25)))
        k = ease(progress(t, wave, wave + 0.3)) * (1 - ease(progress(t, calm, calm + 0.3)))
        coach.pose(poses.onto(poses.STAND, arms(-130 + 35 * math.sin(2 * math.pi * K["hz"] * t), "_r"), k))
        coach.plant()
        angry.place((spot[0] + A["at"][0], A["at"][1], 0.0) if now == A["scene"] and t < shout_to else CFG["away"], facing_deg(A["facing"]))
        shake = 22 * math.sin(2 * math.pi * A["hz"] * t)
        angry.pose({**poses.STAND, **arms(-125 + shake, "_r"), **arms(-120 - shake, "_l"), "waist": (14 + 0.3 * shake, 0, 0), "neck": (-10, 0, 0)})
        angry.plant()
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (holder.root, ("location",)), *[(f.root, ("location",)) for f, _ in (*lines, *waiting)],
                              *snow.targets(), *fall.targets(), *tractor.targets(), *cam.targets(), *kicker.man.targets(), *coach.targets(), *angry.targets(),
                              *draw.reveal_targets(trail)],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values()), *(k["t"] for k in drive.keys if k.get("cut")), slipping, shout_to])
