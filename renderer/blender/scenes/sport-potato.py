"""sport-potato: a catcher who throws a peeled potato past third base and keeps the ball.

The trick is one play on its own clock (seconds; 0 = the potato leaves his hand): the pitch, the throw, the
runner's way home, and the real ball waiting for him. Blue bats, dark fields; nobody bats in close-ups."""
import math

from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig, throwing
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp
from lib.nodes import material
from lib.timing import progress
from sports import baseball

BLUE, DARK, NAVY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.03, 0.045, 0.09)
CFG = {
    "menM": 1.82, "catcherM": 1.83, "umpireM": 1.80, "managerM": 1.76, "gravityMs2": 9.81,
    "potato": {"radiusM": 0.046, "shape": (1.0, 0.86, 1.24), "lumps": [((3.1, 1.7, 0.6), 0.055), ((-1.3, 4.2, 2.2), 0.04), ((2.4, -2.9, 5.1), 0.03)], "rings": 40, "segments": 56,
               "flesh": (0.80, 0.58, 0.20), "skin": (0.22, 0.11, 0.04), "skinScale": 26.0, "skinFrom": (0.63, 0.70), "rough": 0.42, "spinRadS": 13.0},
    "releaseY": 16.6, "mitt": (0.05, -0.45, 0.60), "pitchS": 0.60, "windupS": 1.0,
    "throw": {"at": (0.15, -0.55), "caughtS": -1.15, "riseS": (-1.05, -0.55), "startS": -0.62, "followS": 0.35, "to": (-31.0, 37.0, 0.05), "airS": 1.55, "palmM": 0.09},
    # the runner: his lead off third, when he goes, and how close to the plate he gets before he is met
    "runner": {"leadM": 2.8, "goS": 0.75, "homeS": 5.2, "stopM": 1.25},
    "tag": {"at": (-0.35, 0.55), "turnS": (1.2, 2.0), "reachS": (4.6, 5.1), "pose": {**poses.STAND, "waist": (16, 0, 0), "hip_l": (-22, -4, 0), "knee_l": (32, 0, 0), "hip_r": (-22, 4, 0), "knee_r": (32, 0, 0)},
            "show": (0.26, -0.40, 1.32), "elbow": (-0.7, 0.4, -0.7), "holdOutM": 0.11},
    # the potato and the ball side by side in his hands
    "show": {"at": (-6.5, -3.5), "faces": (0.25, -1.0), "hands": {"_r": (-0.13, -0.20, 0.70), "_l": (0.15, -0.19, 0.67)}, "elbows": {"_r": (-0.9, 0.2, -0.7), "_l": (0.9, 0.2, -0.7)}, "liftM": 0.045, "aheadM": 0.07,
             "body": {**poses.STAND, "neck": (22, 0, 0), "fingers_r": (22, 16, 0), "wrist_r": (0, 0, 180), "wrist_l": (0, 0, -180)}},
    "umpire": {"at": (2.4, -0.8), "s": 0.3, "safe": {**poses.STAND, "waist": (12, 0, 0), "shoulder_l": (-52, -72, 0), "shoulder_r": (-52, 72, 0), "elbow_l": (-6, 0, 0), "elbow_r": (-6, 0, 0),
                                                       "hip_l": (-18, -8, 0), "hip_r": (-18, 8, 0), "knee_l": (28, 0, 0), "knee_r": (28, 0, 0)}},
    "fired": {"manager": (-7.2, -3.0), "catcher": (-5.9, -3.7), "point": {**poses.STAND, "shoulder_r": (-86, 34, 0), "elbow_r": (-4, 0, 0), "fingers_r": (6, 40, 0), "waist": (4, 0, 8)}, "pointS": 0.35,
              "goesAt": ("word", "he loses", "price", -0.1), "ms": 1.1, "way": (0.75, -1.0)},
    # his number on a board in the outfield
    "number": {"text": "59", "at": (0.0, 47.0, 3.65), "boardM": (3.4, 0.12, 2.5), "digitsM": 1.45, "board": (0.03, 0.045, 0.09), "digits": {"color": (1.0, 0.93, 0.78), "strength": 1.3, "alpha": 1.0}, "man": (0.0, 45.0)},
    "rings": {"from": ("word", "Reading", "setup"), "to": ("scene", "plan"), "radiusM": 0.12, "ringM": 1.8, "liftM": 0.10, "growS": 0.3, "look": {"color": (1.0, 0.72, 0.08), "strength": 4.0, "alpha": 0.95}},
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.85, "radiusM": 0.05, "samples": 80, "fromS": 0.05},
    "fielders": {"first": (1, (-3.4, 0.6)), "second": (2, (4.5, 1.4)), "short": (2, (-6.5, 1.0)), "third": (3, (1.4, 1.8))},
    "takes": [
        {"when": ("scene", "hook"), "play": "trick"}, {"when": ("scene", "plan"), "play": "show"}, {"when": ("scene", "throw"), "play": "trick"}, {"when": ("scene", "call"), "play": "call"},
        {"when": ("scene", "price"), "play": "fired"}, {"when": ("scene", "close"), "play": "number"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -1.45}, {"when": ("word", "but you", "hook"), "v": -0.60}, {"when": ("word", "potato", "hook", 0.3), "v": 0.0}, {"when": ("word", "In 1987", "hook"), "v": 0.75}, {"when": ("word", "Did", "hook"), "v": 1.3},
        {"when": ("sceneEnd", "hook"), "v": 1.7},
        {"when": ("scene", "setup"), "v": -3.0, "cut": True}, {"when": ("scene", "throw"), "v": -2.3, "cut": True}, {"when": ("word", "He jumps", "throw"), "v": -1.05}, {"when": ("word", "potato", "throw"), "v": 0.0}, {"when": ("sceneEnd", "throw"), "v": 1.55},
        {"when": ("scene", "run"), "v": 0.8, "cut": True}, {"when": ("word", "But", "run"), "v": 3.6}, {"when": ("word", "real", "run"), "v": 5.0}, {"when": ("sceneEnd", "run"), "v": 5.6},
    ],
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "eye": (2.6, 2.9, 1.2), "look": (0.05, -0.7, 1.00), "fov": 44.0},
        {"when": ("word", "potato", "hook", 0.3), "eye": (2.4, 2.7, 1.3), "look": (0.0, -0.5, 1.30), "fov": 44.0},
        {"when": ("word", "In 1987", "hook", -0.001), "eye": (2.4, 2.8, 1.4), "look": (-0.2, -0.2, 1.45), "fov": 44.0},
        {"when": ("word", "In 1987", "hook"), "on": "potato", "eye": (0.55, -0.75, 0.10), "look": (0.0, 0.0, 0.0), "fov": 34.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "potato", "eye": (0.42, -0.60, 0.08), "look": (0.0, 0.0, 0.0), "fov": 34.0},
        {"when": ("scene", "setup"), "eye": (0.0, -24.0, 60.0), "look": (0.0, 19.0, 0.0), "fov": 54.0, "cut": True},
        {"when": ("word", "Reading", "setup", -0.001), "eye": (0.0, -20.0, 54.0), "look": (0.0, 19.0, 0.0), "fov": 54.0},
        {"when": ("word", "Reading", "setup"), "on": "third", "eye": (-3.0, 5.0, 1.9), "look": (2.0, -3.4, 0.6), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "on": "third", "eye": (-2.4, 4.4, 1.8), "look": (2.0, -3.4, 0.7), "fov": 46.0},
        {"when": ("scene", "plan"), "on": "show", "eye": (1.3, -2.5, 1.7), "look": (0.0, 0.0, 1.35), "fov": 40.0, "cut": True},
        {"when": ("word", "He hides", "plan", -0.001), "on": "show", "eye": (0.5, -1.5, 1.7), "look": (0.03, -0.30, 1.32), "fov": 32.0},
        {"when": ("word", "He hides", "plan"), "on": "show", "eye": (-0.7, -1.7, 1.6), "look": (0.05, -0.25, 1.28), "fov": 34.0, "cut": True},
        {"when": ("sceneEnd", "plan"), "on": "show", "eye": (-0.5, -1.4, 1.6), "look": (0.08, -0.28, 1.28), "fov": 34.0},
        {"when": ("scene", "throw"), "eye": (1.9, -4.2, 1.7), "look": (-0.6, 3.0, 1.15), "fov": 46.0, "cut": True},
        {"when": ("word", "potato", "throw", 0.2), "eye": (2.1, -4.0, 1.7), "look": (-1.8, 3.0, 1.60), "fov": 46.0},
        {"when": ("sceneEnd", "throw"), "eye": (2.2, -3.9, 1.7), "look": (-4.2, 4.6, 1.90), "fov": 46.0},
        {"when": ("scene", "run"), "on": "runner", "eye": (4.4, -2.6, 1.4), "look": (0.0, 0.0, 1.05), "fov": 40.0, "cut": True},
        {"when": ("word", "But", "run", -0.001), "on": "runner", "eye": (3.8, -3.4, 1.4), "look": (0.0, 0.0, 1.05), "fov": 40.0},
        {"when": ("word", "But", "run"), "eye": (2.5, 3.9, 1.4), "look": (-0.9, 0.9, 1.10), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "run"), "eye": (1.7, 3.1, 1.4), "look": (-0.65, 0.75, 1.15), "fov": 44.0},
        {"when": ("scene", "call"), "on": "umpire", "eye": (1.0, 3.9, 1.2), "look": (0.0, 0.0, 1.20), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "call"), "on": "umpire", "eye": (0.7, 3.4, 1.2), "look": (0.0, 0.0, 1.25), "fov": 42.0},
        {"when": ("scene", "price"), "on": "manager", "eye": (-1.4, -4.6, 1.5), "look": (0.65, -0.35, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "price"), "on": "manager", "eye": (-1.2, -4.9, 1.5), "look": (1.55, -0.9, 1.15), "fov": 46.0},
        {"when": ("scene", "close"), "on": "number", "eye": (2.6, -10.4, 1.3), "look": (0.0, 0.0, 2.10), "fov": 40.0, "cut": True},
        {"when": ("word", "For", "close"), "on": "number", "eye": (0.6, -9.2, 1.2), "look": (0.0, 0.0, 2.40), "fov": 40.0},
        {"when": ("sceneEnd", "close"), "on": "number", "eye": (0.0, -8.8, 1.2), "look": (0.0, 0.0, 2.45), "fov": 40.0},
    ],
    "away": (0.0, -60.0), "hide": (0.0, 0.0, -50.0),
}


def _way(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def potato():
    """A peeled potato: a lumpy egg, yellow, with a few bits of skin left on it."""
    P = CFG["potato"]

    def finish(g):
        spots = g.ramp((g.noise(g.coords(), P["skinScale"], 3, 0.5), "Factor"), [(P["skinFrom"][0], (0, 0, 0)), (P["skinFrom"][1], (1, 1, 1))])
        return g.principled(Base_Color=g.mix((spots, 0), P["flesh"] + (1,), P["skin"] + (1,)), Roughness=P["rough"])

    one = draw.sphere("potato", P["radiusM"], material("potato", finish), P["rings"], P["segments"])
    for v in one.data.vertices:
        n = v.co.normalized()
        swell = 1.0 + sum(size * math.sin(Vector(k).dot(n) + k[0]) for k, size in P["lumps"])
        v.co = Vector(c * s for c, s in zip(v.co * swell, P["shape"]))
    return one


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lighting.stadium_day()
    first, second, third = (baseball.base_at(n) for n in (1, 2, 3))
    W, N, G, H, U, X, B, R, T = (CFG[k] for k in ("throw", "runner", "tag", "show", "umpire", "fired", "number", "rings", "trail"))
    pitcher = baseball.Pitcher(CFG["releaseY"], kit=DARK)
    for name, (n, (dx, dy)) in CFG["fielders"].items():
        fig, base = Figure(name, CFG["menM"], DARK), baseball.base_at(n)
        baseball.dress(fig, "pitcher")
        at = (base[0] + dx, base[1] + dy)
        fig.place((*at, 0.0), facing_deg(_way(at, (0.0, 0.0))))
        fig.pose(baseball.POSES["lead"])
        fig.plant()
    batter = baseball.Batter((0.02, 0.50, 0.85), kit=BLUE)
    batter.pose(0.0)
    box = batter.fig.root.location.copy(), batter.bat.location.copy()
    man, runner = Figure("catcher", CFG["catcherM"], DARK), Figure("runner", CFG["menM"] + 0.04, BLUE)
    baseball.dress(man, "catcher")
    baseball.dress(runner, "batter")
    umpire, manager = Figure("umpire", CFG["umpireM"], NAVY), Figure("manager", CFG["managerM"], DARK)
    ball, spud = baseball.ball(), potato()
    g = (0.0, 0.0, -CFG["gravityMs2"])
    pitcher.pose(1.0)
    home_at = baseball.PLAYERS["catcher"]["at"]
    mitt = Vector((0.05, -0.38, 0.62))
    pitch = Flight(pitcher.hand(), mitt, g, CFG["pitchS"])
    aim = _way(W["at"], W["to"])

    def palm(fig, side="_r", out=W["palmM"]):
        """The middle of a hand: a little past the wrist toward the fingertips."""
        wrist, tip = Vector(fig.position(f"wrist{side}")), Vector(fig.fingertip(side))
        return wrist + (tip - wrist).normalized() * out

    throwing.overhand(man, W["at"], aim, 1.0)
    thrown = Flight(palm(man), W["to"], g, W["airS"])
    trail = draw.trail("the throw", thrown.at, W["airS"], T["samples"], T["radiusM"], draw.glow("trail", T))
    gold = draw.glow("gold", R["look"])
    circle = [(third[0] + R["ringM"] * math.cos(2 * math.pi * i / 48), third[1] + R["ringM"] * math.sin(2 * math.pi * i / 48), R["liftM"]) for i in range(49)]
    ring = draw.tube("runner on third", circle, R["radiusM"], gold)
    x, y, z = B["at"]
    board = mesh.box("number board", (x, y, z), B["boardM"], material("board", lambda gr: gr.principled(Base_Color=B["board"] + (1,), Roughness=0.4)))
    digits = draw.text("number", B["text"], B["digitsM"], (x, y - B["boardM"][1] / 2 - 0.02, z), draw.glow("digits", B["digits"]))
    line = _way(third, (0.0, 0.0))
    path_m = math.dist(third[:2], (0.0, 0.0))

    def gone(*figs):
        for i, fig in enumerate(figs):
            fig.place((CFG["away"][0] + 2.0 * i, CFG["away"][1], 0.0))

    def run_home(tau):
        """He holds near third, sees the throw go by, and trots in."""
        k = progress(tau, N["goS"], N["homeS"])
        metres = lerp(N["leadM"], path_m - N["stopM"], k)
        moving = ease(min(progress(k, 0.0, 0.08), 1.0 - progress(k, 0.94, 1.0)))
        runner.place((third[0] + line[0] * metres, third[1] + line[1] * metres, 0.0), facing_deg(line))
        runner.pose(poses.mix(baseball.POSES["lead"] if k <= 0 else poses.STAND, poses.sprint(metres / poses.STRIDE_M), 0.75 * moving))
        runner.plant()

    def crouch():
        man.place(home_at, 180.0)
        man.pose(baseball.POSES["catcher"])
        man.plant(home_at[2])
        man.reach("_l", mitt + Vector((0.0, -0.16, -0.02)), baseball.PLAYERS["catcher"]["poles"]["_l"])
        man.reach("_r", baseball.PLAYERS["catcher"]["free"], baseball.PLAYERS["catcher"]["poles"]["_r"])

    def in_mitt():
        return palm(man, "_l", 0.12)

    def trick(t, tau):
        """Pitch, catch, the wrong thing thrown, and the wait at the plate; returns the ball's and the potato's places."""
        gone(umpire, manager)
        run_home(tau)
        since = tau - W["caughtS"] + CFG["pitchS"]
        pitcher.pose_at(since, CFG["windupS"])
        if tau < W["riseS"][0]:
            crouch()
            at = pitcher.hand() if since < 0 else pitch.at(since) if since < CFG["pitchS"] else in_mitt()
            return at, CFG["hide"]
        if tau < G["turnS"][0]:
            rise = ease(progress(tau, *W["riseS"]))
            k = 0.0 if tau < W["startS"] else 1.0 + min(tau / -W["startS"], 0.0) if tau < 0 else 1.0 + 0.5 * progress(tau, 0.0, W["followS"])
            throwing.overhand(man, (lerp(home_at[0], W["at"][0], rise), lerp(home_at[1], W["at"][1], rise)), aim, k)
            if rise < 1:
                man.pose(poses.mix(baseball.POSES["catcher"], poses.STAND, rise))
                man.plant()
            return in_mitt(), palm(man) if tau < 0 else thrown.at(tau)
        turn = ease(progress(tau, *G["turnS"]))
        at = (lerp(W["at"][0], G["at"][0], turn), lerp(W["at"][1], G["at"][1], turn))
        man.place((*at, 0.0), facing_deg(_way(at, third)))
        man.pose(poses.mix(poses.STAND, G["pose"], turn))
        man.plant()
        frame = man.root.matrix_basis.copy()
        reach = ease(progress(tau, *G["reachS"]))
        chest = Vector(runner.position("neck")) - Vector((0.0, 0.0, 0.28))
        spot = (frame @ Vector((-G["show"][0], *G["show"][1:]))).lerp(chest - Vector((*line, 0.0)) * -0.22, reach)
        man.reach("_r", Vector(man.position("wrist_r")).lerp(spot, turn), frame.to_3x3() @ Vector(G["elbow"]))
        return palm(man, "_r", G["holdOutM"]), thrown.at(tau)

    def show(t, tau):
        """The potato in one hand, the real ball in the glove."""
        gone(umpire, manager)
        run_home(-3.0)
        man.place((*H["at"], 0.0), facing_deg(H["faces"]))
        man.pose({**H["body"], "head": (3.0 * math.sin(1.3 * t), 0.0, 5.0 * math.sin(0.7 * t))})
        man.plant()
        man.hands_to(H["hands"], H["elbows"])
        lift = Vector((0.0, 0.0, H["liftM"]))
        return in_mitt() + lift, palm(man) + lift

    def call(t, tau):
        """The umpire's arms go out: safe, the run counts."""
        gone(manager)
        run_home(9.0)
        trick_pose(5.6)
        since = when(timing, ("word", "No", "call"))
        umpire.place((*U["at"], 0.0), facing_deg((0.1, 1.0)))
        umpire.pose(poses.mix(poses.STAND, U["safe"], ease(progress(t, since, since + U["s"]))))
        umpire.plant()
        return palm(man, "_r", G["holdOutM"]), CFG["hide"]

    def trick_pose(tau):
        trick(0.0, tau)
        gone(manager)

    def fired(t, tau):
        """The manager points the way out, and he takes it."""
        gone(umpire)
        run_home(-3.0)
        start, leave = timing.scene("price")[0], when(timing, X["goesAt"])
        a, b = X["manager"], X["catcher"]
        manager.place((*a, 0.0), facing_deg(_way(a, b)))
        manager.pose(poses.mix(poses.STAND, X["point"], ease(progress(t, start + 0.2, start + 0.2 + X["pointS"]))))
        manager.plant()
        away = X["ms"] * max(0.0, t - leave)
        way = _way((0, 0), X["way"])
        turn = ease(progress(t, leave - 0.3, leave + 0.1))
        look = Vector(_way(b, a)).lerp(Vector(way), turn).normalized()
        man.place((b[0] + way[0] * away, b[1] + way[1] * away, 0.0), facing_deg(look))
        man.pose({**poses.mix(poses.STAND, poses.sprint(away / poses.STRIDE_M * 1.5), 0.42 * min(1.0, 3 * away)), "neck": (24, 0, 0)})
        man.plant()
        return CFG["hide"], CFG["hide"]

    def number(t, tau):
        """His number up in the outfield, and he waves under it."""
        gone(umpire, manager)
        run_home(-3.0)
        man.place((*B["man"], 0.0), 0.0)
        man.pose({**poses.STAND, "shoulder_r": (-150, 28 + 14 * math.sin(2 * math.pi * 0.9 * t), 0), "elbow_r": (-22, 0, 0)})
        man.plant()
        return CFG["hide"], CFG["hide"]

    pictures = {"trick": trick, "show": show, "call": call, "fired": fired, "number": number}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    clock = Track(timing, CFG["clock"])
    ring_from, ring_to = when(timing, R["from"]), when(timing, R["to"])
    shown = {"runner": lambda: (*runner.root.location[:2], 0.0), "potato": lambda: tuple(spud.location), "third": lambda: (*third[:2], 0.0), "show": lambda: (*H["at"], 0.0), "umpire": lambda: (*U["at"], 0.0),
             "manager": lambda: (*X["manager"], 0.0), "number": lambda: (*B["at"][:2], 0.0)}
    run_from = timing.scene("run")[0]
    close_up = when(timing, ("word", "In 1987", "hook")), timing.scene("hook")[1]
    cam = Camera(timing, CFG["camera"], CFG["fStop"], shown)

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        batter.fig.root.location, batter.bat.location = box if t < run_from else (CFG["hide"], CFG["hide"])
        board.hide_render = digits.hide_render = play != "number"
        in_close = close_up[0] <= t < close_up[1]
        ball.location, spud.location = show(t, tau) if in_close else pictures[play](t, tau)
        spin = CFG["potato"]["spinRadS"] * max(0.0, tau) if play == "trick" and not in_close else 0.6
        spud.rotation_euler = (spin, 0.4 * spin, 0.3)
        flying = play == "trick" and not in_close and T["fromS"] < tau < W["airS"] + 0.6
        draw.reveal(trail, T["fromS"] / W["airS"] if flying else 0.0, progress(tau, 0.0, W["airS"]) if flying else 0.0)
        draw.reveal(ring, 0.0, ease(progress(t, ring_from, ring_from + R["growS"])) if t < ring_to else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location",)), (spud, ("location", "rotation_euler")), *[(o, ("hide_render",)) for o in (board, digits)], *pitcher.fig.targets(), *batter.targets(), *cam.targets(), *draw.reveal_targets(trail), *draw.reveal_targets(ring),
                              *[x for f in (man, runner, umpire, manager) for x in f.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *close_up, ring_to, *(k["t"] for k in clock.keys if k.get("cut"))])
