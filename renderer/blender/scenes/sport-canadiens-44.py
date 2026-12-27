"""sport-canadiens-44: one penalty, three goals, and the man who has to watch them all from the box.

The scorer (light kit) attacks the +Y net; CFG["shots"] holds his three goals. The other picture is the
penalty box, where Boston's man (dark kit) sits until 1956 lets him out. It is 1955: bare heads."""
import math

from lib import draw, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import ease, lerp
from lib.timing import progress
from sports import hockey

LIGHT, DARK = (0.62, 0.62, 0.60), (0.045, 0.05, 0.06)
CFG = {
    "scorerM": 1.90, "menM": 1.82, "goalieM": 1.83, "aheadM": 1.2, "boxY": 6.0,
    # each goal: where he comes from and lets go (side, out from the goal line), where it crosses the line (side, height)
    "shots": {"one": {"from": (-4.6, 9.0), "at": (-2.0, 4.4), "to": (0.62, 0.36)}, "two": {"from": (4.4, 9.4), "at": (1.9, 4.2), "to": (-0.64, 0.92)},
              "three": {"from": (-1.4, 10.0), "at": (-0.5, 4.6), "to": (0.60, 0.98)}},
    "save": {"handM": 0.42, "slideM": -0.24, "beforeS": 0.14, "lateS": 0.14},
    "others": {"light": [(-5.6, 6.4), (5.4, 6.8), (2.4, 10.8)], "dark": [(-3.3, 2.8), (3.1, 2.6), (0.9, 6.8)], "driftM": 0.3, "driftHz": 0.17},
    "walk": {"from": (-7.5, -2.6), "to": (-1.9, -0.4)},                                # to the box, from its bench
    "free": {"from": ("word", "sets", "rule"), "s": 0.55},
    "shake": {"deg": 16.0, "hz": 0.55},
    "takes": [
        {"when": ("scene", "hook"), "play": "box"}, {"when": ("word", "but it", "hook"), "play": "one"}, {"when": ("word", "3", "hook"), "play": "two"},
        {"when": ("word", "in 44", "hook"), "play": "three"}, {"when": ("word", "How", "hook"), "play": "box"}, {"when": ("scene", "before"), "play": "box"},
        {"when": ("word", "even", "before"), "play": "two"}, {"when": ("scene", "game"), "play": "walk"}, {"when": ("scene", "goals"), "play": "one"},
        {"when": ("word", "26", "goals"), "play": "two"}, {"when": ("word", "18", "goals"), "play": "three"}, {"when": ("scene", "box"), "play": "box"},
        {"when": ("scene", "rule"), "play": "one"}, {"when": ("word", "1 goal", "rule"), "play": "box"}, {"when": ("scene", "loop"), "play": "box"},
    ],
    "clock": [                                               # seconds from when the puck leaves the stick
        {"when": ("scene", "hook"), "v": -0.45, "hold": True},
        {"when": ("word", "but it", "hook"), "v": -0.45, "cut": True}, {"when": ("word", "3", "hook", -0.001), "v": 0.35, "hold": True},
        {"when": ("word", "3", "hook"), "v": -0.35, "cut": True}, {"when": ("word", "in 44", "hook", -0.001), "v": 0.35, "hold": True},
        {"when": ("word", "in 44", "hook"), "v": -0.35, "cut": True}, {"when": ("word", "How", "hook", -0.001), "v": 0.9, "hold": True},
        {"when": ("word", "even", "before"), "v": -1.1, "cut": True}, {"when": ("word", "scores", "before"), "v": 0.0}, {"when": ("sceneEnd", "before"), "v": 0.7},
        {"when": ("scene", "goals"), "v": -1.1, "cut": True}, {"when": ("word", "scores", "goals"), "v": 0.0}, {"when": ("word", "26", "goals", -0.001), "v": 0.9, "hold": True},
        {"when": ("word", "26", "goals"), "v": -1.9, "cut": True}, {"when": ("word", "scores again", "goals"), "v": 0.0}, {"when": ("word", "18", "goals", -0.001), "v": 1.0, "hold": True},
        {"when": ("word", "18", "goals"), "v": -1.9, "cut": True}, {"when": ("word", "scores a", "goals"), "v": 0.0}, {"when": ("sceneEnd", "goals"), "v": 1.0},
        {"when": ("scene", "rule"), "v": -2.2, "cut": True}, {"when": ("word", "1 goal", "rule", -0.35), "v": 0.0}, {"when": ("word", "1 goal", "rule"), "v": 0.4},
    ],
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 5.0, "alpha": 0.85, "radiusM": 0.02},
    "lampW": 130.0, "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "box", "eye": (-3.0, 0.9, 1.35), "look": (0.0, 0.0, 1.08), "fov": 40.0},
        {"when": ("word", "but it", "hook"), "on": "scorer", "eye": (-1.1, -2.9, 1.45), "look": (0.75, 1.8, 0.85), "fov": 48.0, "cut": True},
        {"when": ("word", "3", "hook"), "on": "scorer", "eye": (1.1, -2.9, 1.45), "look": (-0.75, 1.8, 0.85), "fov": 48.0, "cut": True},
        {"when": ("word", "in 44", "hook"), "on": "net", "eye": (1.5, 2.5, 1.9), "look": (-0.2, -3.4, 0.85), "fov": 52.0, "cut": True},
        {"when": ("word", "How", "hook"), "on": "box", "eye": (-2.6, -0.8, 1.30), "look": (0.0, 0.0, 1.10), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "box", "eye": (-2.3, -0.6, 1.30), "look": (0.0, 0.0, 1.12), "fov": 36.0},
        {"when": ("scene", "before"), "on": "box", "eye": (-5.2, -2.6, 1.7), "look": (0.0, 0.0, 0.95), "fov": 38.0, "cut": True},
        {"when": ("word", "even", "before", -0.001), "on": "box", "eye": (-3.4, -1.5, 1.45), "look": (0.0, 0.0, 1.05), "fov": 38.0},
        {"when": ("word", "even", "before"), "on": "scorer", "eye": (1.0, -3.4, 1.55), "look": (-0.55, 1.4, 0.95), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "before"), "on": "scorer", "eye": (1.1, -2.9, 1.45), "look": (-0.75, 1.8, 0.85), "fov": 48.0},
        {"when": ("scene", "game"), "on": "box", "eye": (-9.4, -7.4, 3.0), "look": (-3.0, -0.8, 0.8), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "game"), "on": "box", "eye": (-6.0, -4.4, 1.8), "look": (-1.7, -0.4, 0.95), "fov": 42.0},
        {"when": ("scene", "goals"), "on": "scorer", "eye": (-1.0, -3.4, 1.55), "look": (0.55, 1.4, 0.95), "fov": 46.0, "cut": True},
        {"when": ("word", "26", "goals", -0.001), "on": "scorer", "eye": (-1.1, -2.9, 1.45), "look": (0.75, 1.8, 0.85), "fov": 48.0},
        {"when": ("word", "26", "goals"), "on": "scorer", "eye": (1.0, -3.4, 1.55), "look": (-0.55, 1.4, 0.95), "fov": 46.0, "cut": True},
        {"when": ("word", "18", "goals", -0.001), "on": "scorer", "eye": (1.1, -2.9, 1.45), "look": (-0.75, 1.8, 0.85), "fov": 48.0},
        {"when": ("word", "18", "goals"), "on": "net", "eye": (0.9, 1.75, 2.0), "look": (-0.3, -4.6, 0.90), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "goals"), "on": "net", "eye": (0.7, 1.6, 1.8), "look": (-0.2, -3.6, 0.95), "fov": 50.0},
        {"when": ("scene", "box"), "on": "box", "eye": (-2.8, 1.3, 1.30), "look": (0.0, 0.0, 1.10), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "box"), "on": "box", "eye": (-2.2, 0.9, 1.30), "look": (0.0, 0.0, 1.14), "fov": 34.0},
        {"when": ("scene", "rule"), "on": "scorer", "eye": (-1.0, -3.4, 1.55), "look": (0.55, 1.4, 0.95), "fov": 46.0, "cut": True},
        {"when": ("word", "1 goal", "rule", -0.001), "on": "scorer", "eye": (-1.1, -2.9, 1.45), "look": (0.75, 1.8, 0.85), "fov": 48.0},
        {"when": ("word", "1 goal", "rule"), "on": "box", "eye": (-3.7, -1.6, 1.35), "look": (0.0, 0.0, 1.25), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "box", "eye": (-3.9, -1.3, 1.25), "look": (0.0, 0.0, 1.35), "fov": 46.0},
        {"when": ("scene", "loop"), "on": "box", "eye": (-3.9, 1.6, 1.45), "look": (0.0, 0.0, 1.02), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "box", "eye": (-3.0, 0.9, 1.35), "look": (0.0, 0.0, 1.08), "fov": 40.0},
    ],
    "away": (0.0, 70.0), "hide": (0.0, 0.0, -50.0),
}
OUT = (0.0, -1.0)


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    hockey.rink()
    hockey.lights()
    hockey.goal(1)
    hockey.goal(-1)
    lit, unlit, lamp = hockey.goal_lamp(1)
    gl, box, puck = hockey.goal_line_y(), hockey.PenaltyBox(CFG["boxY"]), hockey.puck()
    SV, O, T, F, W, N = (CFG[k] for k in ("save", "others", "trail", "free", "walk", "shake"))
    GLIDE, CARRY = hockey.POSES["glide"], hockey.SHOT["carryDeg"]
    crease = (0.0, gl - CFG["aheadM"])
    goalie = hockey.Goalie("goalie", CFG["goalieM"], DARK, bare=True)
    scorer, guilty = hockey.Skater("scorer", CFG["scorerM"], LIGHT, helmet=False), hockey.Skater("guilty", CFG["menM"], DARK, helmet=False)
    men = {side: [hockey.Skater(f"{side} {i}", CFG["menM"] + 0.02 * i, kit, helmet=False) for i in range(3)] for side, kit in (("light", LIGHT), ("dark", DARK))}

    def out(place):
        """A place given as (side, metres out from the goal line)."""
        return (place[0], gl - place[1])

    shots = {name: hockey.Rush(scorer, out(s["from"]), out(s["at"]), (s["to"][0], gl, s["to"][1])) for name, s in CFG["shots"].items()}
    mat = draw.glow("trail", T)
    trails = {name: draw.tube(f"goal {name}", [s.origin, s.target], T["radiusM"], mat) for name, s in shots.items()}

    def rest_of_them(t):
        here = tuple(scorer.fig.root.location)
        for side, team in men.items():
            for i, (man, place) in enumerate(zip(team, O[side])):
                x, y = out(place)
                at = (x + O["driftM"] * math.sin(2 * math.pi * O["driftHz"] * t + 2 * i), y + O["driftM"] * math.cos(2 * math.pi * O["driftHz"] * t + i))
                man.set(at, _unit(at, here), GLIDE, CARRY)

    def shoot(name, t, tau):
        """A goal: the goalkeeper leans the wrong way, a hand after the puck."""
        s = shots[name]
        at, side = s.play(tau), math.copysign(1.0, s.target[0])
        late = ease(progress(tau, s.seconds - SV["beforeS"], s.seconds + SV["lateS"]))
        hand = "_l" if side > 0 else "_r"
        goalie.set((lerp(0.2 * math.copysign(1.0, s.at[0]), side * SV["slideM"], late), crease[1]), OUT,
                   {hand: (side * SV["handM"] * late, 0.0, (s.target[2] - hockey.GUARD[hand][2]) * 0.6 * late)})
        rest_of_them(t)
        guilty.set(CFG["away"], OUT, GLIDE, CARRY)
        return at

    def boxed(t):
        """The guilty man on his bench, following the play with his head; free, he jumps to his feet."""
        scorer.set(out((0.0, 12.0)), (0.0, 1.0), GLIDE, CARRY)
        goalie.set(crease, OUT)
        rest_of_them(t)
        up = ease(progress(t, free, free + F["s"])) if t < timing.scene("rule")[1] else 0.0
        box.seat(guilty, up, {**GLIDE, **poses.CELEBRATE, "hips": (0, 0, 0), "waist": (0, 0, 0), "neck": (0, 0, 0), "hip_l": (0, -6, 0), "hip_r": (0, 6, 0),
                              "knee_l": (4, 0, 0), "knee_r": (4, 0, 0), "ankle_l": (0, 0, 0), "ankle_r": (0, 0, 0)}, N["deg"] * math.sin(2 * math.pi * N["hz"] * t))
        return CFG["hide"]

    def walk(t):
        """On his way there, head down."""
        a, b = timing.scene("game")
        at = [lerp(p, q, ease(progress(t, a, b))) for p, q in zip(W["from"], W["to"])]
        boxed(t)
        guilty.set((box.at[0] + at[0], box.at[1] + at[1]), _unit(W["from"], W["to"]), {**hockey.stride(GLIDE, t, 0.7, 0.4), "neck": (12, 0, 0)}, CARRY)
        return CFG["hide"]

    free = when(timing, F["from"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    clock = Track(timing, CFG["clock"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"net": lambda: (0.0, gl, 0.0), "box": lambda: (*box.at, 0.0), "scorer": lambda: (*scorer.fig.root.location[:2], 0.0)})

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        puck.location = shoot(play, t, tau) if play in shots else {"box": boxed, "walk": walk}[play](t)
        for name, trail in trails.items():
            draw.reveal(trail, 0.0, progress(tau, 0.0, shots[name].seconds) if name == play else 0.0)
        scored = play in shots and tau >= shots[play].seconds
        lit.hide_render, unlit.hide_render, lamp.energy = not scored, scored, CFG["lampW"] if scored else 0.0
        cam.update(t)

    everyone = [goalie, scorer, guilty, *men["light"], *men["dark"]]
    rig.bake(timing, update, [(puck, ("location",)), (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)), *cam.targets(),
                              *[x for c in trails.values() for x in draw.reveal_targets(c)], *[x for m in everyone for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
