"""sport-bonds-walk: a manager who would rather give away a run than pitch to one man.

The bases are full (blue kit bats, dark kit fields). The free walk is four wide pitches to a standing
catcher, then every runner moves up one base (CFG["advance"]); the next batter's line drive runs on the
at-bat's own clock (real seconds from the hit) and dies in the right fielder's glove."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp3
from lib.timing import progress
from sports import baseball

BLUE, DARK = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07)
CFG = {
    "menM": 1.83, "managerM": 1.78, "gravityMs2": 9.81,
    "zone": (-0.05, 0.42, 0.95), "releaseY": 16.6, "pitch": {"ms": 38.0, "windupS": 1.1, "swingS": 0.16},
    # the wide pitch: where the catcher stands to take it, and how long it flies
    "wide": {"at": (1.55, -0.75, 1.35), "seconds": 0.62, "everyS": 1.45, "windupS": 0.55, "catcher": (1.45, -1.15), "poles": {"_l": (1.0, 0.0, -0.5), "_r": (-1.0, 0.0, -0.5)}, "free": (1.15, -0.85, 1.05)},
    "advance": {"seconds": 5.0, "leadM": 0.6, "gait": 0.42, "jogM": 2.3},
    "drive": {"to": (24.0, 64.0, 1.30), "seconds": 1.75, "apexM": 0.0},
    "fielder": {"from": (27.0, 67.5), "startS": 0.25, "gloveUp": {"_l": (0.10, -0.42, 0.74), "_r": (-0.12, -0.30, 0.66)}, "elbows": {"_l": (0.8, 0.1, -0.8), "_r": (-0.8, 0.1, -0.8)}},
    # the manager on the grass by the third-base side, four fingers up (the thumb folded)
    "manager": {"at": (-7.5, -3.2), "faces": (0.92, 0.45), "raiseS": 0.5,
                "up": {**poses.STAND, "shoulder_r": (-138, 16, 0), "elbow_r": (-48, 0, 0), "wrist_r": (0, 0, 90), "fingers_r": (2, 78, 0), "shoulder_l": (8, -10, 0), "elbow_l": (-24, 0, 0)}},
    "rings": {"from": ("word", "bases", "setup"), "to": ("scene", "bonds"), "radiusM": 0.12, "ringM": 1.8, "liftM": 0.10, "growS": 0.3, "look": {"color": (1.0, 0.72, 0.08), "strength": 4.0, "alpha": 0.95}},
    "home": {"from": ("word", "the man on third", "walk"), "to": ("scene", "rare"), "growS": 0.8, "radiusM": 0.10, "liftM": 0.08},
    "trail": {"color": (1.0, 0.86, 0.45), "strength": 4.0, "alpha": 0.85, "radiusM": 0.10, "samples": 90, "fromS": 0.05},
    "fielders": {"first": (1, (-3.0, 3.2)), "second": (2, (5.5, 1.6)), "short": (2, (-6.5, 1.0)), "third": (3, (2.6, 2.4))},
    "takes": [
        {"when": ("scene", "hook"), "play": "advance"}, {"when": ("word", "In 1998", "hook"), "play": "order"}, {"when": ("scene", "setup"), "play": "bat"}, {"when": ("scene", "order"), "play": "order"},
        {"when": ("scene", "walk"), "play": "wide"}, {"when": ("word", "Bonds", "walk"), "play": "advance"}, {"when": ("scene", "rare"), "play": "order"}, {"when": ("scene", "mayne"), "play": "bat"},
        {"when": ("word", "and it", "mayne"), "play": "catch"}, {"when": ("scene", "close"), "play": "bat"},
    ],
    "clock": [                                               # the at-bat: real seconds from the hit; the walk: shares of the way to the next base
        {"when": ("scene", "hook"), "v": 0.35}, {"when": ("word", "In 1998", "hook", -0.001), "v": 0.98, "hold": True},
        {"when": ("scene", "setup"), "v": -2.4, "cut": True}, {"when": ("scene", "bonds"), "v": -2.2, "cut": True}, {"when": ("sceneEnd", "bonds"), "v": -1.6},
        {"when": ("word", "Bonds", "walk"), "v": 0.02, "cut": True}, {"when": ("word", "the man", "walk"), "v": 0.45}, {"when": ("sceneEnd", "walk"), "v": 1.0},
        {"when": ("scene", "mayne"), "v": -1.5, "cut": True}, {"when": ("word", "hits", "mayne"), "v": -0.10}, {"when": ("word", "hard", "mayne"), "v": 0.02}, {"when": ("word", "and it", "mayne", -0.001), "v": 0.9, "hold": True},
        {"when": ("word", "and it", "mayne"), "v": 0.7, "cut": True}, {"when": ("word", "caught", "mayne", 0.1), "v": 1.75}, {"when": ("sceneEnd", "mayne"), "v": 3.2},
        {"when": ("scene", "close"), "v": -2.2, "cut": True}, {"when": ("sceneEnd", "close"), "v": -1.4},
    ],
    "fStop": 6.3,
    "camera": [
        {"when": ("scene", "hook"), "eye": (4.9, -2.4, 1.4), "look": (-3.2, 3.6, 0.85), "fov": 42.0},
        {"when": ("word", "In 1998", "hook", -0.001), "eye": (4.5, -2.0, 1.4), "look": (-0.8, 0.8, 0.95), "fov": 42.0},
        {"when": ("word", "In 1998", "hook"), "on": "manager", "eye": (2.6, 1.7, 1.5), "look": (0.0, 0.0, 1.50), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "manager", "eye": (2.2, 1.4, 1.5), "look": (0.0, 0.0, 1.55), "fov": 40.0},
        {"when": ("scene", "setup"), "eye": (0.0, -26.0, 58.0), "look": (0.0, 18.0, 0.0), "fov": 54.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "eye": (0.0, -20.0, 48.0), "look": (0.0, 18.0, 0.0), "fov": 54.0},
        {"when": ("scene", "bonds"), "eye": (-2.6, 3.3, 1.2), "look": (0.9, 0.0, 1.15), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "bonds"), "eye": (-1.9, 2.9, 1.1), "look": (0.9, 0.0, 1.20), "fov": 40.0},
        {"when": ("scene", "order"), "on": "manager", "eye": (3.2, 0.6, 1.3), "look": (0.0, 0.0, 1.35), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "order"), "on": "manager", "eye": (2.0, 0.9, 1.5), "look": (0.0, 0.0, 1.75), "fov": 34.0},
        {"when": ("scene", "walk"), "eye": (-2.6, -5.2, 2.0), "look": (1.5, 1.8, 0.95), "fov": 46.0, "cut": True},
        {"when": ("word", "Bonds", "walk", -0.001), "eye": (-2.3, -4.8, 1.9), "look": (1.5, 1.8, 0.95), "fov": 46.0},
        {"when": ("word", "Bonds", "walk"), "eye": (0.0, -24.0, 52.0), "look": (0.0, 16.0, 0.0), "fov": 54.0, "cut": True},
        {"when": ("word", "the man", "walk", -0.001), "eye": (0.0, -22.0, 48.0), "look": (0.0, 16.0, 0.0), "fov": 54.0},
        {"when": ("word", "the man", "walk"), "eye": (4.8, -2.2, 1.3), "look": (-3.6, 4.0, 0.85), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "walk"), "eye": (4.4, -1.8, 1.3), "look": (-0.6, 0.6, 0.95), "fov": 42.0},
        {"when": ("scene", "rare"), "on": "manager", "eye": (1.6, 2.6, 1.0), "look": (0.0, 0.0, 1.45), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "rare"), "on": "manager", "eye": (1.3, 2.3, 1.0), "look": (0.0, 0.0, 1.50), "fov": 40.0},
        {"when": ("scene", "mayne"), "eye": (-2.9, -3.6, 1.5), "look": (1.3, 0.9, 1.05), "fov": 48.0, "cut": True},
        {"when": ("word", "and it", "mayne", -0.001), "eye": (-2.7, -3.8, 1.7), "look": (3.4, 8.0, 1.60), "fov": 46.0},
        {"when": ("word", "and it", "mayne"), "on": "fielder", "eye": (1.8, 5.2, 1.6), "look": (-0.4, -1.2, 1.25), "fov": 44.0, "cut": True},
        {"when": ("word", "caught", "mayne", 0.2), "on": "fielder", "eye": (2.2, 3.6, 1.5), "look": (0.0, 0.0, 1.20), "fov": 42.0},
        {"when": ("sceneEnd", "mayne"), "on": "fielder", "eye": (0.6, -4.2, 1.3), "look": (0.0, 0.0, 1.30), "fov": 40.0},
        {"when": ("scene", "close"), "eye": (3.0, 3.6, 0.9), "look": (0.9, 0.0, 1.20), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "close"), "eye": (2.5, 3.2, 0.9), "look": (0.9, 0.0, 1.25), "fov": 38.0},
    ],
    "away": (0.0, -60.0), "hide": (0.0, 0.0, -50.0),
}


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lighting.stadium_day()
    bases = [(0.0, 0.0), *(tuple(baseball.base_at(n)[:2]) for n in (1, 2, 3)), (0.0, 0.0)]
    W, A, V, F, M, R, H, T, P = (CFG[k] for k in ("wide", "advance", "drive", "fielder", "manager", "rings", "home", "trail", "pitch"))
    pitcher, batter = baseball.Pitcher(CFG["releaseY"], kit=DARK), baseball.Batter(CFG["zone"], left_handed=True, kit=BLUE)
    at_bat = baseball.AtBat(pitcher, batter, CFG["zone"], P["ms"], P["windupS"], P["swingS"], CFG["gravityMs2"])
    crouched = baseball.catcher(DARK)
    standing = Figure("standing catcher", baseball.PLAYERS["catcher"]["height"], DARK)
    baseball.dress(standing, "catcher")
    runners = [Figure(f"runner {i}", CFG["menM"] + 0.02 * i, BLUE) for i in range(4)]        # the batter once he walks, then the men on first, second and third
    for man in runners:
        baseball.dress(man, "batter")
    for name, (n, (dx, dy)) in CFG["fielders"].items():
        fig, at = Figure(name, CFG["menM"], DARK), (bases[n][0] + dx, bases[n][1] + dy)
        baseball.dress(fig, "pitcher")
        fig.place((*at, 0.0), facing_deg(_unit(at, (0.0, 0.0))))
        fig.pose(baseball.POSES["lead"])
        fig.plant()
    fielder, manager = Figure("right fielder", CFG["menM"] + 0.02, DARK), Figure("manager", CFG["managerM"], DARK)
    baseball.dress(fielder, "pitcher")
    ball = baseball.ball()
    g = (0.0, 0.0, -CFG["gravityMs2"])
    drive = Flight(CFG["zone"], V["to"], g, V["seconds"])
    trail = draw.trail("line drive", drive.at, V["seconds"], T["samples"], T["radiusM"], draw.glow("trail", T))
    gold = draw.glow("gold", R["look"])
    circle = [(R["ringM"] * math.cos(2 * math.pi * i / 48), R["ringM"] * math.sin(2 * math.pi * i / 48), R["liftM"]) for i in range(49)]
    rings = [draw.tube(f"on base {i}", circle, R["radiusM"], gold) for i in (1, 2, 3)]
    for i, ring in zip((1, 2, 3), rings):
        ring.location = (*bases[i], 0.0)
    home = draw.tube("the way home", [(*bases[3], H["liftM"]), (0.0, 0.0, H["liftM"])], H["radiusM"], gold)
    pitcher.pose(1.0)
    wide = Flight(pitcher.hand(), W["at"], g, W["seconds"])
    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    spans = {k: (when(timing, s["from"]), when(timing, s["to"])) for k, s in (("rings", R), ("home", H))}

    def gone(fig, i=0):
        fig.place((CFG["away"][0] + 2.0 * i, CFG["away"][1], 0.0))

    def on_base(share):
        """Every runner share of the way to his next base, at an easy jog."""
        for i, man in enumerate(runners):
            a, b = bases[i], bases[i + 1]
            way, metres = _unit(a, b), share * math.dist(a, b)
            moving = ease(min(progress(share, 0.0, 0.04), 1.0 - progress(share, 0.97, 1.0)))
            lead = A["leadM"] * (1 - moving)
            man.place((a[0] + way[0] * (metres + lead * (share < 0.5)), a[1] + way[1] * (metres + lead * (share < 0.5)), 0.0), facing_deg(way))
            man.pose(poses.mix(poses.STAND, poses.sprint(metres / A["jogM"]), A["gait"] * moving))
            man.plant()

    def direct(t, since):
        up = ease(progress(t, since, since + M["raiseS"]))
        manager.place((*M["at"], 0.0), facing_deg(M["faces"]))
        manager.pose({**poses.mix(poses.STAND, M["up"], up), "head": (0.0, 0.0, 6.0 * math.sin(1.3 * t))})
        manager.plant()

    def set_field(batting=True, wide_catcher=False):
        """Who is where when nothing else is said about him."""
        for i, fig in enumerate((standing if not wide_catcher else crouched, *(() if batting else (batter.fig,)))):
            gone(fig, i)
        batter.bat.location = batter.bat.location if batting else CFG["hide"]
        fielder.place((*F["from"], 0.0), facing_deg(_unit(F["from"], (0.0, 0.0))))
        fielder.pose(baseball.POSES["lead"])
        fielder.plant()
        if not wide_catcher:
            crouched.place(baseball.PLAYERS["catcher"]["at"])
            crouched.plant(baseball.PLAYERS["catcher"]["at"][2])

    def bat(t, tau, since):
        """The batter at the plate, the bases full; after the hit the ball is on its way to right field."""
        on_base(0.0)
        gone(runners[0], 3)
        held = at_bat.pose(tau)
        set_field()
        return held if tau < 0 else drive.at(tau)

    def catch(t, tau, since):
        """The right fielder gets under it; it stays in his glove."""
        at_bat.pose(min(tau, 0.5))
        set_field()
        spot = (V["to"][0], V["to"][1] + 0.45)
        k = ease(progress(tau, F["startS"], V["seconds"] - 0.1))
        here = lerp3((*F["from"], 0), (*spot, 0), k)[:2]
        way = _unit(here, (0.0, 0.0))
        moving = math.sin(math.pi * k)
        fielder.place((*here, 0.0), facing_deg(way))
        fielder.pose(poses.mix(poses.mix(baseball.POSES["lead"], poses.sprint(3.2 * k), moving), poses.CELEBRATE, ease(progress(tau, V["seconds"] + 0.5, V["seconds"] + 0.9))))
        fielder.plant()
        up = ease(progress(tau, V["seconds"] - 0.5, V["seconds"] - 0.05)) * (1.0 - ease(progress(tau, V["seconds"] + 0.4, V["seconds"] + 0.8)))
        frame = fielder.root.matrix_basis.copy()
        for side, spot_ in F["gloveUp"].items():
            goal = Vector(V["to"]) + Vector((0.0, 0.02, -0.10)) if side == "_l" else frame @ (Vector(spot_) * fielder.h)
            fielder.reach(side, Vector(fielder.position(f"wrist{side}")).lerp(goal, up), frame.to_3x3() @ Vector(F["elbows"][side]))
        return drive.at(tau) if tau < V["seconds"] else fielder.fingertip("_l")

    def wide_pitch(t, tau, since):
        """Four of them, far outside, to a catcher on his feet; the batter does not move."""
        on_base(0.0)
        gone(runners[0], 3)
        s = (t - since) % W["everyS"]
        batter.pose(0.0)
        pitcher.pose_at(s - W["windupS"], W["windupS"])
        set_field(wide_catcher=True)
        standing.place((*W["catcher"], 0.0), 180.0)
        standing.pose({**poses.STAND, "hip_l": (-12, -4, 0), "hip_r": (-12, 4, 0), "knee_l": (20, 0, 0), "knee_r": (20, 0, 0)})
        standing.plant()
        standing.reach("_l", Vector(W["at"]) + Vector((0.0, -0.12, -0.06)), W["poles"]["_l"])
        standing.reach("_r", W["free"], W["poles"]["_r"])
        flown = s - W["windupS"]
        return pitcher.hand() if flown < 0 else wide.at(flown)

    def advance(t, share, since):
        """Ball four: everybody moves up one base."""
        pitcher.pose(0.0)
        batter.pose(0.0)
        set_field(batting=False)
        on_base(share)
        return pitcher.hand()

    def order(t, tau, since):
        on_base(0.0)
        gone(runners[0], 3)
        pitcher.pose(0.0)
        batter.pose(0.0)
        set_field()
        return pitcher.hand()

    pictures = {"bat": bat, "catch": catch, "wide": wide_pitch, "advance": advance, "order": order}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"manager": lambda: (*M["at"], 0.0), "fielder": lambda: (*fielder.root.location[:2], 0.0)})

    def update(t):
        since, play = [k for k in takes if t >= k[0]][-1]
        tau = clock.at(t)
        direct(t, since + 0.3 if play == "order" else math.inf)
        ball.location = pictures[play](t, tau, since)
        flying = play in ("bat", "catch") and T["fromS"] < tau < V["seconds"] + 0.4
        draw.reveal(trail, T["fromS"] / V["seconds"] if flying else 0.0, progress(tau, 0.0, V["seconds"]) if flying else 0.0)
        for ring in rings:
            draw.reveal(ring, 0.0, ease(progress(t, spans["rings"][0], spans["rings"][0] + R["growS"])) if t < spans["rings"][1] else 0.0)
        draw.reveal(home, 0.0, ease(progress(t, spans["home"][0], spans["home"][0] + H["growS"])) if t < spans["home"][1] else 0.0)
        cam.update(t)

    figs = [crouched, standing, fielder, manager, *runners]
    pitches = [s + i * W["everyS"] for s, p in takes if p == "wide" for i in range(1, 8)]
    rig.bake(timing, update, [(ball, ("location",)), *at_bat.targets(), *cam.targets(), *[x for f in figs for x in f.targets()], *[x for c in (trail, home, *rings) for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *pitches, *(b for _, b in spans.values()), *(k["t"] for k in clock.keys if k.get("cut"))])
