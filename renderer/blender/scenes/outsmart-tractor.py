"""outsmart-tractor: the 1982 snow game for the long video "6 Times Someone Outsmarted an Entire League"
(horizontal picture).

The field lies under snow with one lane left out of it. The lane follows the 25-yard line in from the
sideline and bends to the spot of the kick; its snow vanishes as the sweeper's brush passes. The kick
goes toward -X. The men stand in groups (CFG "groups"), each group in the scenes that need it."""
import math
from functools import lru_cache

from lib import draw, gear, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp
from lib.snow import Snowfall, Snowfield
from lib.statue import Statue
from lib.timing import progress
from lib.tractor import LOOK as SWEEPER, Tractor
from sports import football

LIGHT = None
KITS = {"light": LIGHT, "dark": (0.05, 0.055, 0.07)}
POSES = {"block": football.POSES["block"], "cold": football.POSES["stance"], "cheer": poses.CELEBRATE}
CAP = SWEEPER["cap"]                    # the coach wears the driver's kind of cap: its brim shows where he looks
ELBOWS = {"_l": (1.0, 0.1, -0.4), "_r": (-1.0, 0.1, -0.4)}
CFG = {
    "yards": 33, "lineYards": 25, "snapAheadYards": 7, "end": -1, "kickerM": 1.83, "menM": 1.88, "gravityMs2": 9.81,
    "lane": {"widthM": 1.75, "fromY": -30.0, "toY": 1.3, "bend": (-9.5, -3.0)},
    "drive": [                                               # where the tractor's rear axle is along the field (m)
        {"when": ("scene", "hook"), "v": -21.0}, {"when": ("word", "In 1982", "hook"), "v": -21.0}, {"when": ("sceneEnd", "hook"), "v": -14.5, "hold": True},
        {"when": ("scene", "day"), "v": -32.5, "cut": True}, {"when": ("word", "clear", "sweeper"), "v": -24.0, "cut": True},
        {"when": ("sceneEnd", "sweeper"), "v": -14.5, "hold": True}, {"when": ("scene", "wave"), "v": -32.5, "cut": True},
        {"when": ("scene", "turn"), "v": -32.5}, {"when": ("word", "Then", "turn", -0.05), "v": -19.0, "hold": True},
        {"when": ("word", "Then", "turn"), "v": -14.0, "cut": True}, {"when": ("word", "enough", "turn", -0.05), "v": -5.0, "hold": True},
        {"when": ("word", "enough", "turn"), "v": -4.8, "cut": True}, {"when": ("sceneEnd", "turn"), "v": -0.9, "hold": True},
        {"when": ("scene", "kick"), "v": -60.0, "cut": True},
    ],
    # scenes where the brush sweeps the lane as it drives; in the others the lane is clean up to "swept"
    "sweeping": ("hook", "sweeper", "turn"), "swept": {"kick": 9.0},
    # the men: where each stands from the spot of the kick (m), the way he faces, his pose; a group is there in its scenes only
    "groups": [
        {"scenes": ("range", "kick"), "kit": "light", "pose": "block", "facing": (-1.0, 0.0), "line": {"count": 7, "spacingM": 0.95, "backM": 0.55, "shift": 0.0}},
        {"scenes": ("range", "kick"), "kit": "light", "pose": "block", "facing": (-1.0, 0.0), "line": {"count": 2, "spacingM": 7.7, "backM": 1.3, "shift": 0.0}},
        {"scenes": ("range", "kick"), "kit": "dark", "pose": "block", "facing": (1.0, 0.0), "line": {"count": 7, "spacingM": 0.95, "backM": -0.5, "shift": 0.475}},
        {"scenes": ("hook", "day"), "kit": "light", "pose": "cold", "facing": (-1.0, 0.2), "at": [(2.4, 2.2), (3.6, 3.6), (4.6, 0.9), (2.6, 5.0), (5.6, 3.0), (4.4, 5.8)]},
        {"scenes": ("hook", "day"), "kit": "dark", "pose": "cold", "facing": (1.0, 0.1), "at": [(-3.4, 1.4), (-4.6, 3.2), (-3.2, 4.4), (-5.6, 1.6), (-4.4, 5.6), (-6.4, 4.2)]},
        {"scenes": ("sweeper", "wave"), "kit": "light", "pose": "cold", "facing": (0.0, 1.0), "at": [(-2.6, -28.6), (-3.9, -29.3), (-5.6, -28.7), (7.6, -29.2), (9.2, -28.5), (10.8, -29.3)]},
        {"scenes": ("turn",), "kit": "light", "pose": "cold", "facing": (-0.7, -0.8), "at": [(5.2, 2.6), (6.4, 3.6), (5.0, 4.6), (7.4, 2.2), (6.6, 5.4), (8.2, 4.2)]},
        {"scenes": ("turn",), "kit": "dark", "pose": "cold", "facing": (0.7, -0.7), "at": [(-4.6, 2.2), (-5.8, 3.4), (-4.2, 4.2), (-7.0, 2.0), (-5.6, 5.2), (-7.6, 3.8)]},
    ],
    "cheer": {"scene": "kick", "from": ("word", "3", "kick", -0.02), "at": [(1.9, -1.5), (2.9, 1.3), (0.7, 1.9), (3.6, -0.5), (0.4, -2.3)], "to": (1.8, 0.0), "jumpM": 0.28, "hz": 1.35},
    # what the cold men do with their arms, in turn (hands: fractions of height)
    "cold": [{"_l": (-0.074, -0.131, 0.665), "_r": (0.080, -0.153, 0.636)}, {"_l": (0.098, -0.022, 0.555), "_r": (-0.098, -0.022, 0.555)}, None],
    "sway": {"leanDeg": 1.6, "turnDeg": 3.0, "hz": 0.23, "apart": 0.37},
    "kickerStands": {"at": (3.4, 0.0), "digHz": 1.3, "from": ("word", "Here", "range")},
    "coach": {"at": (4.6, -27.6), "facing": (0.0, 1.0), "heightM": 1.80, "kit": (0.06, 0.07, 0.10), "scenes": ("wave",), "hz": 1.6,
              "looks": [{"when": ("scene", "wave"), "v": 0.0}, {"when": ("word", "looks", "wave"), "v": 0.0}, {"when": ("word", "sweeper", "wave"), "v": 1.0},
                        {"when": ("word", "Then", "wave"), "v": 1.0}, {"when": ("word", "spot", "wave"), "v": 0.09}, {"when": ("word", "And", "wave"), "v": 0.09}, {"when": ("word", "waves", "wave"), "v": 0.8}],
              "turnDeg": 115.0, "turns": {"root": 0.5, "waist": 0.15, "neck": 0.2, "head": 0.15}, "waves": ("word", "waves", "wave", -0.25)},
    "clock": [{"when": ("scene", "kick"), "v": -2.6}, {"when": ("word", "The kick", "kick"), "v": -0.4}, {"when": ("word", "up", "kick"), "v": 0.2},
              {"when": ("word", "good", "kick"), "v": 1.75}, {"when": ("word", "3", "kick"), "v": 2.7}],
    "flight": {"seconds": 2.0, "overBarM": 1.9, "beyondS": 0.35, "spinRadS": 13.0},
    "trail": {"color": (1.0, 0.70, 0.16), "strength": 4.0, "alpha": 0.9, "radiusM": 0.05, "samples": 120, "fromS": 0.12},
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "spot", "eye": (10.5, -12.5, 3.4), "look": (-0.6, 3.2, 1.1), "fov": 28.0},
        {"when": ("word", "and never", "hook", -0.001), "on": "spot", "eye": (8.6, -10.0, 2.5), "look": (-0.4, 3.2, 1.1), "fov": 28.0},
        {"when": ("word", "and never", "hook"), "on": "spot", "eye": (-0.4, -7.5, 0.55), "look": (-0.4, 4.0, 1.15), "fov": 26.0, "cut": True},
        {"when": ("word", "In 1982", "hook", -0.001), "on": "spot", "eye": (0.2, -6.3, 0.55), "look": (-0.2, 4.0, 1.15), "fov": 26.0},
        {"when": ("word", "In 1982", "hook"), "on": "tractor", "eye": (-4.0, 9.2, 0.95), "look": (0.0, 1.0, 0.95), "fov": 26.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "tractor", "eye": (-2.6, 6.2, 0.85), "look": (0.1, 1.0, 0.90), "fov": 26.0},
        {"when": ("scene", "day"), "on": "posts", "eye": (-13.0, -9.5, 7.5), "look": (12.0, 1.5, 2.2), "fov": 38.0, "cut": True},
        {"when": ("word", "0", "day", -0.001), "on": "posts", "eye": (-9.0, -6.0, 3.6), "look": (12.0, 1.5, 2.6), "fov": 38.0},
        {"when": ("word", "0", "day"), "on": "spot", "eye": (-9.5, -6.0, 1.7), "look": (0.0, 2.6, 1.0), "fov": 24.0, "cut": True},
        {"when": ("sceneEnd", "day"), "on": "spot", "eye": (-8.4, -6.8, 1.6), "look": (0.4, 2.6, 1.0), "fov": 24.0},
        {"when": ("scene", "range"), "on": "spot", "eye": (10.8, -1.5, 1.9), "look": (-10.0, 0.0, 2.7), "fov": 27.0, "cut": True},
        {"when": ("word", "Here", "range", -0.001), "on": "spot", "eye": (9.0, -1.2, 1.8), "look": (-10.0, 0.0, 2.6), "fov": 27.0},
        {"when": ("word", "Here", "range"), "on": "spot", "eye": (1.2, -2.3, 0.55), "look": (3.3, 0.0, 0.34), "fov": 24.0, "cut": True},
        {"when": ("sceneEnd", "range"), "on": "spot", "eye": (1.5, -2.0, 0.45), "look": (3.3, 0.0, 0.30), "fov": 23.0},
        {"when": ("scene", "sweeper"), "on": "tractor", "eye": (5.2, 9.0, 1.5), "look": (0.6, 0.4, 0.95), "fov": 27.0, "cut": True},
        {"when": ("word", "clear", "sweeper", -0.001), "on": "tractor", "eye": (4.0, 7.2, 1.35), "look": (0.4, 0.6, 0.90), "fov": 27.0},
        {"when": ("word", "clear", "sweeper"), "on": "tractor", "eye": (2.9, -4.6, 3.0), "look": (0.0, 1.4, 0.2), "fov": 32.0, "cut": True},
        {"when": ("word", "That", "sweeper", -0.001), "on": "tractor", "eye": (2.3, -4.0, 2.5), "look": (0.0, 1.4, 0.2), "fov": 32.0},
        {"when": ("word", "That", "sweeper"), "on": "tractor", "eye": (-3.6, 5.0, 0.75), "look": (0.1, 1.3, 0.70), "fov": 27.0, "cut": True},
        {"when": ("sceneEnd", "sweeper"), "on": "tractor", "eye": (-3.3, 5.6, 0.80), "look": (0.1, 1.3, 0.75), "fov": 27.0},
        {"when": ("scene", "wave"), "on": "coach", "eye": (1.6, 4.4, 1.65), "look": (-0.5, 0.0, 1.38), "fov": 22.0, "cut": True},
        {"when": ("word", "And he", "wave", -0.001), "on": "coach", "eye": (1.3, 3.8, 1.62), "look": (-0.35, 0.0, 1.42), "fov": 22.0},
        {"when": ("word", "And he", "wave"), "on": "coach", "eye": (1.4, 7.0, 1.6), "look": (-1.1, -1.5, 1.15), "fov": 26.0, "cut": True},
        {"when": ("sceneEnd", "wave"), "on": "coach", "eye": (1.0, 6.4, 1.55), "look": (-1.1, -1.5, 1.15), "fov": 26.0},
        {"when": ("scene", "turn"), "on": "tractor", "eye": (4.6, 7.2, 1.3), "look": (0.2, 0.9, 0.85), "fov": 27.0, "cut": True},
        {"when": ("word", "Then", "turn", -0.001), "on": "tractor", "eye": (4.4, 4.2, 1.2), "look": (0.0, 1.0, 0.85), "fov": 27.0},
        {"when": ("word", "Then", "turn"), "on": "spot", "eye": (8.5, -17.0, 9.0), "look": (1.2, -8.2, 0.0), "fov": 34.0, "cut": True},
        {"when": ("word", "enough", "turn", -0.001), "on": "spot", "eye": (7.0, -14.5, 8.0), "look": (0.4, -3.2, 0.0), "fov": 32.0},
        {"when": ("word", "enough", "turn"), "on": "spot", "eye": (-2.8, 5.6, 0.9), "look": (0.0, -0.6, 0.55), "fov": 28.0, "cut": True},
        {"when": ("sceneEnd", "turn"), "on": "spot", "eye": (-2.6, 5.2, 1.0), "look": (0.0, 0.3, 0.45), "fov": 28.0},
        {"when": ("scene", "kick"), "on": "spot", "eye": (4.2, -6.4, 0.75), "look": (0.4, 0.0, 1.0), "fov": 25.0, "cut": True},
        {"when": ("word", "up", "kick"), "on": "spot", "eye": (3.9, -5.8, 0.75), "look": (0.1, 0.0, 1.05), "fov": 25.0},
        {"when": ("word", "And", "kick", -0.001), "on": "spot", "eye": (3.9, -5.7, 0.8), "look": (-4.5, 0.0, 2.6), "fov": 28.0},
        {"when": ("word", "And", "kick"), "on": "posts", "eye": (-10.5, -4.2, 1.7), "look": (3.0, 0.0, 5.3), "fov": 42.0, "cut": True},
        {"when": ("word", "3", "kick", -0.021), "on": "posts", "eye": (-9.6, -3.8, 1.7), "look": (2.0, 0.0, 5.3), "fov": 42.0},
        {"when": ("word", "3", "kick", -0.02), "on": "spot", "eye": (-4.8, -5.4, 1.2), "look": (1.6, 0.0, 1.15), "fov": 27.0, "cut": True},
        {"when": ("word", "Nobody", "kick", -0.001), "on": "spot", "eye": (-4.2, -5.0, 1.25), "look": (1.6, 0.0, 1.15), "fov": 27.0},
        {"when": ("word", "Nobody", "kick"), "on": "spot", "eye": (11.0, 13.0, 9.0), "look": (0.8, -6.0, 0.0), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "kick"), "on": "spot", "eye": (15.0, 18.0, 15.0), "look": (0.8, -9.0, 0.0), "fov": 36.0},
    ],
    "away": (0.0, 85.0, 0.0), "hide": (0.0, 0.0, -50.0),
}
KICK_WAY = (-1.0, 0.0)


class Man:
    """A copy of a statue that only shifts its weight, and is away outside its scenes."""

    def __init__(self, name, statue, spot, facing, order):
        self.obj, self.spot, self.turn, self.order = statue.copy(name), spot, math.radians(facing_deg(facing)), order

    def update(self, t, here, jump=0.0):
        S = CFG["sway"]
        beat = 2 * math.pi * (S["hz"] * t + S["apart"] * self.order)
        self.obj.location = (*self.spot, jump) if here else CFG["away"]
        self.obj.rotation_euler = (math.radians(S["leanDeg"]) * math.sin(beat), 0.0, self.turn + math.radians(S["turnDeg"]) * math.sin(0.6 * beat))

    def target(self):
        return self.obj, ("location", "rotation_euler")


@lru_cache(maxsize=None)
def _statue(kit, pose, cold=None):
    """A player of that kit (KITS) frozen in a pose (POSES); cold: which of the cold men's arms he has."""
    fig = football.Player(f"{kit} {pose} {cold}", CFG["menM"], KITS[kit]).fig
    fig.pose(POSES[pose])
    if cold is not None and CFG["cold"][cold]:
        fig.hands_to(CFG["cold"][cold], ELBOWS)
    fig.plant()
    return Statue(fig)


def _spots(group, spot, snap_x):
    if "at" in group:
        return [(spot[0] + x, spot[1] + y) for x, y in group["at"]]
    L = group["line"]
    return [(snap_x + L["backM"], (i - (L["count"] - 1) / 2) * L["spacingM"] + L["shift"]) for i in range(L["count"])]


def _crowd_of_men(spot, snap_x):
    """[(group, his Man)] for every group."""
    men = []
    for g, group in enumerate(CFG["groups"]):
        for i, at in enumerate(_spots(group, spot, snap_x)):
            statue = _statue(group["kit"], group["pose"], (g + i) % len(CFG["cold"]) if group["pose"] == "cold" else None)
            men.append((group, Man(f"man {g} {i}", statue, at, group["facing"], 7 * g + i)))
    return men


def build(timing):
    football.field()
    lighting.overcast()
    end, yard, half = CFG["end"], football.DIMENSIONS["yardM"], football.DIMENSIONS["ballLengthM"] / 2
    F, S, K, T, L, H = (CFG[k] for k in ("flight", "kickerStands", "coach", "trail", "lane", "cheer"))
    spot, line_x = (football.end_line_x(end) - end * CFG["yards"] * yard, 0.0), football.yard_line_x(CFG["lineYards"], end)
    bar = football.crossbar_top(end)

    def centre(y):
        return lerp(line_x, spot[0], ease(progress(y, *L["bend"])))

    snow, fall, tractor = Snowfield(centre, L["fromY"], L["toY"], L["widthM"]), Snowfall(), Tractor(centre)
    rest = (*spot, half)
    ball = football.ball()
    holder = football.holder(LIGHT, CFG["menM"], spot, (*spot, 2 * half), KICK_WAY)
    held_at = holder.root.location.copy()
    men = _crowd_of_men(spot, spot[0] + end * CFG["snapAheadYards"] * yard)
    cheering = [Man(f"cheering {i}", _statue("light", "cheer"), (spot[0] + x, y), (H["to"][0] - x, H["to"][1] - y), i) for i, (x, y) in enumerate(H["at"])]
    kicker = football.Kicker(LIGHT, spot, 0.0, CFG["kickerM"])
    coach = Figure("coach", K["heightM"], K["kit"])
    gear.helmet(coach, "cap", CAP, coach.mats["accent"])
    coach_at = (spot[0] + K["at"][0], K["at"][1], 0.0)
    flight = Flight(rest, (bar[0], 0.0, bar[2] + F["overBarM"]), (0.0, 0.0, -CFG["gravityMs2"]), F["seconds"])
    seconds = F["seconds"] + F["beyondS"]

    def flown(tau):
        s = min(max(tau, 0.0), seconds)
        return [p + v * s + 0.5 * a * s * s for p, v, a in zip(flight.start, flight.v0, flight.accel)]

    trail = draw.trail("kick", flown, seconds, T["samples"], T["radiusM"], draw.glow("trail", T))
    drive, clock, looks = Track(timing, CFG["drive"]), Track(timing, CFG["clock"]), Track(timing, K["looks"])
    starts = {sid: timing.scene(sid)[0] for sid in timing.scenes}
    digs, waves, cheers = (when(timing, k) for k in (S["from"], K["waves"], H["from"]))
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "spot": lambda: (*spot, 0.0), "posts": lambda: (bar[0], 0.0, 0.0), "tractor": lambda: tuple(tractor.root.location), "coach": lambda: coach_at})

    def play(t, now):
        """The kick: the ball, its trail, the holder and the kicker."""
        kicking, tau = now == "kick", clock.at(t)
        holder.root.location = held_at if kicking and t < cheers else CFG["away"]
        if kicking and t < cheers:
            kicker.update(tau)
        elif now == "range":                                 # he scrapes at the snow with his foot and finds no grass
            dig = math.sin(2 * math.pi * S["digHz"] * (t - digs)) if t >= digs else 0.0
            kicker.man.stand((spot[0] + S["at"][0], S["at"][1]), KICK_WAY, {**football.POSES["stance"], "waist": (20, 0, 0), "neck": (26, 0, 0), "hip_r": (-14 + 20 * dig, 0, 0), "knee_r": (14 + 8 * dig, 0, 0)})
        else:
            kicker.man.stand(CFG["away"][:2], KICK_WAY, football.POSES["stance"])
        turn = F["spinRadS"] * max(tau, 0.0)
        football.point_ball(ball, flown(tau), (math.sin(turn), 0.0, math.cos(turn)))
        flying = kicking and T["fromS"] < tau and t < cheers
        if not kicking or t >= cheers:
            ball.location = CFG["hide"]
        draw.reveal(trail, T["fromS"] / seconds if flying else 0.0, min(1.0, tau / seconds) if flying else 0.0)

    def direct_coach(t, now):
        turn, wave = K["turnDeg"] * ease(looks.at(t)), ease(progress(t, waves, waves + 0.3))
        coach.place(coach_at if now in K["scenes"] else CFG["away"], facing_deg(K["facing"]) + K["turns"]["root"] * turn)
        body = {**poses.STAND, **{joint: (0, 0, K["turns"][joint] * turn) for joint in ("waist", "neck", "head")}}
        swing = 30 * math.sin(2 * math.pi * K["hz"] * t)
        coach.pose(poses.onto(body, {"shoulder_r": (-140 + swing, 16, 0), "elbow_r": (-25, 0, 0)}, wave))
        coach.plant()

    def update(t):
        now = next(sid for sid, a in reversed(starts.items()) if t >= a)
        y = drive.at(t)
        tractor.at(y, t, sweeping=now in CFG["sweeping"] and tractor.brush_y() > L["fromY"])
        snow.sweep(tractor.brush_y() if now in CFG["sweeping"] else CFG["swept"].get(now, L["fromY"]))
        fall.update(t, cam.focus.location)
        for group, man in men:
            man.update(t, now in group["scenes"] and not (now == H["scene"] and t >= cheers))
        for man in cheering:
            man.update(t, t >= cheers, H["jumpM"] * abs(math.sin(math.pi * (H["hz"] * t + CFG["sway"]["apart"] * man.order))))
        play(t, now)
        direct_coach(t, now)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (holder.root, ("location",)), *[m.target() for _, m in men], *[m.target() for m in cheering],
                              *snow.targets(), *fall.targets(), *tractor.targets(), *cam.targets(), *kicker.man.targets(), *coach.targets(), *draw.reveal_targets(trail)],
             cuts=[*cam.cuts(), *starts.values(), *(k["t"] for k in drive.keys if k.get("cut")), digs, cheers])
