"""sport-99-yards: the longest run possible from scrimmage, and the 10 men who made it.

The offence lines up on its own 1-yard line (light kit, attacking +X); the man the play was drawn
for leaves, and the runner behind him takes the ball. Where the runner is comes from one track, in
yards from his own goal line, that jumps down the field with the cuts, so every shot shows him at a
real sprint. A second, bigger runner does it again. The last shot runs back into the first."""
import math

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import ease, lerp
from lib.timing import progress
from sports import football

CFG = {
    "startYard": 1,
    "light": None, "dark": (0.05, 0.055, 0.07), "second": (0.30, 0.26, 0.20),      # neutral kits
    "runner": {"heightM": 1.80, "laneM": -0.75}, "secondHeightM": 1.91,
    # spots from the ball (metres: x downfield, y to the offence's left), and each man's pose
    "offence": {"lineX": -0.75, "lineY": [0.0, 1.35, -1.35, 2.7, -2.7, 4.05, -4.05], "wide": (-1.0, 14.0)},
    "defence": [(0.95, 0.7), (0.95, -2.1), (0.95, 2.6), (0.95, -3.4), (1.2, 5.2), (3.6, 2.0), (3.6, -1.9), (4.0, -5.6),
                (1.4, 13.6), (9.0, 5.5), (9.5, -4.5)],
    "passer": {"at": (-2.3, 0.05), "facing": (-0.75, -1.0), "reach": {"shoulder_r": (-58, 5, 0), "elbow_r": (-30, 0, 0)}},
    "missing": {"at": (-3.9, -0.75), "to": (-6.0, -25.5), "ringM": 0.8},
    "handoffX": -2.4,                       # the ball changes hands here
    "chasers": [{"behindM": 2.6, "sideM": 1.7}, {"behindM": 3.9, "sideM": -1.5}, {"behindM": 5.6, "sideM": 0.4}],
    "chaseFromYard": 8.0,                   # nobody chases him before he is through the line
    "run": [                                # yards from his own goal line, by the narration
        {"when": ("scene", "hook"), "v": 58.0},
        {"when": ("word", "How", "hook"), "v": 82.0, "hold": True},
        {"when": ("word", "How", "hook", 0.001), "v": -5.0, "cut": True},
        {"when": ("scene", "run"), "v": -5.0},
        {"when": ("word", "The 20", "run"), "v": 7.0, "hold": True},
        {"when": ("word", "The 20", "run", 0.001), "v": 18.0, "cut": True},
        {"when": ("word", "The 50", "run"), "v": 25.0, "hold": True},
        {"when": ("word", "The 50", "run", 0.001), "v": 46.0, "cut": True},
        {"when": ("sceneEnd", "run"), "v": 66.0, "hold": True},
        {"when": ("scene", "record"), "v": 90.0, "cut": True},
        {"when": ("end", "more", "record"), "v": 104.0},
        {"when": ("scene", "tie"), "v": 60.0, "cut": True},
        {"when": ("word", "And 100", "tie"), "v": 84.0, "hold": True},
        {"when": ("word", "And 100", "tie", 0.001), "v": -5.0, "cut": True},
        {"when": ("word", "So", "tie", -0.05), "v": 54.0, "cut": True},
        {"when": ("sceneEnd", "tie"), "v": 58.0},
    ],
    "celebrate": ("word", "more", "record"),
    "secondFrom": ("scene", "tie"), "secondTo": ("word", "And 100", "tie"),
    "leave": {"from": ("word", "misreads", "missing"), "to": ("word", "10", "missing", -0.1)},
    "gone": [("word", "How", "hook"), ("scene", "spot")],       # the hook shows the hole he left
    "ring": [{"from": ("word", "How", "hook", 0.3), "to": ("scene", "spot")}, {"from": ("word", "10", "missing"), "to": ("scene", "run")}],
    "line": {"from": ("word", "own", "spot"), "to": ("sceneEnd", "spot"), "off": ("scene", "missing")},
    "limit": {"from": ("word", "There", "tie"), "off": ("word", "So", "tie", -0.05)},
    "glow": {"color": (1.0, 0.72, 0.10), "strength": 5.0, "alpha": 0.95, "radiusM": 0.07, "liftM": 0.08},
    "red": {"color": (0.9, 0.03, 0.02), "strength": 1.2, "alpha": 0.5},
    "fStop": 8.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "runner", "eye": (6.4, -2.6, 1.15), "look": (-0.6, 0.15, 1.05), "fov": 36.0},
        {"when": ("word", "How", "hook"), "on": "runner", "eye": (4.8, -1.8, 1.10), "look": (-0.6, 0.15, 1.05), "fov": 38.0},
        {"when": ("word", "How", "hook", 0.001), "on": "ball", "eye": (-9.8, -4.6, 6.6), "look": (-2.2, 0.0, 0.0), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "ball", "eye": (-8.8, -3.6, 5.4), "look": (-2.8, -0.4, 0.2), "fov": 48.0},
        {"when": ("scene", "spot"), "on": "ball", "eye": (-11.0, 1.5, 3.2), "look": (6.0, 0.0, 1.0), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "spot"), "on": "ball", "eye": (-13.0, 2.0, 11.0), "look": (40.0, 0.0, 0.0), "fov": 44.0},
        {"when": ("scene", "missing"), "on": "ball", "eye": (-9.8, -8.5, 2.6), "look": (-3.6, -1.2, 0.9), "fov": 42.0, "cut": True},
        {"when": ("word", "misreads", "missing"), "on": "missing", "eye": (-5.2, 3.0, 2.0), "look": (0.0, -0.4, 0.95), "fov": 42.0},
        {"when": ("word", "off.", "missing"), "on": "missing", "eye": (-3.2, 5.6, 1.7), "look": (0.0, -1.0, 1.0), "fov": 40.0},
        {"when": ("word", "10", "missing"), "on": "ball", "eye": (-4.0, -11.0, 17.0), "look": (0.6, 1.0, 0.0), "fov": 46.0, "cut": True},
        {"when": ("scene", "run"), "on": "ball", "eye": (3.4, -8.4, 2.2), "look": (-2.4, -0.6, 0.9), "fov": 40.0, "cut": True},
        {"when": ("word", "The 20", "run"), "on": "ball", "eye": (9.0, -7.6, 1.7), "look": (4.2, -0.7, 1.0), "fov": 42.0},
        {"when": ("word", "The 20", "run", 0.001), "on": "runner", "eye": (1.5, -5.4, 1.3), "look": (-0.8, 0.2, 1.0), "fov": 40.0, "cut": True},
        {"when": ("word", "The 50", "run", 0.001), "on": "runner", "eye": (7.5, 1.6, 3.0), "look": (-1.2, 0.0, 0.8), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "run"), "on": "runner", "eye": (6.0, 2.4, 1.6), "look": (-1.0, 0.0, 0.95), "fov": 38.0},
        {"when": ("scene", "record"), "on": "goal", "eye": (8.5, 1.4, 1.2), "look": (-3.0, -0.7, 1.3), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "record"), "on": "goal", "eye": (9.8, 0.6, 1.6), "look": (2.0, -0.7, 1.3), "fov": 34.0},
        {"when": ("scene", "tie"), "on": "runner", "eye": (2.4, 5.8, 1.2), "look": (-0.6, 0.0, 1.05), "fov": 38.0, "cut": True},
        {"when": ("word", "And 100", "tie"), "on": "runner", "eye": (4.6, 4.2, 1.2), "look": (-0.6, 0.0, 1.05), "fov": 38.0},
        {"when": ("word", "And 100", "tie", 0.001), "on": "ball", "eye": (-3.4, -9.5, 8.5), "look": (-0.9, 0.4, 0.0), "fov": 40.0, "cut": True},
        {"when": ("word", "So", "tie", -0.05), "on": "runner", "eye": (6.8, -2.75, 1.16), "look": (-0.6, 0.15, 1.05), "fov": 35.6, "cut": True},
        {"when": ("sceneEnd", "tie"), "on": "runner", "eye": (6.4, -2.6, 1.15), "look": (-0.6, 0.15, 1.05), "fov": 36.0},
    ],
    "hide": (0.0, 0.0, -50.0),
}
AHEAD, BACK = (1.0, 0.0), (-1.0, 0.0)


def yard_x(yard):
    """The x of a yard line counted from the offence's own goal line (past 100: into the end zone)."""
    own, far = -football.goal_line_x(), football.goal_line_x()
    return lerp(own, far, yard / 100)


def _strip(name, x0, x1, y0, y1, mat):
    return mesh.mesh_object(name, [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 1, 2, 3)], mat, smooth=False)


def _still_players(ball_x):
    """The men who hold their stance: the offence's line and wide man, and the defence. The
    defenders the runner leaves behind at the snap are not the ones who chase him."""
    O, P = CFG["offence"], football.POSES
    spots = [((ball_x + O["lineX"], y), AHEAD, CFG["light"], P["set"]) for y in O["lineY"]]
    spots.append(((ball_x + O["wide"][0], O["wide"][1]), AHEAD, CFG["light"], P["stance"]))
    spots += [((ball_x + x, y), BACK, CFG["dark"], P["set"] if x < 1.3 else P["block"]) for x, y in CFG["defence"]]
    for i, (xy, way, kit, pose) in enumerate(spots):
        football.Player(f"still {i}", CFG["runner"]["heightM"] + 0.02 * (i % 5), kit).stand(xy, way, pose)


def build(timing):
    football.field(dome=True)
    lighting.indoor_arena(football.DOME_LIGHTS)
    ball_x, lane = yard_x(CFG["startYard"]), CFG["runner"]["laneM"]
    _still_players(ball_x)
    first = football.Player("runner", CFG["runner"]["heightM"], CFG["light"])
    second = football.Player("second runner", CFG["secondHeightM"], CFG["second"])
    passer = football.Player("passer", 1.90, CFG["light"])
    missing = football.Player("missing", 1.83, CFG["light"])
    chasers = [football.Player(f"chaser {i}", 1.82 + 0.03 * i, CFG["dark"]) for i in range(len(CFG["chasers"]))]
    ball = football.ball()

    G, M, L = CFG["glow"], CFG["missing"], CFG["leave"]
    gold = draw.glow("gold", G)
    spot = (ball_x + M["at"][0], M["at"][1])
    circle = [(spot[0] + M["ringM"] * math.cos(a), spot[1] + M["ringM"] * math.sin(a), G["liftM"])
              for a in (2 * math.pi * i / 48 for i in range(49))]
    ring = draw.tube("missing man", circle, G["radiusM"], gold)
    whole = draw.tube("99 yards", [(ball_x, lane, G["liftM"]), (yard_x(100), lane, G["liftM"])], G["radiusM"] * 2, gold)
    red = _strip("own end zone", -football.end_line_x(), yard_x(0), -football.DIMENSIONS["halfWidthM"], football.DIMENSIONS["halfWidthM"],
                 draw.glow("red", CFG["red"]))
    curves = [ring, whole]

    run = Track(timing, CFG["run"])
    at = {k: when(timing, CFG[k]) for k in ("celebrate", "secondFrom", "secondTo")}
    leave = [when(timing, L[k]) for k in ("from", "to")]
    gone = [when(timing, k) for k in CFG["gone"]]
    rings = [(when(timing, r["from"]), when(timing, r["to"])) for r in CFG["ring"]]
    line = {k: when(timing, v) for k, v in CFG["line"].items()}
    limit = {k: when(timing, v) for k, v in CFG["limit"].items()}
    here = {"runner": (0.0, 0.0, 0.0), "missing": (*spot, 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "runner": lambda: here["runner"], "missing": lambda: here["missing"], "ball": lambda: (ball_x, 0.0, 0.0), "goal": lambda: (yard_x(100), 0.0, 0.0)})

    def leaving(t):
        """How far the missing man has got to the sideline (0 in his place, 1 off the field)."""
        if gone[0] <= t < gone[1]:
            return 1.0
        return progress(t, *leave)

    def update(t):
        x = yard_x(run.at(t))
        here["runner"] = (x, lane, 0.0)
        is_second = at["secondFrom"] <= t < at["secondTo"]
        star, other = (second, first) if is_second else (first, second)
        waiting = x <= yard_x(-5.0) + 1e-6
        handed = x >= ball_x + CFG["handoffX"]
        if waiting:
            star.stand((x, lane), AHEAD, football.POSES["stance"])
        else:
            star.run((x, lane), AHEAD, x, tucked=ease(progress(x, ball_x + CFG["handoffX"] - 0.8, ball_x + CFG["handoffX"] + 0.4)),
                     amount=min(1.0, 0.3 + (x - yard_x(-5.0)) / 3.0))
        if at["celebrate"] - 0.3 <= t < at["secondFrom"]:
            k = ease(progress(t, at["celebrate"] - 0.3, at["celebrate"] + 0.2))
            up = {j: a for j, a in poses.CELEBRATE.items() if j.endswith("_r")}
            star.stand((x, lane), AHEAD, poses.onto(poses.onto(football.sprint(x / football.RUN["cycleM"]), football.POSES["tuck"], 1.0), up, k))
        other.stand((ball_x, 60.0), AHEAD, football.POSES["stance"])          # off the field, out of every shot

        P = CFG["passer"]
        passer.stand((ball_x + P["at"][0], P["at"][1]), P["facing"], poses.onto(football.POSES["stance"], P["reach"], 1.0))
        k = leaving(t)
        way = (M["to"][0] - M["at"][0], M["to"][1] - M["at"][1])
        length = math.hypot(*way)
        xy = (spot[0] + way[0] * k, spot[1] + way[1] * k)
        here["missing"] = (*xy, 0.0)
        if k <= 0:
            missing.stand(xy, AHEAD, football.POSES["stance"])
        else:
            missing.run(xy, (way[0] / length, way[1] / length), length * k, amount=0.75)
        chasing = x > yard_x(CFG["chaseFromYard"])
        for i, (c, spec) in enumerate(zip(chasers, CFG["chasers"])):
            if chasing:
                c.run((x - spec["behindM"], lane + spec["sideM"]), AHEAD, x + 1.3 * (i + 1))
            else:
                c.stand((ball_x + 30.0 + 2 * i, 20.0), BACK, football.POSES["stance"])
        football.point_ball(ball, *(star.tucked_ball() if handed else passer.held_ball()))

        draw.reveal(ring, 0.0, max(ease(progress(t, a, a + 0.4)) if t < b else 0.0 for a, b in rings))
        draw.reveal(whole, 0.0, ease(progress(t, line["from"], line["to"])) if t < line["off"] else 0.0)
        red.location = (0.0, 0.0, G["liftM"] * 0.4) if limit["from"] <= t < limit["off"] else CFG["hide"]
        cam.update(t)

    movers = [first, second, passer, missing, *chasers]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (red, ("location",)), *cam.targets(),
                              *[x for p in movers for x in p.targets()], *[x for c in curves for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(k["t"] for k in run.keys if k.get("cut")), *rings[0], *rings[1]])
