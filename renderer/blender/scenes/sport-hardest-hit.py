"""sport-hardest-hit: the hardest ball ever hit in the majors, 122.9 mph, sent back at the pitcher.

One play drives every shot: a clock in real seconds from the hit (negative while the pitch is still
on its way), run at each shot's own speed by CFG["clock"]. The real hit went out as a home run (432
ft, into a river behind right field); the comebacker is the same speed aimed at the mound, where the
pitcher stands 54 ft from the bat after his follow-through. His glove starts only once the average
reaction time has passed."""
import math

from mathutils import Vector

from lib import draw, lighting, materials, mesh, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Flight, ease, lerp, lerp3
from lib.nodes import material
from lib.timing import progress
from sports import baseball

CFG = {
    "gravityMs2": 9.81, "mphToMs": 0.44704, "ftToM": 0.3048,
    "exitMph": 122.9, "pitchMph": 92.2, "pitchLoss": 0.09,      # the pitch loses about 9% on its way
    "contact": (0.02, 0.50, 0.85),
    "pitcherFt": 54.0,                       # the bat to the pitcher after his follow-through
    "passM": (0.46, 1.25),                   # the comebacker passes this far to his glove side, this high
    "beyond": 1.9,                           # the comebacker's path, in pitcher distances
    "homer": {"ft": 432.0, "deg": 33.0, "seconds": 4.7, "endZ": 0.3},     # deg right of dead centre
    "windupS": 1.3, "swingS": 0.15,
    "reactS": 0.40, "gloveS": 0.16,          # when the glove starts, and how long it takes to get there
    "gloveAt": (0.50, -0.42, 1.28), "glovePole": (1.0, 0.2, -0.8),       # from his feet
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 7.0, "alpha": 0.95, "samples": 200,
              "homerM": 0.11, "backM": 0.016, "lengthS": {"comebacker": 0.12, "homer": 1.1}},
    "marker": {"color": (1.0, 0.92, 0.6), "strength": 9.0, "alpha": 1.0, "radiusM": 0.55},
    "measure": {"color": (1.0, 0.78, 0.22), "strength": 5.0, "alpha": 0.95, "radiusM": 0.035, "liftM": 0.36},
    "splash": {"color": (0.85, 0.95, 1.0), "strength": 3.0, "alpha": 0.8, "tubeM": 0.35, "radiusM": 9.0, "seconds": 1.4},
    # the ballpark past right field (metres from the plate along the homer's direction): the wall,
    # the walkway behind it, then the river
    "park": {"wallM": 104.0, "wallHeightM": 6.4, "wallThickM": 0.6, "walkM": 16.0, "riverM": 95.0, "widthM": 3000.0,
             "liftM": 0.05, "farBankM": 1500.0,
             "river": {"color": (0.012, 0.045, 0.06), "rough": 0.12, "waveScale": 0.35, "bump": 0.5, "bumpM": 0.25}},
    "clock": [                               # real seconds from the hit, by the narration
        {"when": ("scene", "hook"), "v": -0.16},
        {"when": ("end", "hit", "hook"), "v": 0.0},
        {"when": ("sceneEnd", "hook", -0.25), "v": 0.335},
        {"when": ("scene", "record"), "v": -0.16, "cut": True},
        {"when": ("word", "hardest", "record"), "v": 0.0},
        {"when": ("word", "It flew", "record", -0.02), "v": 0.03},
        {"when": ("word", "It flew", "record"), "v": 0.0, "cut": True},
        {"when": ("end", "river", "record", 0.1), "v": 4.7},
        {"when": ("scene", "back"), "v": 4.7, "cut": True},
        {"when": ("end", "middle", "back"), "v": 0.0},
        {"when": ("scene", "mound"), "v": 0.0, "cut": True},
        {"when": ("scene", "speed"), "v": -1.6, "cut": True},
        {"when": ("word", "Watch", "speed", -0.55), "v": -0.9},
        {"when": ("word", "Watch", "speed", 0.35), "v": 0.0},
        {"when": ("word", "Watch", "speed", 0.9), "v": 0.55},
        {"when": ("scene", "react"), "v": 0.0, "cut": True},
        {"when": ("scene", "slow"), "v": 0.20, "cut": True},
        {"when": ("word", "past", "slow"), "v": 0.305},
        {"when": ("word", "glove", "slow"), "v": 0.40},
        {"when": ("sceneEnd", "slow"), "v": 0.54},
        {"when": ("scene", "close"), "v": 0.0, "cut": True},
        {"when": ("end", "tenth", "close"), "v": 0.31},
    ],
    "homerScenes": ("record", "back"),       # the scenes in which the ball leaves the park
    "measureWords": {"from": ("scene", "mound", 0.2), "to": ("word", "54", "mound", 0.3), "off": ("scene", "speed")},
    "fStop": 8.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "pitcher", "eye": (0.75, 6.8, 2.25), "look": (0.20, -16.0, 0.75), "fov": 19.0},
        {"when": ("sceneEnd", "hook"), "on": "pitcher", "eye": (0.72, 6.0, 2.10), "look": (0.20, -16.0, 0.80), "fov": 20.0},
        {"when": ("scene", "record"), "eye": (-3.0, 3.1, 1.15), "look": (0.45, 0.25, 1.10), "fov": 40.0, "cut": True},
        {"when": ("word", "It flew", "record"), "eye": (-2.6, 2.9, 1.10), "look": (0.45, 0.25, 1.10), "fov": 38.0},
        {"when": ("word", "It flew", "record", 0.001), "eye": (-14.0, -16.0, 14.0), "look": (48.0, 74.0, 14.0), "fov": 50.0, "cut": True},
        {"when": ("end", "river", "record"), "eye": (18.0, 40.0, 42.0), "look": (69.0, 107.0, 2.0), "fov": 46.0},
        {"when": ("end", "middle", "back"), "eye": (-10.0, -13.0, 9.0), "look": (3.0, 8.0, 1.0), "fov": 46.0},
        {"when": ("scene", "mound"), "eye": (-5.0, 25.0, 5.6), "look": (0.0, 9.0, 0.2), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "mound"), "eye": (-4.2, 24.2, 5.0), "look": (0.0, 9.3, 0.2), "fov": 48.0},
        {"when": ("scene", "speed"), "on": "pitcher", "eye": (0.75, 6.5, 2.2), "look": (0.20, -16.0, 0.75), "fov": 19.5, "cut": True},
        {"when": ("scene", "react"), "on": "pitcher", "eye": (0.9, -4.2, 1.45), "look": (0.1, 0.0, 1.20), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "react"), "on": "pitcher", "eye": (0.7, -3.5, 1.45), "look": (0.1, 0.0, 1.25), "fov": 36.0},
        {"when": ("scene", "slow"), "on": "pitcher", "eye": (3.4, -2.6, 1.55), "look": (0.15, -0.35, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "slow"), "on": "pitcher", "eye": (3.6, -0.6, 1.60), "look": (0.15, -0.15, 1.25), "fov": 40.0},
        {"when": ("scene", "close"), "on": "pitcher", "eye": (-1.2, 8.0, 3.0), "look": (0.35, -16.0, 0.3), "fov": 22.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "pitcher", "eye": (0.6, 6.5, 2.4), "look": (0.35, -16.0, 0.6), "fov": 19.0},
    ],
    "hide": (0.0, 0.0, -50.0),
}


# ---- the ballpark past right field ----

def _water():
    L = CFG["park"]["river"]

    def build(g):
        waves = g.noise(g.coords(), L["waveScale"], 8, 0.6)
        bump = g.bump((waves, "Factor"), L["bump"], L["bumpM"])
        return g.principled(Base_Color=(*L["color"], 1), Roughness=L["rough"], Normal=(bump, "Normal"))

    return material("river", build)


def _park(direction):
    """The wall, the walkway and the river, straight across the homer's direction (unit x, y)."""
    P = CFG["park"]
    turn = math.atan2(direction[0], direction[1])

    def across(name, near, depth, height, mat):
        mid = near + depth / 2
        b = mesh.box(name, (0.0, 0.0, 0.0), (P["widthM"], depth, height), mat)
        b.location = (direction[0] * mid, direction[1] * mid, height / 2)
        b.rotation_euler = (0.0, 0.0, -turn)

    across("wall", P["wallM"], P["wallThickM"], P["wallHeightM"], materials.plain("wall", "padding"))
    behind = P["wallM"] + P["wallThickM"]
    across("walkway", behind, P["walkM"], P["liftM"], materials.plain("walkway", "stands"))
    across("river", behind + P["walkM"], P["riverM"], P["liftM"], _water())
    across("far bank", behind + P["walkM"] + P["riverM"], P["farBankM"], P["liftM"], materials.plain("far bank", "bank"))


# ---- the play ----

class Play:
    """Where the ball is `tau` real seconds after the hit."""

    def __init__(self, release, pitcher_y):
        g = (0.0, 0.0, -CFG["gravityMs2"])
        self.contact = CFG["contact"]
        pitch_ms = CFG["pitchMph"] * CFG["mphToMs"] * (1 - CFG["pitchLoss"] / 2)
        self.pitch_s = (Vector(release) - Vector(self.contact)).length / pitch_ms
        self.pitch = Flight(release, self.contact, g, self.pitch_s)
        far = [c + (e - c) * CFG["beyond"] for c, e in zip(self.contact, (CFG["passM"][0], pitcher_y, CFG["passM"][1]))]
        exit_ms = CFG["exitMph"] * CFG["mphToMs"]
        self.back = Flight(self.contact, far, g, (Vector(far) - Vector(self.contact)).length / exit_ms)
        H, a = CFG["homer"], math.radians(CFG["homer"]["deg"])
        r = H["ft"] * CFG["ftToM"]
        self.homer_way = (math.sin(a), math.cos(a))
        self.homer = Flight(self.contact, (r * math.sin(a), r * math.cos(a), H["endZ"]), g, H["seconds"])

    def hit(self, homer):
        return self.homer if homer else self.back

    def ball(self, tau, homer):
        return self.pitch.at(self.pitch_s + tau) if tau < 0 else self.hit(homer).at(tau)


def _trail(name, flight, radius):
    T = CFG["trail"]
    return draw.trail(name, flight.at, flight.seconds, T["samples"], radius, draw.glow(name, T))


def build(timing):
    baseball.field()
    lighting.stadium_day()
    pitcher_y = CFG["contact"][1] + CFG["pitcherFt"] * CFG["ftToM"]
    pitcher = baseball.Pitcher(pitcher_y - 0.35)         # his hand lets go just ahead of where he lands
    pitcher.pose(1.0)
    play = Play(pitcher.hand(), pitcher_y)
    print(f"54 ft takes {CFG['pitcherFt'] * CFG['ftToM'] / (CFG['exitMph'] * CFG['mphToMs']):.4f} s", flush=True)
    _park(play.homer_way)
    batter = baseball.Batter(play.contact, left_handed=True)
    baseball.catcher()

    ball = baseball.ball()
    M, T, S, G = CFG["marker"], CFG["trail"], CFG["splash"], CFG["measure"]
    marker = draw.sphere("marker", M["radiusM"], draw.glow("marker", M))
    trails = {True: _trail("homer", play.homer, T["homerM"]), False: _trail("comebacker", play.back, T["backM"])}
    ring = [(math.cos(2 * math.pi * i / 64), math.sin(2 * math.pi * i / 64), 0.0) for i in range(65)]
    splash = draw.tube("splash", ring, S["tubeM"] / S["radiusM"], draw.glow("splash", S))
    splash.location = play.homer.at(play.homer.seconds)
    line = [(play.contact[0], play.contact[1], G["liftM"]), (play.contact[0], pitcher_y, G["liftM"])]
    measure = draw.tube("measure", line, G["radiusM"], draw.glow("measure", G))

    clock = Track(timing, CFG["clock"])
    homer_spans = [timing.scene(s) for s in CFG["homerScenes"]]
    far_from = when(timing, ("word", "It flew", "record"))        # from here the ball is a marker in the sky
    landed = when(timing, ("end", "river", "record", 0.1))
    m = {k: when(timing, v) for k, v in CFG["measureWords"].items()}
    standing = Vector((0.0, pitcher_y, 0.0))
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"pitcher": lambda: standing})

    def glove(tau):
        """The late glove: up toward the ball's line once he has had time to react."""
        k = ease(progress(tau, CFG["reactS"], CFG["reactS"] + CFG["gloveS"]))
        if k > 0:
            up = standing + Vector(CFG["gloveAt"])
            pitcher.fig.reach("_l", lerp3(pitcher.fig.position("wrist_l"), up, k), CFG["glovePole"])

    def update(t):
        tau = clock.at(t)
        homer = any(a <= t < b for a, b in homer_spans)
        far = homer and t >= far_from
        pitcher.pose_at(play.pitch_s + tau, CFG["windupS"])
        if not homer:
            glove(tau)
        batter.pose(baseball.swing_progress(tau, 0.0, CFG["swingS"], 1.0))
        at = pitcher.hand() if play.pitch_s + tau < 0 else play.ball(tau, homer)
        ball.location, marker.location = (CFG["hide"], at) if far else (at, CFG["hide"])
        head = max(0.0, tau) / play.hit(homer).seconds
        tail = max(0.0, tau - T["lengthS"]["homer" if homer else "comebacker"]) / play.hit(homer).seconds
        for of_homer, tube in trails.items():
            on = of_homer == homer and tau > 0 and (far or not homer)
            draw.reveal(tube, tail if on else 0.0, min(1.0, head) if on else 0.0)
        k = progress(t, landed - 0.1, landed - 0.1 + S["seconds"]) if homer and t < homer_spans[0][1] else 0.0
        splash.scale = [lerp(0.0, S["radiusM"], ease(k))] * 3
        draw.reveal(measure, 0.0, ease(progress(t, m["from"], m["to"])) if t < m["off"] else 0.0)
        cam.update(t)

    curves = [*trails.values(), measure]
    rig.bake(timing, update, [(ball, ("location",)), (marker, ("location",)), (splash, ("scale",)), *cam.targets(),
                              *pitcher.fig.targets(), *batter.targets(), *[x for c in curves for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), far_from])
