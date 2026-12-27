"""sport-one-point: the only way to end an NFL game with 1 point: a 2-point try that goes 98 yards the wrong way.

The other team (dark) tries from the 2-yard line at the +X end; the man with the ball runs back the whole
field (CFG["run"], yards from the +X goal line) and is brought down in his own end zone at the -X end."""
import math

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import ease, facing_deg
from lib.timing import progress
from sports import football

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.16, 0.17, 0.18)
AWAY, FWD = (-1.0, 0.0), (1.0, 0.0)
PRONE = {"hips": (84, 0, 0), "waist": (4, 0, 0), "neck": (-38, 0, 0), "shoulder_l": (-40, -12, 0), "elbow_l": (-100, 0, 0), "shoulder_r": (-128, 22, 0), "elbow_r": (-72, 0, 0),
         "hip_l": (-6, -8, 0), "hip_r": (-14, 8, 0), "knee_l": (10, 0, 0), "knee_r": (24, 0, 0)}
CFG = {
    "menM": 1.88, "refM": 1.84,
    "run": [
        {"when": ("scene", "hook"), "v": 64.0}, {"when": ("sceneEnd", "hook"), "v": 96.0},
        {"when": ("scene", "setup"), "v": 3.5, "cut": True}, {"when": ("scene", "chase"), "v": 4.0, "cut": True}, {"when": ("word", "The man", "chase"), "v": 5.0}, {"when": ("word", "Back", "chase"), "v": 22.0}, {"when": ("sceneEnd", "chase"), "v": 72.0},
        {"when": ("scene", "tackle"), "v": 92.0, "cut": True}, {"when": ("word", "own end", "tackle"), "v": 102.2},
        {"when": ("scene", "loop"), "v": 54.0, "cut": True}, {"when": ("sceneEnd", "loop"), "v": 64.0},
    ],
    "slowPerS": 1.2, "fastPerS": 5.0, "lookS": 0.06,          # yards a second: standing, and at a sprint
    "laneM": 1.2, "down": {"from": ("word", "own end", "tackle", -0.15), "s": 0.55, "slideYards": 1.2, "liftM": 0.10},
    # the men after him: how far behind (yards) and across (metres); the first one gets him
    "chasers": [(2.6, -0.5), (4.6, 1.6), (5.6, -2.2), (7.4, 0.4), (8.8, 2.8)], "catchYards": 0.75, "strideShift": 0.31,
    "grab": {"waist": (34, 0, 0), "neck": (-18, 0, 0), "shoulder_l": (-82, 20, 0), "shoulder_r": (-82, -20, 0), "elbow_l": (-40, 0, 0), "elbow_r": (-40, 0, 0),
             "hip_l": (-34, 0, 0), "knee_l": (46, 0, 0), "hip_r": (14, 0, 0), "knee_r": (26, 0, 0)},
    "lines": {"dark": 2.9, "blue": 1.7, "acrossM": (-4.4, -2.9, -1.4, 0.0, 1.4, 2.9, 4.4)},
    "scorer": {"at": (-3.5, 1.0), "mates": [(-4.6, -0.6), (-2.6, 2.4)]},      # the touchdown: places in the +X end zone
    # the referee's sign for a safety: palms together over his head
    "ref": {"at": (103.0, -2.6), "signal": {**poses.STAND, "shoulder_l": (-172, -15, 0), "shoulder_r": (-172, 15, 0), "elbow_l": (-8, 0, 0), "elbow_r": (-8, 0, 0), "fingers_l": (0, 10, 0), "fingers_r": (0, 10, 0)}, "s": 0.35},
    # 2025: a man takes the ball out of his end zone, and kneels 1 yard out
    "kneel": {"from": -3.0, "at": 0.9, "acrossM": 0.8, "goS": 1.5, "downS": 0.6,
              "pose": {"hip_r": (-88, 0, 0), "knee_r": (90, 0, 0), "hip_l": (6, 0, 0), "knee_l": (96, 0, 0), "ankle_l": (-60, 0, 0), "waist": (12, 0, 0), "neck": (6, 0, 0)}},
    "yard": {"look": {"color": (1.0, 0.72, 0.08), "strength": 4.0, "alpha": 0.95}, "radiusM": 0.05, "liftM": 0.05, "from": ("word", "1 yard", "close"), "growS": 0.4},
    "zone": {"look": {"color": (1.0, 0.05, 0.02), "strength": 0.9, "alpha": 0.42}, "liftM": 0.012,
             "spans": [(("scene", "hook"), ("scene", "normal")), (("scene", "tackle"), ("scene", "legal")), (("scene", "loop"), ("sceneEnd", "loop"))]},
    "takes": [
        {"when": ("scene", "hook"), "play": "run"}, {"when": ("scene", "normal"), "play": "score"}, {"when": ("scene", "setup"), "play": "score"}, {"when": ("word", "and goes", "setup"), "play": "line"},
        {"when": ("scene", "chase"), "play": "run"}, {"when": ("scene", "legal"), "play": "signal"}, {"when": ("scene", "close"), "play": "kneel"}, {"when": ("scene", "loop"), "play": "run"},
    ],
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "man", "eye": (-5.4, 2.6, 1.4), "look": (1.2, -0.1, 1.00), "fov": 46.0},
        {"when": ("sceneEnd", "hook"), "on": "man", "eye": (-4.4, 2.2, 1.2), "look": (1.0, -0.1, 1.05), "fov": 46.0},
        {"when": ("scene", "normal"), "on": "score", "eye": (-5.4, -2.2, 1.0), "look": (0.0, 0.0, 1.30), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "normal"), "on": "score", "eye": (-4.8, -1.0, 1.0), "look": (0.0, 0.0, 1.35), "fov": 46.0},
        {"when": ("scene", "setup"), "on": "score", "eye": (-4.6, 2.8, 1.2), "look": (0.0, 0.0, 1.30), "fov": 46.0, "cut": True},
        {"when": ("word", "and goes", "setup", -0.001), "on": "score", "eye": (-4.3, 2.4, 1.2), "look": (0.0, 0.0, 1.30), "fov": 46.0},
        {"when": ("word", "and goes", "setup"), "on": "man", "eye": (-7.5, 1.4, 2.6), "look": (4.0, -0.4, 0.7), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "on": "man", "eye": (-6.6, 1.2, 2.3), "look": (4.0, -0.4, 0.8), "fov": 46.0},
        {"when": ("scene", "chase"), "on": "man", "eye": (-5.0, -2.6, 1.3), "look": (0.8, 0.0, 1.05), "fov": 46.0, "cut": True},
        {"when": ("word", "Back", "chase", -0.001), "on": "man", "eye": (-5.4, -2.2, 1.3), "look": (0.9, 0.0, 1.00), "fov": 46.0},
        {"when": ("word", "Back", "chase"), "on": "man", "eye": (9.0, -9.0, 15.0), "look": (-1.5, 0.0, 0.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "chase"), "on": "man", "eye": (7.0, -9.0, 14.0), "look": (-1.5, 0.0, 0.0), "fov": 48.0},
        {"when": ("scene", "tackle"), "on": "man", "eye": (-4.8, 2.4, 1.2), "look": (0.9, 0.0, 1.00), "fov": 46.0, "cut": True},
        {"when": ("word", "own end", "tackle"), "on": "man", "eye": (-4.4, 2.4, 1.1), "look": (0.6, 0.0, 0.85), "fov": 46.0},
        {"when": ("word", "On that", "tackle"), "on": "man", "eye": (-3.8, 3.0, 1.3), "look": (0.4, 0.0, 0.45), "fov": 46.0},
        {"when": ("sceneEnd", "tackle"), "on": "man", "eye": (-3.4, 3.4, 1.8), "look": (0.4, 0.0, 0.40), "fov": 46.0},
        {"when": ("scene", "legal"), "on": "ref", "eye": (3.4, 1.6, 1.2), "look": (0.0, 0.0, 1.45), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "legal"), "on": "ref", "eye": (2.8, 1.2, 1.2), "look": (0.0, 0.0, 1.50), "fov": 42.0},
        {"when": ("scene", "close"), "on": "goal", "eye": (0.9, -5.2, 1.5), "look": (0.35, 0.8, 0.75), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "goal", "eye": (0.6, -3.8, 1.2), "look": (0.75, 0.8, 0.60), "fov": 44.0},
        {"when": ("scene", "loop"), "on": "man", "eye": (-6.0, 3.0, 1.5), "look": (1.3, -0.1, 1.00), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "man", "eye": (-5.4, 2.6, 1.4), "look": (1.2, -0.1, 1.00), "fov": 46.0},
    ],
    "away": (0.0, 60.0),
}


def _x(yards):
    """x of a place that many yards from the +X goal line (past 100: in the -X end zone; below 0: in the +X one)."""
    return football.yard_line_x(yards, 1)


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    P, D, YD = football.POSES, football.DIMENSIONS, football.YD
    N, L, S, R, K, Y, Z = (CFG[k] for k in ("down", "lines", "scorer", "ref", "kneel", "yard", "zone"))
    man = football.Player("man", CFG["menM"], DARK)
    chasers = [football.Player(f"chaser {i}", CFG["menM"] + 0.03 * (i % 3), BLUE) for i in range(len(CFG["chasers"]))]
    lines = [(football.Player(f"{side} line {i}", CFG["menM"] + 0.03 * (i % 3), kit), (_x(L[side]), y), way)
             for side, kit, way in (("dark", DARK, FWD), ("blue", BLUE, AWAY)) for i, y in enumerate(L["acrossM"])]
    ref, ball = Figure("referee", CFG["refM"], GREY), football.ball()
    xs, half = sorted((football.goal_line_x(-1), football.end_line_x(-1))), D["halfWidthM"]
    zone = mesh.mesh_object("his own end zone", [(x, y, Z["liftM"]) for x, y in ((xs[0], -half), (xs[1], -half), (xs[1], half), (xs[0], half))], [(0, 1, 2, 3)], draw.glow("zone", Z["look"]), smooth=False)
    goal = football.goal_line_x(-1)
    yard = draw.tube("1 yard", [(goal, K["acrossM"] - 0.7, Y["liftM"]), (goal + K["at"] * YD, K["acrossM"] - 0.7, Y["liftM"])], Y["radiusM"], draw.glow("yard", Y["look"]))
    run = Track(timing, CFG["run"])
    cuts = [k["t"] for k in run.keys if k.get("cut")]
    caught, tackled = when(timing, N["from"]), timing.scene("tackle")

    def put_away(*men):
        for i, one in enumerate(men):
            one.root.location = (CFG["away"][0] + 1.5 * i, CFG["away"][1], 0.0)

    def pace(t):
        """How fast he goes at t: 0 standing .. 1 at a sprint."""
        a = max([t - CFG["lookS"], *(c for c in cuts if c <= t)])
        b = min([t + CFG["lookS"], *(c - 1e-3 for c in cuts if c > t)])
        return ease(progress((run.at(b) - run.at(a)) / max(1e-6, b - a), CFG["slowPerS"], CFG["fastPerS"]))

    def running(t):
        """The man with the ball and everyone after him; in the end the first one brings him down."""
        yards, speed = run.at(t), pace(t)
        down = ease(progress(t, caught, caught + N["s"])) if tackled[0] <= t < tackled[1] else 0.0
        here = (_x(yards + N["slideYards"] * down), CFG["laneM"])
        metres = yards * YD
        if down > 0:
            man.stand(here, AWAY, poses.mix(poses.onto(poses.sprint(metres / poses.STRIDE_M), P["tuck"], 1.0), PRONE, down))
            man.fig.root.location.z += N["liftM"] * down
        else:
            man.run(here, AWAY, metres, tucked=1.0, amount=speed)
        near = ease(progress(t, caught - 0.9, caught)) if tackled[0] <= t < tackled[1] else 0.0
        for i, (one, (behind, across)) in enumerate(zip(chasers, CFG["chasers"])):
            gap = behind + (CFG["catchYards"] - behind) * near if i == 0 else behind * (1 - 0.35 * near)
            side = across * (1 - near) if i == 0 else across
            at, stride = (_x(yards + N["slideYards"] * down - gap), CFG["laneM"] + side), metres + CFG["strideShift"] * poses.STRIDE_M * i
            if i == 0 and near > 0:
                one.stand(at, AWAY, poses.mix(poses.mix(poses.sprint(stride / poses.STRIDE_M), CFG["grab"], near), {**PRONE, "shoulder_l": (-128, -22, 0), "elbow_l": (-60, 0, 0)}, down))
                one.fig.root.location.z += 2.2 * N["liftM"] * down
            else:
                one.run(at, AWAY, stride, amount=speed * (1 - down))
        put_away(ref)
        return man.tucked_ball()

    def score(t):
        """The touchdown before it: arms up in the +X end zone."""
        for i, (one, at) in enumerate(zip([man, *[m for m, *_ in lines[:2]]], [S["at"], *S["mates"]])):
            hop = 0.12 * abs(math.sin(2 * math.pi * 1.1 * t + 1.3 * i))
            one.stand((_x(at[0]), at[1]), (-1.0, -0.25), poses.CELEBRATE)
            one.fig.root.location.z += hop
        put_away(ref, *[c.fig for c in chasers])
        top = man.fig.position("wrist_r")
        return (top[0], top[1], top[2] + 0.17), (0.3, 1.0, 0.2)

    def line(t):
        """The 2-point try: both teams at the 2-yard line, the man with the ball behind his."""
        for one, at, way in lines:
            one.stand(at, way, P["block"])
        put_away(ref, *[c.fig for c in chasers])
        man.throw((_x(run.at(t) + 1.6), 0.3), FWD, 0.0)
        return man.held_ball()

    def signal(t):
        put_away(man.fig, *[c.fig for c in chasers])
        start = timing.scene("legal")[0]
        ref.place((_x(R["at"][0]), R["at"][1], 0.0), facing_deg((1.0, 0.35)))
        ref.pose(poses.mix(poses.STAND, R["signal"], ease(progress(t, start + 0.1, start + 0.1 + R["s"]))))
        ref.plant()
        return (*CFG["away"], 0.2), (1.0, 0.0, 0.0)

    def kneel(t):
        """Out of the end zone by 1 yard, then down on a knee."""
        put_away(ref, *[c.fig for c in chasers])
        s = t - timing.scene("close")[0]
        k = progress(s, 0.0, K["goS"])
        out = K["from"] + (K["at"] - K["from"]) * k
        down = ease(progress(s, K["goS"], K["goS"] + K["downS"]))
        at, metres = (goal + out * YD, K["acrossM"]), out * YD
        if down > 0:
            man.stand(at, FWD, poses.onto(poses.mix(P["stance"], K["pose"], down), P["tuck"], 1.0))
            low = min(man.fig.position(j)[2] for j in ("knee_l", "ankle_r"))
            man.fig.root.location.z += down * (0.07 - low)
        else:
            man.run(at, FWD, metres, tucked=1.0, amount=0.7 * (1 - 0.7 * k))
        return man.tucked_ball()

    pictures = {"run": running, "score": score, "line": line, "signal": signal, "kneel": kneel}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    spans, grows = [(when(timing, a), when(timing, b)) for a, b in Z["spans"]], when(timing, Y["from"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "man": lambda: (*man.fig.root.location[:2], 0.0), "score": lambda: (_x(S["at"][0]), S["at"][1], 0.0), "goal": lambda: (goal, 0.0, 0.0), "ref": lambda: (_x(R["at"][0]), R["at"][1], 0.0)})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        put_away(*[m.fig for m, *_ in lines])
        at, axis = pictures[play](t)
        football.point_ball(ball, at, axis)
        zone.hide_render = not any(a <= t <= b for a, b in spans)
        draw.reveal(yard, 0.0, ease(progress(t, grows, grows + Y["growS"])) if play == "kneel" else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (zone, ("hide_render",)), *cam.targets(), *draw.reveal_targets(yard), *ref.targets(), *[x for m in (man, *chasers, *(m for m, *_ in lines)) for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *cuts, *(b for _, b in spans)])
