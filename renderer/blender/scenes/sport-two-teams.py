"""sport-two-teams: who got a hit for two teams, in two cities, on one day? A quiz.

An at-bat in the afternoon in a light kit, a trade in the middle of the game (he runs, a plane
crosses the sky), and an at-bat under the lights in a dark kit. The day turns to night by dimming
the sun and the sky; both men stand in the same box, one of them away from the field at a time."""
import math

import bpy
from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg
from lib.nodes import material
from lib.timing import progress
from sports import baseball

CFG = {
    "contact": (0.02, 0.50, 0.85), "pitchMs": 38.0, "windupS": 1.3, "swingS": 0.16, "gravityMs2": 9.81, "releaseShortM": 1.9,
    "dayKit": None, "nightKit": (0.17, 0.17, 0.19), "fielderKit": (0.22, 0.20, 0.16),
    # the two singles: degrees left of dead centre, how far (m), how long in the air
    "hits": {"day": {"deg": 11.0, "m": 58.0, "seconds": 1.9}, "night": {"deg": -14.0, "m": 55.0, "seconds": 1.8}},
    "clock": [
        {"when": ("scene", "hook"), "v": -0.35},
        {"when": ("word", "hit", "hook"), "v": 0.0},
        {"when": ("sceneEnd", "hook"), "v": 1.1},
        {"when": ("scene", "day"), "v": -1.4, "cut": True},
        {"when": ("word", "hit", "day"), "v": 0.0},
        {"when": ("sceneEnd", "day"), "v": 1.8},
        {"when": ("scene", "trade"), "v": -9.0, "cut": True},
        {"when": ("scene", "night"), "v": -1.4, "cut": True},
        {"when": ("word", "hit", "night"), "v": 0.0},
        {"when": ("sceneEnd", "night"), "v": 1.8},
        {"when": ("scene", "clue"), "v": -2.2, "cut": True},
        {"when": ("sceneEnd", "clue"), "v": -0.45},
        {"when": ("scene", "ask"), "v": -9.0, "cut": True},
        {"when": ("scene", "answer"), "v": 0.3, "cut": True},
        {"when": ("sceneEnd", "answer"), "v": 2.5},
        {"when": ("scene", "loop"), "v": -1.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "v": -0.35},
    ],
    "nightScenes": ("night", "clue", "ask", "answer"),
    "light": {"day": (4.4, 0.12), "night": (3.1, 0.018)},          # the sun lamp and the sky, by day and by night
    "leaving": {"scene": "trade", "from": (-14.0, 10.0), "speedMs": 6.4, "way": (0.55, -1.0), "heightM": 1.85},
    "plane": {"from": ("word", "flies", "trade", -0.5), "start": (-30.0, 150.0, 48.0), "way": (1.0, 0.12, 0.10), "speedMs": 34.0,
              "bodyM": (30.0, 1.9), "wingM": (30.0, 4.2, 0.35), "tailM": (10.0, 2.6, 0.3), "finM": (0.3, 3.4, 5.0),
              "color": (0.70, 0.71, 0.72)},
    "ball": {"color": (1.0, 0.92, 0.6), "strength": 8.0, "alpha": 1.0, "radiusM": 0.24, "growS": 0.4},
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 6.0, "alpha": 0.95, "radiusM": 0.05, "samples": 120, "fromS": 0.12},
    "ring": {"color": (1.0, 0.72, 0.10), "strength": 5.0, "alpha": 0.95, "radiusM": 0.03, "ringM": 0.85, "liftM": 0.42, "growS": 0.4,
             "from": ("word", "both", "clue"), "to": ("scene", "ask")},
    "fStop": 8.0,
    "camera": [
        {"when": ("scene", "hook"), "eye": (3.4, 2.0, 1.15), "look": (-0.75, 0.25, 1.50), "fov": 38.0},
        {"when": ("sceneEnd", "hook"), "eye": (2.7, 3.2, 1.00), "look": (-0.75, 0.25, 1.55), "fov": 40.0},
        {"when": ("scene", "day"), "eye": (-2.6, -5.6, 2.2), "look": (0.8, 10.0, 1.6), "fov": 40.0, "cut": True},
        {"when": ("word", "hit", "day"), "eye": (-2.4, -5.8, 2.3), "look": (1.4, 12.0, 2.0), "fov": 40.0},
        {"when": ("sceneEnd", "day"), "eye": (-1.6, -4.6, 3.8), "look": (8.5, 44.0, 2.0), "fov": 38.0},
        {"when": ("scene", "trade"), "on": "leaving", "eye": (3.4, -4.6, 1.2), "look": (0.0, 0.0, 1.10), "fov": 40.0, "cut": True},
        {"when": ("word", "flies", "trade", -0.5), "on": "leaving", "eye": (2.6, -4.0, 1.1), "look": (0.0, 0.0, 1.10), "fov": 40.0},
        {"when": ("word", "flies", "trade", -0.499), "eye": (0.0, 0.0, 2.0), "look": (-4.0, 92.0, 31.0), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "trade"), "eye": (0.0, 0.0, 2.0), "look": (10.0, 92.0, 33.0), "fov": 40.0},
        {"when": ("scene", "night"), "eye": (3.0, 3.6, 1.2), "look": (-0.75, 0.25, 1.40), "fov": 40.0, "cut": True},
        {"when": ("word", "hit", "night", 0.25), "eye": (2.8, 3.2, 1.1), "look": (-0.75, 0.25, 1.40), "fov": 40.0},
        {"when": ("word", "hit", "night", 0.251), "eye": (2.2, -6.0, 2.6), "look": (-6.0, 24.0, 1.6), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "night"), "eye": (1.2, -5.0, 3.8), "look": (-10.0, 40.0, 1.6), "fov": 40.0},
        {"when": ("scene", "clue"), "eye": (1.9, 12.2, 1.4), "look": (0.0, 18.2, 1.25), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "clue"), "eye": (1.3, 12.8, 1.2), "look": (0.0, 18.0, 1.40), "fov": 38.0},
        {"when": ("scene", "ask"), "eye": (2.6, 3.4, 0.8), "look": (-0.95, 0.2, 1.45), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "ask"), "eye": (1.3, 2.7, 1.0), "look": (-0.95, 0.2, 1.80), "fov": 40.0},
        {"when": ("scene", "answer"), "eye": (1.7, 4.2, 1.0), "look": (-0.9, 0.2, 1.35), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "answer"), "eye": (2.8, 4.0, 1.1), "look": (-0.9, 0.2, 1.40), "fov": 42.0},
        {"when": ("scene", "loop"), "eye": (3.8, 1.8, 1.2), "look": (-0.75, 0.25, 1.50), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "eye": (3.4, 2.0, 1.15), "look": (-0.75, 0.25, 1.50), "fov": 38.0},
    ],
    "away": (0.0, -60.0, -60.0),                          # where the man who is not batting is kept: under the ground
}


def _single(spec):
    a = math.radians(spec["deg"])
    end = (spec["m"] * math.sin(a), spec["m"] * math.cos(a), baseball.DIMENSIONS["ballDiameterM"] / 2)
    return Flight(CFG["contact"], end, (0.0, 0.0, -CFG["gravityMs2"]), spec["seconds"])


def _plane():
    """A plain airliner, nose along +Y, its parts parented to its body."""
    P = CFG["plane"]
    mat = material("plane", lambda g: g.principled(Base_Color=(*P["color"], 1), Roughness=0.35))
    length, r = P["bodyM"]
    body = mesh.capsule("plane", length, r, r, mat)
    for name, size, at in (("wings", P["wingM"], (0.0, 0.0, -0.4 * length)), ("tail", P["tailM"], (0.0, 0.0, -0.92 * length)),
                           ("fin", P["finM"], (0.0, 1.5 * r, -0.92 * length))):
        # the body hangs down its own -Z, so a part's chord lies along Z and its height along Y
        w, chord, thick = size
        part = mesh.box(f"plane {name}", at, (w, thick, chord), mat)
        part.parent = body
    way = Vector(P["way"]).normalized()
    body.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    return body, way


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lamps = lighting.stadium_day()
    sky = bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"]
    pitcher = baseball.Pitcher(baseball.rubber_front()[1] - CFG["releaseShortM"], kit=CFG["fielderKit"])
    batters = {part: baseball.Batter(CFG["contact"], kit=CFG[f"{part}Kit"]) for part in ("day", "night")}
    swing = {part: baseball.AtBat(pitcher, b, CFG["contact"], CFG["pitchMs"], CFG["windupS"], CFG["swingS"], CFG["gravityMs2"])
             for part, b in batters.items()}
    baseball.catcher()
    L, P, B, T, G = (CFG[k] for k in ("leaving", "plane", "ball", "trail", "ring"))
    leaver = Figure("leaver", L["heightM"], CFG["dayKit"])
    baseball.dress(leaver, "batter")
    luggage = baseball.bat(leaver.mats["accent"])
    plane, plane_way = _plane()
    ball = baseball.ball()
    far_ball = draw.sphere("far ball", B["radiusM"], draw.glow("far ball", B))
    singles = {part: _single(CFG["hits"][part]) for part in batters}
    trail_mat = draw.glow("trail", T)
    trails = {part: draw.trail(f"{part} hit", f.at, f.seconds, T["samples"], T["radiusM"], trail_mat) for part, f in singles.items()}
    mound = baseball.rubber_front()
    ring = draw.tube("pitcher", [(G["ringM"] * math.cos(a), mound[1] - 0.6 + G["ringM"] * math.sin(a), G["liftM"])
                                 for a in (2 * math.pi * i / 48 for i in range(49))], G["radiusM"], draw.glow("ring", G))

    clock = Track(timing, CFG["clock"])
    spans = {sid: timing.scene(sid) for sid in timing.scenes}
    takes_off, ring_s = when(timing, P["from"]), [when(timing, G[k]) for k in ("from", "to")]
    way = Vector(L["way"]).normalized()
    here = {"leaving": (*L["from"], 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"leaving": lambda: here["leaving"]})

    def leave(t):
        """He runs off the field with a bat in his hand."""
        gone = L["speedMs"] * (t - spans[L["scene"]][0])
        here["leaving"] = (L["from"][0] + way.x * gone, L["from"][1] + way.y * gone, 0.0)
        leaver.place(here["leaving"], facing_deg(way))
        leaver.pose({**poses.sprint(gone / poses.STRIDE_M), "fingers_r": (75, 45, 0)})
        leaver.plant()
        wrist, elbow = Vector(leaver.position("wrist_r")), Vector(leaver.position("elbow_r"))
        luggage.location = wrist + (wrist - elbow) * 0.25
        luggage.rotation_euler = Vector((0.0, 0.0, 1.0)).rotation_difference(-way.to_3d() + Vector((0.0, 0.0, 0.25))).to_euler()

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        part = "night" if now in CFG["nightScenes"] else "day"
        tau = clock.at(t)
        sun, glow = CFG["light"][part]
        for lamp in lamps:
            lamp.data.energy = sun
        sky.default_value = glow
        held = swing[part].pose(tau)
        for other, b in batters.items():
            if other != part or now == L["scene"]:
                b.fig.place(CFG["away"])
                b.bat.location = CFG["away"]
        flight = singles[part]
        ball.location = held or flight.at(tau)
        far_ball.location = CFG["away"] if held else flight.at(tau)
        far_ball.scale = [ease(progress(tau, 0.0, B["growS"]))] * 3
        for name, trail in trails.items():
            on = name == part and tau > T["fromS"]
            draw.reveal(trail, T["fromS"] / flight.seconds if on else 0.0, min(1.0, tau / flight.seconds) if on else 0.0)
        draw.reveal(ring, 0.0, ease(progress(t, ring_s[0], ring_s[0] + G["growS"])) if t < ring_s[1] else 0.0)
        if now == L["scene"]:
            leave(t)
        else:
            leaver.place(CFG["away"])
            luggage.location = CFG["away"]
        plane.location = Vector(P["start"]) + plane_way * P["speedMs"] * max(0.0, t - takes_off) if now == L["scene"] else CFG["away"]
        cam.update(t)

    curves = [*trails.values(), ring]
    rig.bake(timing, update, [(ball, ("location",)), (far_ball, ("location", "scale")), (plane, ("location",)),
                              (luggage, ("location", "rotation_euler")), *cam.targets(), *pitcher.fig.targets(),
                              *[x for b in batters.values() for x in b.targets()], *leaver.targets(),
                              *[(lamp.data, ("energy",)) for lamp in lamps], (sky, ("default_value",)),
                              *[x for c in curves for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values())])
