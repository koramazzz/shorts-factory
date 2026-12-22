"""sport-yellow-line: the first down line on TV, and why it never covers a player.

One play crosses the line in slow motion. The line itself comes and goes the way the script tells
it: absent on the real grass, drawn by the computer, painted over the men by mistake (the same strip,
pulled toward the lens until it lies in front of them), missing on snow, and back again."""
import math

from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import ease, lerp
from lib.nodes import material
from lib.timing import progress
from sports import football

LIGHT, DARK = None, (0.05, 0.055, 0.07)
CFG = {
    "lineYard": 42,                                       # yards from the offence's own goal line; it attacks +X
    "yellow": {"color": (1.0, 0.70, 0.02), "strength": 1.5, "alpha": 0.92, "widthM": 0.34, "liftM": 0.012, "growS": 0.45},
    # when the line shows: from .. to; with "over" it is painted over the players too
    "shows": [
        {"from": ("scene", "hook", -0.1), "to": ("word", "not", "draw")},
        {"from": ("word", "computer", "draw"), "to": ("scene", "map"), "grows": True},
        {"from": ("word", "every", "map"), "to": ("scene", "trick"), "grows": True},
        {"from": ("scene", "trick"), "to": ("word", "grass", "trick"), "over": True},
        {"from": ("word", "grass", "trick"), "to": ("scene", "snow")},
        {"from": ("word", "white", "snow"), "to": ("scene", "first"), "grows": True},
        {"from": ("scene", "first"), "to": ("sceneEnd", "loop", 1.0)},
    ],
    "overShare": 0.7,                                    # how near the men the wrong line is pulled: share of the way from the lens
    # the play, metres from where the line meets the middle of the field (x downfield, y to the left)
    "runner": {"heightM": 1.82, "laneM": -0.6, "ms": 7.2},
    "tacklers": [(-1.9, 1.5), (-3.2, -1.3), (-5.0, 0.5)],                      # behind the runner: x, y
    "pairs": [(0.05, 2.3), (-0.55, -2.9), (0.75, 4.4), (0.1, -5.2), (-1.0, 6.8)],   # where each block stands on the line
    "pairGapM": 0.42, "sway": {"m": 0.10, "hz": 0.45},
    "wide": [(4.5, 12.0, "dark"), (3.6, 12.6, "light"), (6.0, -11.5, "dark"), (5.1, -12.1, "light"),
             (11.0, 5.0, "dark"), (12.5, -4.0, "dark"), (-6.5, -1.6, "light"), (-7.5, 3.6, "light")],
    "gait": [                                             # the runner's place on X, by the narration
        {"when": ("scene", "hook"), "v": -2.6},
        {"when": ("sceneEnd", "hook"), "v": 1.9},
        {"when": ("scene", "draw"), "v": -5.0, "cut": True},
        {"when": ("sceneEnd", "draw"), "v": -1.6},
        {"when": ("scene", "camera"), "v": -7.0, "cut": True},
        {"when": ("sceneEnd", "camera"), "v": 3.0},
        {"when": ("scene", "map"), "v": -4.0, "cut": True},
        {"when": ("sceneEnd", "map"), "v": 0.0},
        {"when": ("scene", "trick"), "v": 0.12, "cut": True},
        {"when": ("word", "grass", "trick"), "v": 0.42},
        {"when": ("sceneEnd", "trick"), "v": 0.95},
        {"when": ("scene", "snow"), "v": -3.0, "cut": True},
        {"when": ("sceneEnd", "snow"), "v": 1.6},
        {"when": ("scene", "first"), "v": -30.0, "cut": True},
        {"when": ("scene", "loop"), "v": -3.3, "cut": True},
        {"when": ("sceneEnd", "loop"), "v": -2.6},
    ],
    # the TV camera on its stand beside the field, and the four edges of what it sees
    "tv": {"scene": "camera", "at": (-7.5, -20.0, 3.2), "body": (0.95, 0.42, 0.46), "lens": (0.62, 0.17), "hood": (0.16, 0.24, 0.20),
           "legM": 0.05, "legSpreadM": 0.75, "color": (0.035, 0.036, 0.04), "glass": (0.02, 0.05, 0.10),
           "beam": {"color": (0.25, 0.75, 1.0), "strength": 3.0, "alpha": 0.8, "radiusM": 0.022, "halfM": (2.7, 4.8), "growS": 0.5}},
    "map": {"color": (0.10, 0.65, 1.0), "strength": 3.5, "alpha": 0.9, "radiusM": 0.055, "liftM": 0.14, "everyYards": 5, "reachYards": 30,
            "from": ("word", "3D", "map"), "to": ("scene", "trick"), "growS": 0.7},
    "snow": {"scene": "snow", "color": (0.46, 0.50, 0.57), "rough": 0.85, "liftM": 0.006, "halfM": (62.0, 34.0), "bump": 0.35},
    "computers": {"scene": "first", "count": 8, "from": ("word", "8", "first", -0.1), "stepS": 0.12, "growS": 0.25, "at": (3.4, 0.0), "gapM": 1.05,
                  "case": (0.62, 0.62, 0.95), "screen": (0.50, 0.36), "caseColor": (0.42, 0.41, 0.37), "screenColor": (1.0, 0.72, 0.08), "screenStrength": 2.2},
    "fStop": 9.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "line", "eye": (6.4, -6.2, 2.0), "look": (-0.4, -0.2, 0.75), "fov": 42.0},
        {"when": ("sceneEnd", "hook"), "on": "line", "eye": (5.6, -4.8, 1.7), "look": (0.3, -0.3, 0.80), "fov": 42.0},
        {"when": ("scene", "draw"), "on": "line", "eye": (8.0, -9.5, 5.2), "look": (-0.8, 0.2, 0.3), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "draw"), "on": "line", "eye": (6.4, -8.6, 4.4), "look": (-0.4, 0.2, 0.3), "fov": 42.0},
        {"when": ("scene", "camera"), "on": "line", "eye": (-10.3, -24.0, 4.9), "look": (-4.2, -10.0, 1.9), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "camera"), "on": "line", "eye": (-9.6, -23.6, 4.8), "look": (-3.0, -10.0, 1.8), "fov": 46.0},
        {"when": ("scene", "map"), "on": "line", "eye": (-15.0, -17.0, 13.0), "look": (1.0, 0.0, 0.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "map"), "on": "line", "eye": (-9.0, -18.0, 11.5), "look": (0.6, 0.0, 0.0), "fov": 46.0},
        {"when": ("scene", "trick"), "on": "line", "eye": (2.7, -3.2, 0.95), "look": (0.15, -0.65, 0.42), "fov": 36.0, "cut": True},
        {"when": ("word", "grass", "trick", 0.5), "on": "line", "eye": (2.8, -3.2, 0.90), "look": (0.25, -0.65, 0.42), "fov": 36.0},
        {"when": ("sceneEnd", "trick"), "on": "line", "eye": (4.0, -4.2, 0.95), "look": (0.45, -0.7, 0.80), "fov": 38.0},
        {"when": ("scene", "snow"), "on": "line", "eye": (6.0, -6.6, 2.4), "look": (-0.3, 0.0, 0.70), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "snow"), "on": "line", "eye": (5.4, -5.2, 2.0), "look": (0.0, -0.1, 0.75), "fov": 42.0},
        {"when": ("scene", "first"), "on": "line", "eye": (12.6, -5.0, 3.1), "look": (2.6, 0.2, 0.5), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "first"), "on": "line", "eye": (11.8, -3.0, 2.8), "look": (2.6, 0.0, 0.5), "fov": 46.0},
        {"when": ("scene", "loop"), "on": "line", "eye": (6.6, -6.5, 2.1), "look": (-0.5, -0.2, 0.75), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "line", "eye": (6.4, -6.2, 2.0), "look": (-0.4, -0.2, 0.75), "fov": 42.0},
    ],
    "hide": (0.0, 0.0, -50.0), "parked": (0.0, 72.0),
}
UP, DOWN = (1.0, 0.0), (-1.0, 0.0)


def _tv_camera():
    """A broadcast camera looking along +X from the origin, on three legs; returns its turning part and all of it."""
    V = CFG["tv"]
    black = material("tv camera", lambda g: g.principled(Base_Color=V["color"] + (1,), Roughness=0.4, Coat_Weight=0.3))
    glass = material("tv lens", lambda g: g.principled(Base_Color=V["glass"] + (1,), Roughness=0.05, Coat_Weight=1.0))
    (bx, by, bz), (lens, r), (hx, hy, hz) = V["body"], V["lens"], V["hood"]
    parts = [mesh.box("tv body", (0, 0, 0), V["body"], black),
             mesh.box("tv hood", (bx / 2 + lens, 0, 0), (hx, 2 * hy, 2 * hz), black),
             mesh.box("tv finder", (-bx * 0.15, by * 0.75, bz * 0.55), (bx * 0.45, by * 0.5, bz * 0.5), black)]
    barrel = mesh.lathe("tv lens", [(0, 0), (0, r), (lens, r), (lens, 0)], 32, black)
    front = mesh.lathe("tv glass", [(0, 0), (0.004, r * 1.05), (0.02, 0)], 32, glass)
    for obj, x in ((barrel, bx / 2), (front, bx / 2 + lens + hx / 2)):
        obj.rotation_euler, obj.location = (0, math.pi / 2, 0), (x, 0, 0)
        parts.append(obj)
    head = parts[0]
    for obj in parts[1:]:
        obj.parent = head
    down = V["at"][2]
    legs = [draw.tube(f"tv leg {i}", [(0, 0, -bz / 2), (V["legSpreadM"] * math.cos(a), V["legSpreadM"] * math.sin(a), -down)], V["legM"], black)
            for i, a in enumerate(2 * math.pi * k / 3 for k in range(3))]
    return head, legs


def _computers(at):
    """The rack of computers as old beige boxes with lit screens, in two rows facing +X; each at the origin of its own place."""
    C = CFG["computers"]
    case = material("computer case", lambda g: g.principled(Base_Color=C["caseColor"] + (1,), Roughness=0.5))
    screen = draw.glow("computer screen", {"color": C["screenColor"], "strength": C["screenStrength"], "alpha": 1.0})
    (dx, dy, dz), (sw, sh) = C["case"], C["screen"]
    boxes = []
    for i in range(C["count"]):
        row, col = divmod(i, C["count"] // 2)
        box = mesh.box(f"computer {i}", (0, 0, dz / 2), C["case"], case)
        lit = mesh.box(f"screen {i}", (dx / 2 + 0.006, 0, dz * 0.68), (0.012, sw, sh), screen)
        lit.parent = box
        box.location = (at[0] - row * C["gapM"] * 1.1, at[1] + (col - (C["count"] // 2 - 1) / 2) * C["gapM"], row * 0.55)
        boxes.append(box)
    return boxes


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    line_x = lerp(-football.goal_line_x(), football.goal_line_x(), CFG["lineYard"] / 100)
    Y, RU, V, M, SN, C = (CFG[k] for k in ("yellow", "runner", "tv", "map", "snow", "computers"))
    half = football.DIMENSIONS["halfWidthM"]
    glow = draw.glow("yellow line", Y)
    strip = mesh.strip("yellow line", (0, -half), (0, half), Y["widthM"], 0.0, glow)
    strip.visible_shadow = strip.visible_diffuse = strip.visible_glossy = False      # it is on the video: it lights nothing
    at = lambda p, z=0.0: (line_x + p[0], p[1], z)
    shows = [{**s, "a": when(timing, s["from"]), "b": when(timing, s["to"])} for s in CFG["shows"]]

    # the field's 3D map: its yard lines and sidelines, lifted off the grass
    B = V["beam"]
    grid_mat, beam_mat = draw.glow("map", M), draw.glow("beam", B)
    yard, steps = 0.9144, range(-M["reachYards"], M["reachYards"] + 1, M["everyYards"])
    first = round((CFG["lineYard"] % M["everyYards"]) * yard, 4)
    grid = [draw.tube(f"map {n}", [(line_x - first + n * yard, -half, M["liftM"]), (line_x - first + n * yard, half, M["liftM"])], M["radiusM"], grid_mat)
            for n in steps]
    ends = (line_x - first - M["reachYards"] * yard, line_x - first + M["reachYards"] * yard)
    grid += [draw.tube(f"map side {s}", [(ends[0], s * y, M["liftM"]), (ends[1], s * y, M["liftM"])], M["radiusM"], grid_mat)
             for s in (-1, 1) for y in (half, football.DIMENSIONS.get("hashM", half / 3))]
    mapped = [when(timing, M[k]) for k in ("from", "to")]

    head, legs = _tv_camera()
    tv_at = Vector(at(V["at"][:2], V["at"][2]))
    corners = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
    beams = [draw.tube(f"beam {i}", [(0, 0, 0), (1, 0, 0)], B["radiusM"], beam_mat) for i in range(4)]

    white = material("snow", lambda g: g.principled(Base_Color=SN["color"] + (1,), Roughness=SN["rough"], Subsurface_Weight=0.1,
                                                    Normal=(g.bump((g.noise(g.coords(), 2.2, 5, 0.6), "Factor"), SN["bump"], 0.05), "Normal")))
    sx, sy = SN["halfM"]
    snow = mesh.mesh_object("snow", [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)], [(0, 1, 2, 3)], white, smooth=False)
    boxes, box_from = _computers(at(C["at"])), when(timing, C["from"])
    box_homes = [tuple(b.location) for b in boxes]

    kits = {"light": LIGHT, "dark": DARK}
    ball = football.ball()
    runner = football.Player("runner", RU["heightM"], LIGHT)
    tacklers = [football.Player(f"tackler {i}", 1.86, DARK) for i in range(len(CFG["tacklers"]))]
    pairs = [(football.Player(f"blocker {i}", 1.90, LIGHT), football.Player(f"rusher {i}", 1.90, DARK)) for i in range(len(CFG["pairs"]))]
    wide = [football.Player(f"wide {i}", 1.84, kits[kit]) for i, (_, _, kit) in enumerate(CFG["wide"])]
    gait = Track(timing, CFG["gait"])
    spans = {sid: timing.scene(sid) for sid in timing.scenes}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"line": lambda: at((0.0, 0.0))})

    def place_players(t, now):
        x = gait.at(t)
        on = now != C["scene"]
        runner.run(at((x, RU["laneM"])) if on else CFG["parked"], UP, x + 20.0, tucked=1.0)
        football.point_ball(ball, *runner.tucked_ball())
        for i, (man, (dx, dy)) in enumerate(zip(tacklers, CFG["tacklers"])):
            man.run(at((x + dx, RU["laneM"] + dy)) if on else (CFG["parked"][0] + 2 + i, CFG["parked"][1]), UP, x + 20.0 + 1.6 * (i + 1))
        for i, ((mine, his), (px, py)) in enumerate(zip(pairs, CFG["pairs"])):
            push = CFG["sway"]["m"] * math.sin(2 * math.pi * CFG["sway"]["hz"] * t + 1.7 * i)
            for man, side, way in ((mine, -1, UP), (his, 1, DOWN)):
                man.stand(at((px + push + side * CFG["pairGapM"], py)) if on else (CFG["parked"][0] - 2 - i, CFG["parked"][1] + side), way, football.POSES["block"])
        for i, (man, (px, py, _)) in enumerate(zip(wide, CFG["wide"])):
            look = (x - px, RU["laneM"] - py)
            man.stand(at((px, py)) if on else (CFG["parked"][0] + 8 + i, CFG["parked"][1]), look, football.POSES["stance"])

    def place_line(t):
        """The strip on the grass, or pulled toward the lens so that it lies over the men; grown from the middle."""
        show = next((s for s in shows if s["a"] <= t < s["b"]), None)
        if show is None:
            strip.location, strip.scale = CFG["hide"], (1, 1, 1)
            return
        k = ease(progress(t, show["a"], show["a"] + Y["growS"])) if show.get("grows") else 1.0
        home, share = Vector(at((0.0, 0.0), Y["liftM"])), CFG["overShare"] if show.get("over") else 1.0
        eye = cam.cam.location
        strip.location = eye + (home - eye) * share
        strip.scale = (share, share * max(k, 1e-3), share)

    def place_tv(t, now):
        shown = now == V["scene"]
        aim = Vector(at((gait.at(t), RU["laneM"]), 0.8))
        way = aim - tv_at
        head.location = tv_at if shown else CFG["hide"]
        head.rotation_euler = (0.0, -math.atan2(way.z, math.hypot(way.x, way.y)), math.atan2(way.y, way.x))
        for leg in legs:
            leg.location = tv_at if shown else CFG["hide"]
        side = Vector((-way.y, way.x, 0.0)).normalized()
        grown = ease(progress(t, spans[V["scene"]][0] + 0.3, spans[V["scene"]][0] + 0.3 + B["growS"]))
        w, h = B["halfM"]
        for beam, (a, b) in zip(beams, corners):
            to = (aim + side * a * w + Vector((0, 0, max(-aim.z + 0.05, b * h * 0.5)))) - tv_at
            beam.location = tv_at
            beam.rotation_euler = Vector((1.0, 0.0, 0.0)).rotation_difference(to.normalized()).to_euler()
            n = to.length * grown if shown else 0.0
            beam.scale = (n, 1.0, 1.0) if n > 0 else (0.0, 0.0, 0.0)

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        place_players(t, now)
        cam.update(t)
        place_line(t)
        place_tv(t, now)
        k = ease(progress(t, mapped[0], mapped[0] + M["growS"])) if t < mapped[1] else 0.0
        for g in grid:
            draw.reveal(g, 0.0, k)
        snow.location = (line_x, 0.0, SN["liftM"]) if now == SN["scene"] else CFG["hide"]
        for i, (box, home) in enumerate(zip(boxes, box_homes)):
            up = ease(progress(t, box_from + i * C["stepS"], box_from + i * C["stepS"] + C["growS"])) if now == C["scene"] else 0.0
            box.location, box.scale = (home, (up, up, up)) if up > 0 else (CFG["hide"], (1, 1, 1))

    men = [runner, *tacklers, *[m for pair in pairs for m in pair], *wide]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (strip, ("location", "scale")), (snow, ("location",)),
                              (head, ("location", "rotation_euler")), *[(leg, ("location",)) for leg in legs],
                              *[(b, ("location", "rotation_euler", "scale")) for b in beams], *[(b, ("location", "scale")) for b in boxes],
                              *cam.targets(), *[x for m in men for x in m.targets()], *[x for g in grid for x in draw.reveal_targets(g)]],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values()), *(s[k] for s in shows for k in ("a", "b") if s[k] < timing.total)])
