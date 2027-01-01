"""sport-pick-drop: a long fly going foul with the winning run on third, seen through the left fielder's own
eyes: catch it, or let it drop?

"Me" runs over the foul line under it and is the camera. Three takes on one clock (seconds from when the ball is at
glove height): caught, and the man on third tags up and scores; left to fall foul, and he has to stay; and
touched and dropped, but ruled a catch. Places in left field are (metres out along the foul line, metres into
foul ground) from the plate."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig, throwing
from lib.figure import Figure
from lib.motion import Bounce, Flight, ease, facing_deg, lerp, turn, unit
from lib.pov import Pov, riding
from lib.timing import progress
from sports import baseball

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
OUT, FOUL = (-math.sqrt(0.5), math.sqrt(0.5)), (-math.sqrt(0.5), -math.sqrt(0.5))           # along the left-field line, and across it into foul ground
THIRD = baseball.base_at(3)
WAIT = {"waist": (-4, 0, 0), "neck": (-14, 0, 0), "shoulder_l": (-60, -10, 0), "elbow_l": (-70, 0, 0), "shoulder_r": (-50, 10, 0), "elbow_r": (-76, 0, 0), "knee_l": (14, 0, 0), "knee_r": (14, 0, 0), "hip_l": (-10, 0, 0), "hip_r": (-10, 0, 0)}
CFG = {
    "gravityMs2": 9.81, "standsDeg": 236.0, "menM": 1.86,
    "fly": {"from": (0.0, 0.5, 1.0), "airS": 3.4, "restitution": 0.42, "grip": 0.55, "dropMs": (0.9, -1.0), "frontM": 1.5, "landGrip": 0.10, "landKeep": 0.24, "spinRadS": 14.0},
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 2.2, "alpha": 0.5, "radiusM": 0.04, "samples": 160, "behindBall": 0.015},
    "me": {"from": (82.0, -5.0), "at": (88.0, 3.0), "runS": (-3.3, -1.2), "turnS": (-1.5, -0.95), "reachS": (-0.95, -0.25), "pullS": (-0.42, -0.10), "lowerS": (0.15, 0.55), "ballInGlove": 0.62, "palmM": 0.06,
           "up": {**WAIT, "shoulder_l": (-122, 2, 0), "elbow_l": (-20, 0, 0), "shoulder_r": (-108, 8, 0), "elbow_r": (-40, 0, 0)},
           "away": {**WAIT, "neck": (6, 0, 0), "shoulder_l": (14, -34, 0), "elbow_l": (-46, 0, 0), "shoulder_r": (14, 34, 0), "elbow_r": (-46, 0, 0)},
           "hold": {**WAIT, "neck": (0, 0, 0), "shoulder_l": (-40, 4, 0), "elbow_l": (-80, 0, 0), "shoulder_r": (-40, -4, 0), "elbow_r": (-80, 0, 0)}},
    "run": {"eyeM": 1.66, "aheadM": 0.17, "bobM": 0.035}, "throwS": (0.55, 1.15), "throwAirS": 2.9,
    "runner": {"heightM": 1.84, "offM": 0.25, "goS": (0.06, 3.75), "pastM": 2.2, "joyS": (3.7, 4.1), "backS": (0.6, 1.1)},
    "team": [(-3.0, -1.3), (-4.2, -0.1)], "catcher": {"at": (0.55, 0.9)}, "fielder": (29.5, -2.4),
    "umpire": {"heightM": 1.86, "at": (70.0, 0.4), "callS": (0.35, 0.65), "pumpHz": 1.6,
               "foul": {**poses.STAND, "shoulder_l": (-168, -26, 0), "shoulder_r": (-168, 26, 0), "elbow_l": (-10, 0, 0), "elbow_r": (-10, 0, 0)},
               "out": {**poses.STAND, "shoulder_r": (-96, 12, 0), "elbow_r": (-96, 0, 0), "fingers_r": (80, 50, 0)}},
    "takes": [{"when": ("scene", "hook"), "play": "catch"}, {"when": ("word", "If it", "why"), "play": "drop"}, {"when": ("scene", "twist"), "play": "ruled"}, {"when": ("scene", "loop"), "play": "catch"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -3.4}, {"when": ("word", "Foul", "hook"), "v": -2.1}, {"when": ("word", "Pick", "hook"), "v": -1.1}, {"when": ("sceneEnd", "hook"), "v": -0.22}, {"when": ("sceneEnd", "count"), "v": -0.07},
        {"when": ("word", "caught", "wrong"), "v": 0.02}, {"when": ("word", "That is", "wrong"), "v": 0.4}, {"when": ("word", "But", "wrong", -0.01), "v": 0.9},
        {"when": ("word", "But", "wrong"), "v": 0.0, "cut": True}, {"when": ("word", "home, and", "wrong"), "v": 3.5}, {"when": ("sceneEnd", "wrong"), "v": 5.4},
        {"when": ("scene", "why"), "v": -1.6, "cut": True}, {"when": ("word", "touch it", "why"), "v": 0.02}, {"when": ("word", "If it", "why", -0.01), "v": 1.0},
        {"when": ("word", "If it", "why"), "v": -0.9, "cut": True}, {"when": ("word", "foul, he", "why"), "v": 0.2}, {"when": ("sceneEnd", "why"), "v": 1.3},
        {"when": ("scene", "again"), "v": -2.0, "cut": True}, {"when": ("word", "pull", "again"), "v": -0.45}, {"when": ("word", "let", "again"), "v": -0.08}, {"when": ("sceneEnd", "again"), "v": 0.35},
        {"when": ("word", "He goes", "win", -0.01), "v": 1.5}, {"when": ("word", "He goes", "win"), "v": 0.3, "cut": True}, {"when": ("sceneEnd", "win"), "v": 3.6},
        {"when": ("scene", "twist"), "v": -1.6, "cut": True}, {"when": ("word", "purpose", "twist"), "v": 0.25}, {"when": ("word", "said", "twist"), "v": 0.7}, {"when": ("sceneEnd", "twist"), "v": 3.2},
        {"when": ("scene", "loop"), "v": -3.3, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -0.4},
    ],
    "outside": [{"from": ("word", "But", "wrong"), "to": ("scene", "again")}, {"from": ("word", "He goes", "win"), "to": ("scene", "loop")}],
    "fStop": 11.0,
    "camera": [
        {"when": ("scene", "hook"), "lookOn": "ball", "look": (0, 0, 1.0), "fov": 24.0},
        {"when": ("word", "tied", "hook"), "lookOn": "runner", "look": (0, 0, 1.2), "fov": 15.0},
        {"when": ("word", "1 out", "hook", 0.5), "lookOn": "runner", "look": (0, 0, 1.2), "fov": 13.0},
        {"when": ("word", "Foul", "hook"), "lookOn": "under", "look": (0, 0, 0.0), "fov": 82.0},
        {"when": ("word", "Pick", "hook"), "lookOn": "ball", "look": (0, 0, -6.0), "fov": 74.0},
        {"when": ("sceneEnd", "hook"), "lookOn": "ball", "look": (0, 0, -1.4), "fov": 72.0},
        {"when": ("sceneEnd", "count"), "lookOn": "ball", "look": (0, 0, -0.3), "fov": 68.0},
        {"when": ("word", "caught", "wrong", 0.25), "lookOn": "glove", "look": (0, 0, 0.0), "fov": 80.0},
        {"when": ("word", "But", "wrong", -0.001), "lookOn": "glove", "look": (0, 0, 0.1), "fov": 74.0},
        {"when": ("word", "But", "wrong"), "eye": (3.6, -3.4, 1.9), "lookOn": "runner", "look": (0, 0, 1.0), "fov": 24.0, "cut": True},
        {"when": ("word", "home, and", "wrong"), "eye": (3.2, -3.4, 1.7), "lookOn": "runner", "look": (0, 0, 1.0), "fov": 50.0},
        {"when": ("sceneEnd", "wrong"), "eye": (2.6, -4.6, 1.6), "lookOn": "runner", "look": (-0.2, 0, 1.1), "fov": 58.0},
        {"when": ("scene", "why"), "on": "third", "eye": (3.0, -4.4, 2.0), "look": (-1.4, 3.0, 1.3), "fov": 46.0, "cut": True},
        {"when": ("word", "If it", "why", -0.001), "on": "third", "eye": (2.6, -4.0, 1.9), "look": (-1.2, 3.0, 1.3), "fov": 46.0},
        {"when": ("word", "If it", "why"), "eyeOn": "me", "eye": (3.4, -2.6, 1.7), "lookOn": "me", "look": (-0.2, 0.3, 1.25), "fov": 58.0, "cut": True},
        {"when": ("sceneEnd", "why"), "eyeOn": "me", "eye": (3.0, -2.2, 1.5), "lookOn": "me", "look": (0.0, 0.3, 0.95), "fov": 56.0},
        {"when": ("scene", "again"), "lookOn": "ball", "look": (0, 0, -6.0), "fov": 70.0, "cut": True},
        {"when": ("word", "pull", "again"), "lookOn": "ball", "look": (0, 0, -1.6), "fov": 82.0},
        {"when": ("word", "fall", "again"), "lookOn": "front", "look": (0.45, 0.5, 0.2), "fov": 88.0},
        {"when": ("sceneEnd", "again"), "lookOn": "front", "look": (0.5, 0.55, 0.3), "fov": 86.0},
        {"when": ("word", "ball", "win"), "lookOn": "umpire", "look": (0, 0, 1.3), "fov": 34.0},
        {"when": ("word", "He goes", "win", -0.001), "lookOn": "umpire", "look": (0, 0, 1.3), "fov": 28.0},
        {"when": ("word", "He goes", "win"), "on": "third", "eye": (-2.6, -4.6, 1.8), "look": (0.5, 0.5, 1.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "third", "eye": (-2.0, -4.0, 1.6), "look": (0.4, 0.4, 1.0), "fov": 44.0},
        {"when": ("scene", "twist"), "eyeOn": "me", "eye": (4.0, -3.0, 1.5), "lookOn": "me", "look": (0.0, 0.2, 1.5), "fov": 58.0, "cut": True},
        {"when": ("word", "purpose", "twist"), "eyeOn": "me", "eye": (3.2, -2.4, 1.4), "lookOn": "me", "look": (0.0, 0.2, 1.2), "fov": 56.0},
        {"when": ("word", "The umpires", "twist", -0.001), "eyeOn": "me", "eye": (3.0, -2.2, 1.4), "lookOn": "me", "look": (0.0, 0.2, 1.0), "fov": 56.0},
        {"when": ("word", "The umpires", "twist"), "on": "umpire", "eye": (-2.6, 2.6, 1.6), "look": (0.0, 0.0, 1.25), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "twist"), "on": "umpire", "eye": (-2.0, 2.1, 1.5), "look": (0.0, 0.0, 1.35), "fov": 46.0},
        {"when": ("scene", "loop"), "lookOn": "ball", "look": (0, 0, 1.0), "fov": 30.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "lookOn": "ball", "look": (0, 0, -1.8), "fov": 80.0},
    ],
}


def left(p):
    """A place in left field (out along the line, into foul ground) on the ground."""
    return (OUT[0] * p[0] + FOUL[0] * p[1], OUT[1] * p[0] + FOUL[1] * p[1])


def build(timing):
    baseball.field()
    baseball.outfield_stands(CFG["standsDeg"])
    lighting.stadium_day()
    F, M, N, U = (CFG[k] for k in ("fly", "me", "runner", "umpire"))
    start, here, plate = left(M["from"]), left(M["at"]), (0.0, 0.0)
    me, runner, umpire = Figure("me", CFG["menM"], BLUE), Figure("runner", N["heightM"], DARK), Figure("umpire", U["heightM"], GREY)
    baseball.dress(me, "pitcher")
    catcher, fielder = Figure("catcher", baseball.PLAYERS["catcher"]["height"], BLUE), Figure("third baseman", CFG["menM"], BLUE)
    baseball.dress(catcher, "catcher")
    baseball.dress(fielder, "pitcher")
    team = [Figure(f"team {i}", N["heightM"], DARK) for i in range(len(CFG["team"]))]
    baseball.dress(runner, "batter")
    ball, radius, state = baseball.ball(), baseball.DIMENSIONS["ballDiameterM"] / 2, {}
    g, metres, run_way = (0.0, 0.0, -CFG["gravityMs2"]), math.dist(start, here), unit(start, here)
    home_way, in_way = unit(THIRD, plate), unit(here, plate)

    def place(fig, xy, way, pose):
        fig.place((*xy[:2], 0.0), facing_deg(way))
        fig.pose(pose)
        fig.plant()

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def glove():
        wrist, tip = Vector(me.position("wrist_l")), Vector(me.fingertip("_l"))
        return wrist.lerp(tip, M["ballInGlove"]) + Vector((*in_way, 0.0)) * M["palmM"]

    def field(play, tau):
        """Me: under it at a run, the glove up; then it stays there, is pulled away, or lets the ball out."""
        k = progress(tau, *M["runS"])
        gone = metres * (k - 0.5 * max(0.0, k - 0.7) ** 2 / 0.3) / 0.85              # slowing over the last of it
        pace = 1 - ease(progress(k, 0.75, 1.0))
        xy, way = tuple(a + w * gone for a, w in zip(start, run_way)), turn(run_way, in_way, beat(M, "turnS", tau))
        state.update(way=way, metres=gone, still=1 - pace)
        pose = poses.mix(WAIT, poses.sprint(gone / poses.STRIDE_M), pace)
        pose = poses.mix(pose, M["up"], beat(M, "reachS", tau))
        if play == "catch" and tau > CFG["throwS"][0]:
            throwing.overhand(me, xy, in_way, progress(tau, *CFG["throwS"]))
            return
        pose = poses.mix(pose, M["away"], beat(M, "pullS", tau)) if play == "drop" else poses.mix(pose, M["hold"] if play == "catch" else M["away"], beat(M, "lowerS", tau))
        place(me, xy, way, pose)

    field("catch", 0.0)
    met = glove()
    front = tuple(a + w * F["frontM"] for a, w in zip(here, in_way))                     # where it lands when he lets it
    flies = {"catch": Flight(F["from"], met, g, F["airS"]), "ruled": Flight(F["from"], met, g, F["airS"]), "drop": Flight(F["from"], (*front, radius), g, F["airS"])}
    hard = [v + a * F["airS"] for v, a in zip(flies["drop"].v0, g)]
    lands = {"drop": Bounce((*front, radius), (hard[0] * F["landGrip"], hard[1] * F["landGrip"], -hard[2] * F["landKeep"]), radius, F["restitution"], F["grip"], CFG["gravityMs2"]),
             "ruled": Bounce(tuple(met), (*(w * F["dropMs"][0] for w in in_way), F["dropMs"][1]), radius, F["restitution"], F["grip"], CFG["gravityMs2"])}
    glow = draw.glow("trail", {k: CFG["trail"][k] for k in ("color", "strength", "alpha")})
    trail = draw.trail("trail", flies["catch"].at, F["airS"], CFG["trail"]["samples"], CFG["trail"]["radiusM"], glow)
    field("catch", CFG["throwS"][1])
    wrist, tip = Vector(me.position("wrist_r")), Vector(me.fingertip("_r"))
    home = Flight(wrist.lerp(tip, 0.7), (CFG["catcher"]["at"][0], CFG["catcher"]["at"][1] + 0.4, 1.0), g, CFG["throwAirS"])

    def the_ball(play, tau):
        if tau < 0:
            return flies[play].at(tau + F["airS"])
        if play != "catch":
            return lands[play].at(tau)
        if tau < CFG["throwS"][0]:
            return glove()
        if tau < CFG["throwS"][1]:
            return Vector(me.position("wrist_r")).lerp(Vector(me.fingertip("_r")), 0.7)
        return home.at(tau - CFG["throwS"][1])

    def running(play, tau):
        """The man on third: on the bag until the ball is touched, then home; or back to the bag when it drops foul."""
        line, goes = math.dist(THIRD, plate), play != "drop"
        k = progress(tau, *N["goS"]) if goes else 0.0
        gone = line * (0.35 * k * k + 0.65 * k) if k < 1 else line + min(N["pastM"], 5.0 * (tau - N["goS"][1]))
        at = tuple(a + w * (N["offM"] + gone) for a, w in zip(THIRD, home_way))
        ready = poses.mix(baseball.POSES["lead"], poses.STAND, 0.0 if goes else beat(N, "backS", tau))
        joy = beat(N, "joyS", tau) if goes else 0.0
        pose = poses.mix(ready, poses.sprint(gone / poses.STRIDE_M), min(1.0, 6.0 * k))
        place(runner, at, home_way, poses.mix(pose, poses.CELEBRATE, joy))
        for i, (man, spot) in enumerate(zip(team, CFG["team"])):
            place(man, spot, unit(spot, at), poses.mix(poses.STAND, poses.CELEBRATE, joy))
            man.root.location.z += 0.22 * abs(math.sin(5.0 * tau + i)) * joy

    def calling(play, tau):
        """The umpire on the line: both arms up for a foul ball, a fist for the out."""
        k = beat(U, "callS", tau)
        pump = 0.5 - 0.5 * math.cos(2 * math.pi * U["pumpHz"] * max(0.0, tau - U["callS"][1]))
        out = poses.mix(U["out"], {**U["out"], "shoulder_r": (-62, 12, 0), "elbow_r": (-72, 0, 0)}, pump)
        spot = left(U["at"])
        place(umpire, spot, unit(spot, here), poses.mix(poses.STAND, U["foul"] if play == "drop" else out, k))

    place(catcher, CFG["catcher"]["at"], unit(plate, here), {**baseball.POSES["lead"], "shoulder_l": (-80, 0, 0), "elbow_l": (-20, 0, 0)})
    third_man = left(CFG["fielder"])
    place(fielder, third_man, unit(third_man, here), poses.STAND)

    pov = Pov(timing, CFG, me, {"eyes": lambda: riding(me, state["way"], state["metres"], CFG["run"], state["still"]), "ball": lambda: tuple(ball.location), "glove": lambda: tuple(glove()), "front": lambda: (*front, 0.0),
                                "runner": lambda: (*runner.root.location[:2], 0.0), "third": lambda: (*THIRD, 0.0), "me": lambda: (*here, 0.0), "umpire": lambda: (*left(U["at"]), 0.0),
                                "under": lambda: tuple(a + w * 2.6 for a, w in zip((*me.root.location[:2], 0.0), (*unit((0, 0), (run_way[0] + in_way[0], run_way[1] + in_way[1])), 0.0)))})

    def update(t):
        play, tau = pov.now(t)
        field(play, tau)
        ball.location = the_ball(play, tau)
        ball.rotation_euler = (F["spinRadS"] * min(tau, 1.0), 0.0, 0.4 * F["spinRadS"] * min(tau, 1.0))
        draw.reveal(trail, 0.0, (tau + F["airS"]) / F["airS"] - CFG["trail"]["behindBall"] if -F["airS"] < tau < 0 else 0.0)
        running(play, tau)
        calling(play, tau)
        pov.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *draw.reveal_targets(trail), *pov.targets(), *[x for f in (me, runner, umpire, *team) for x in f.targets()]], cuts=pov.cuts())
