"""sport-pick-run: strike 3 gets away from the catcher, seen through the batter's own eyes: walk away, or run?

"Me", in the third-base side's box, is the camera (his head is left out of the picture); every take is the same
low pitch and the same miss, on one clock (seconds from when the ball passes under the bat). In one he walks
off and is tagged; in the other he drops the bat and beats the throw to first. The runs go by CFG["run"]."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Bounce, Flight, ease, facing_deg, lerp
from lib.timing import progress
from sports import baseball

BLUE, DARK, NAVY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.03, 0.045, 0.09)
FIRST, BOX = baseball.base_at(1), baseball.PLAYERS["batter"]["at"]
WALK = {"waist": (4, 0, 0), "shoulder_l": (14, -8, 0), "shoulder_r": (-14, 8, 0), "elbow_l": (-20, 0, 0), "elbow_r": (-20, 0, 0), "hip_l": (-20, 0, 0), "knee_l": (10, 0, 0), "hip_r": (16, 0, 0), "knee_r": (18, 0, 0)}
CFG = {
    "gravityMs2": 9.81, "standsDeg": 196.0,
    # the pitch: low over the plate, under where he aims; past the mitt and off to the backstop side
    "pitch": {"aim": (0.02, 0.50, 0.92), "under": (0.03, 0.50, 0.40), "ms": 38.0, "windupS": 1.4, "swingS": 0.20, "releaseY": 16.6},
    "loose": {"mittAt": (0.42, -0.66, 0.14), "ms": (3.3, -1.5, 1.6), "restitution": 0.42, "grip": 0.72},
    "catcher": {"at": (0.06, -1.12), "dropS": (-0.12, 0.05), "lookS": (0.5, 0.9), "goS": (0.9, 2.1), "pickS": (2.1, 2.5), "standS": (2.5, 2.9), "shortM": 0.45,
                "low": {**baseball.POSES["catcher"], "hip_l": (-104, -34, 0), "hip_r": (-104, 34, 0), "waist": (40, 0, 0), "shoulder_l": (-40, 0, 0), "shoulder_r": (-30, 6, 0), "elbow_l": (-14, 0, 0), "elbow_r": (-30, 0, 0)},
                "pick": {"waist": (62, 0, 0), "neck": (-20, 0, 0), "hip_l": (-60, -8, 0), "knee_l": (74, 0, 0), "hip_r": (-34, 8, 0), "knee_r": (60, 0, 0), "shoulder_r": (-52, 0, 0), "shoulder_l": (-30, -14, 0), "elbow_l": (-30, 0, 0)},
                "carry": {**poses.STAND, "shoulder_r": (-30, 4, 0), "elbow_r": (-70, 0, 0), "shoulder_l": (-26, -8, 0), "elbow_l": (-60, 0, 0)},
                "tag": {**poses.STAND, "waist": (12, 0, 0), "shoulder_l": (-88, 10, 0), "elbow_l": (-14, 0, 0), "shoulder_r": (-64, -12, 0), "elbow_r": (-44, 0, 0), "hip_l": (-30, 0, 0), "knee_l": (30, 0, 0), "hip_r": (14, 0, 0)}},
    # walking off toward his dugout, on the third-base side, and where the catcher meets him
    "walk": {"to": (-6.2, -3.4), "startS": 1.0, "ms": 1.5, "strideM": 1.45, "turnS": (0.7, 1.4), "backS": (4.0, 4.4), "tagS": (4.35, 4.75), "chaseS": (2.9, 4.3), "gapM": 1.12},
    # out of the box and down the line: seconds to first base, and how his eyes ride
    "run": {"dropS": (0.22, 0.42), "turnS": (0.25, 0.6), "startS": 0.35, "toFirstS": 4.35, "pastM": 2.4, "eyeM": 1.70, "aheadM": 0.18, "bobM": 0.035},
    "batFall": {"at": (0.35, 0.9, 0.05), "turns": (1.3, 0.2, 1.9), "s": 0.55},
    # the first baseman stretches for a throw that comes too late, and the umpire there spreads his arms
    "baseman": {"at": (-0.60, 0.80), "stretchS": (3.7, 4.3), "ballS": (3.55, 4.62), "gloveM": (0.0, -0.02, 0.02),
                "stretch": {"waist": (26, 0, 0), "hip_l": (-62, 0, 0), "knee_l": (40, 0, 0), "hip_r": (28, 0, 0), "knee_r": (14, 0, 0), "shoulder_l": (-96, 0, 0), "elbow_l": (-6, 0, 0), "shoulder_r": (-10, 24, 0), "neck": (-14, 0, 0)}},
    "umpire": {"heightM": 1.86, "at": (4.7, 3.3), "safeS": (4.45, 4.75), "s": 0.2, "hz": 1.1,
               "safe": {**poses.STAND, "waist": (14, 0, 0), "shoulder_l": (-10, -88, 0), "shoulder_r": (-10, 88, 0), "elbow_l": (-4, 0, 0), "elbow_r": (-4, 0, 0), "knee_l": (18, 0, 0), "knee_r": (18, 0, 0), "hip_l": (-14, 0, 0), "hip_r": (-14, 0, 0)}},
    "plateUmpire": {"at": (-0.35, -2.35), "pose": {"waist": (34, 0, 0), "neck": (-24, 0, 0), "hip_l": (-44, -12, 0), "knee_l": (58, 0, 0), "hip_r": (-44, 12, 0), "knee_r": (58, 0, 0), "shoulder_l": (-28, -10, 0), "elbow_l": (-50, 0, 0), "shoulder_r": (-28, 10, 0), "elbow_r": (-50, 0, 0)}},
    "fielders": {"second": (2, (5.5, -2.5)), "short": (2, (-6.5, -4.0)), "third": (3, (1.8, 1.2))},
    "marks": {"look": {"color": (1.0, 0.70, 0.12), "strength": 5.0, "alpha": 0.92}, "radiusM": 0.10, "liftM": 0.10, "ringM": 1.5, "growS": 0.8},
    "spans": [{"mark": "ring", "from": ("word", "But look", "why", 0.4), "to": ("scene", "again")}, {"mark": "path", "from": ("word", "drop", "again"), "to": ("scene", "loop")}],
    "ringOn": "ball",
    "takes": [{"when": ("scene", "hook"), "play": "walk"}, {"when": ("scene", "again"), "play": "run"}, {"when": ("scene", "loop"), "play": "walk"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.40}, {"when": ("word", "at strike", "hook"), "v": -0.07}, {"when": ("word", "but you miss", "hook"), "v": -0.012}, {"when": ("word", "miss", "hook"), "v": 0.012}, {"when": ("word", "Pick", "hook"), "v": 0.25}, {"when": ("sceneEnd", "hook"), "v": 0.75}, {"when": ("sceneEnd", "count"), "v": 1.0},
        {"when": ("word", "The catcher", "wrong"), "v": 2.3}, {"when": ("word", "tags", "wrong"), "v": 4.6}, {"when": ("sceneEnd", "wrong"), "v": 5.3},
        {"when": ("scene", "why"), "v": -0.10, "cut": True}, {"when": ("word", "He never", "why"), "v": 0.25}, {"when": ("sceneEnd", "why"), "v": 0.85},
        {"when": ("scene", "again"), "v": -0.40, "cut": True}, {"when": ("word", "swing", "again"), "v": -0.05}, {"when": ("word", "This", "again"), "v": 0.03}, {"when": ("word", "drop", "again", -0.1), "v": 0.2}, {"when": ("word", "and run", "again"), "v": 0.45}, {"when": ("sceneEnd", "again"), "v": 1.8},
        {"when": ("word", "beat", "win"), "v": 3.0}, {"when": ("word", "and you are safe", "win"), "v": 4.4}, {"when": ("sceneEnd", "win"), "v": 5.9},
        {"when": ("scene", "twist"), "v": 0.6, "cut": True}, {"when": ("sceneEnd", "twist"), "v": 4.4},
        {"when": ("scene", "loop"), "v": -1.7, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -0.37},
    ],
    "outside": [{"from": ("scene", "twist"), "to": ("scene", "loop")}],            # while the camera is not his eyes, he has a head
    "fStop": 9.0,
    "camera": [
        {"when": ("scene", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, 0), "fov": 24.0},
        {"when": ("word", "at strike", "hook"), "eyeOn": "eyes", "eye": (0.16, 0.06, 0.08), "lookOn": "ball", "look": (0, -0.1, 0.05), "fov": 62.0},
        {"when": ("word", "but you miss", "hook"), "eyeOn": "eyes", "eye": (0.26, 0.10, 0.14), "lookOn": "plate", "look": (-0.05, 0.95, 0.45), "fov": 80.0},
        {"when": ("word", "miss", "hook"), "eyeOn": "eyes", "eye": (0.26, 0.10, 0.14), "lookOn": "plate", "look": (0.05, 0.42, 0.5), "fov": 80.0},
        {"when": ("word", "Pick", "hook"), "eyeOn": "eyes", "eye": (0.22, -0.30, 0.06), "lookOn": "ball", "look": (-0.5, 0, 0.35), "fov": 76.0},
        {"when": ("sceneEnd", "hook"), "eyeOn": "eyes", "eye": (0.22, -0.30, 0.06), "lookOn": "ball", "look": (-0.6, 0, 0.30), "fov": 62.0},
        {"when": ("sceneEnd", "count"), "eyeOn": "eyes", "eye": (0.22, -0.30, 0.06), "lookOn": "ball", "look": (-0.4, 0, 0.25), "fov": 54.0},
        {"when": ("word", "walked", "wrong", 0.3), "eyeOn": "eyes", "eye": (-0.12, -0.12, 0), "lookOn": "dugout", "look": (0, 0, 1.3), "fov": 76.0},
        {"when": ("word", "The catcher", "wrong", -0.2), "eyeOn": "eyes", "eye": (-0.12, -0.12, 0), "lookOn": "dugout", "look": (0, 0, 1.3), "fov": 76.0},
        {"when": ("word", "picks", "wrong"), "eyeOn": "eyes", "eye": (0.32, 0.05, 0.05), "lookOn": "catcher", "look": (0, 0, 0.8), "fov": 56.0},
        {"when": ("word", "tags", "wrong", -0.15), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "catcher", "look": (0, 0, 1.35), "fov": 84.0},
        {"when": ("sceneEnd", "wrong"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "catcher", "look": (0, 0, 1.45), "fov": 80.0},
        {"when": ("scene", "why"), "eyeOn": "eyes", "eye": (0.22, -0.30, 0.06), "lookOn": "catcher", "look": (0.5, 0, 0.3), "fov": 76.0, "cut": True},
        {"when": ("word", "He never", "why"), "eyeOn": "eyes", "eye": (0.22, -0.30, 0.06), "lookOn": "ball", "look": (-0.5, 0, 0.30), "fov": 64.0},
        {"when": ("sceneEnd", "why"), "eyeOn": "eyes", "eye": (0.22, -0.30, 0.06), "lookOn": "ball", "look": (-0.2, 0, 0.15), "fov": 40.0},
        {"when": ("scene", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, 0), "fov": 24.0, "cut": True},
        {"when": ("word", "swing", "again"), "eyeOn": "eyes", "eye": (0.16, 0.06, 0.08), "lookOn": "ball", "look": (0, -0.1, 0.05), "fov": 62.0},
        {"when": ("word", "This", "again"), "eyeOn": "eyes", "eye": (0.26, 0.10, 0.14), "lookOn": "plate", "look": (0.0, 0.60, 0.5), "fov": 80.0},
        {"when": ("word", "drop", "again"), "eyeOn": "eyes", "eye": (0.10, 0.12, 0.02), "lookOn": "bat", "look": (0.3, 0.1, 0.2), "fov": 80.0},
        {"when": ("word", "to first", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "first", "look": (0, 0, 0.9), "fov": 78.0},
        {"when": ("word", "beat", "win"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "first", "look": (0, 0, 0.75), "fov": 70.0},
        {"when": ("word", "and you are safe", "win", -0.3), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "first", "look": (0.5, 0.5, 0.7), "fov": 80.0},
        {"when": ("word", "safe", "win", 0.3), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "umpire", "look": (0, 0, 1.1), "fov": 72.0},
        {"when": ("sceneEnd", "win"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "umpire", "look": (0, 0, 1.15), "fov": 60.0},
        {"when": ("scene", "twist"), "eye": (-7.0, -12.5, 9.5), "look": (9.0, 13.0, 0.0), "fov": 62.0, "cut": True},
        {"when": ("sceneEnd", "twist"), "eye": (-4.5, -9.5, 8.5), "look": (10.5, 13.5, 0.0), "fov": 60.0},
        {"when": ("scene", "loop"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "pitcher", "look": (0, 0, 1.2), "fov": 20.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, 0), "fov": 24.0},
    ],
}


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    baseball.field()
    baseball.outfield_stands(CFG["standsDeg"])
    lighting.stadium_day()
    I, L, C, W, R, B, U, M = (CFG[k] for k in ("pitch", "loose", "catcher", "walk", "run", "baseman", "umpire", "marks"))
    pitcher = baseball.Pitcher(I["releaseY"], kit=DARK)
    me = baseball.Batter(I["aim"], kit=BLUE, wooden=True)
    at_bat = baseball.AtBat(pitcher, me, I["under"], I["ms"], I["windupS"], I["swingS"], CFG["gravityMs2"])
    catcher = Figure("catcher", baseball.PLAYERS["catcher"]["height"], DARK)
    baseball.dress(catcher, "catcher")
    baseman, umpire, plate = Figure("baseman", 1.90, DARK), Figure("umpire", U["heightM"], NAVY), Figure("plate umpire", U["heightM"], NAVY)
    baseball.dress(baseman, "pitcher")
    for name, (n, (dx, dy)) in CFG["fielders"].items():
        fig, base = Figure(name, 1.84, DARK), baseball.base_at(n)
        baseball.dress(fig, "pitcher")
        at = (base[0] + dx, base[1] + dy)
        fig.place((*at, 0.0), facing_deg(_unit(at, (0.0, 0.0))))
        fig.pose(baseball.POSES["lead"])
        fig.plant()
    ball, radius = baseball.ball(), baseball.DIMENSIONS["ballDiameterM"] / 2
    under, off = Vector(I["under"]), Vector(L["mittAt"])
    pass_s = (off - under).length / I["ms"]
    past = Flight(under, off, (0.0, 0.0, 0.0), pass_s)
    loose = Bounce(tuple(off), L["ms"], radius, L["restitution"], L["grip"], CFG["gravityMs2"])
    lies = Vector(loose.at(C["pickS"][0]))
    gold, z = draw.glow("gold", M["look"]), M["liftM"]
    circle = [(math.cos(2 * math.pi * i / 48), math.sin(2 * math.pi * i / 48), 0.0) for i in range(49)]
    marks = {"path": draw.tube("path", [(BOX[0], BOX[1], z), (FIRST[0], FIRST[1], z)], M["radiusM"], gold),
             "ring": draw.tube("ring", [(0.36 * x, 0.36 * y, 0.03) for x, y, _ in circle], 0.022, gold)}
    spans = [(s["mark"], when(timing, s["from"]), when(timing, s["to"])) for s in CFG["spans"]]
    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    outside = [(when(timing, k["from"]), when(timing, k["to"])) for k in CFG["outside"]]
    head, state = me.fig.head_parts(), {}
    box = (BOX[0], BOX[1])
    home_way, first_way, dugout = _unit(box, W["to"]), _unit(box, FIRST), (*W["to"], 0.0)
    line_m, facing_pitcher = math.dist(box, FIRST), (1.0, 0.0)

    def place(fig, xy, way, pose):
        fig.place((*xy[:2], 0.0), facing_deg(way))
        fig.pose(pose)
        fig.plant()

    def turn(a, b, k):
        """The direction k of the way round from a to b, the short way."""
        p, q = math.atan2(a[1], a[0]), math.atan2(b[1], b[0])
        d = (q - p + math.pi) % (2 * math.pi) - math.pi
        return (math.cos(p + d * k), math.sin(p + d * k))

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def swing_through(tau):
        """The pitch and the swing over it; the ball goes on under the bat, and loose behind the plate."""
        flying = at_bat.pose(tau)
        if flying is not None:
            return flying
        return past.at(tau) if tau < pass_s else loose.at(tau - pass_s)

    def bat_in(hand, along):
        me.bat.location = hand
        me.bat.rotation_euler = Vector((0.0, 0.0, 1.0)).rotation_difference(Vector(along)).to_euler()

    def walk_off(tau):
        """He turns for his dugout, the bat hanging from his hand; at the end he turns back to who tags him."""
        gone = W["ms"] * max(0.0, min(tau, W["chaseS"][1]) - W["startS"])
        xy = (box[0] + home_way[0] * gone, box[1] + home_way[1] * gone)
        step = math.sin(2 * math.pi * gone / W["strideM"])
        way = turn(turn(facing_pitcher, home_way, beat(W, "turnS", tau)), _unit(xy, state["catcher"]), beat(W, "backS", tau))
        place(me.fig, xy, way, poses.mix(poses.STAND, poses.mix(poses.mirror(WALK), WALK, 0.5 + 0.5 * step), beat(W, "turnS", tau)))
        bat_in(me.fig.position("wrist_r"), (0.25 * way[0], 0.25 * way[1], -0.95))

    def run_out(tau):
        """He lets the bat go and sprints down the line, over the base and on."""
        k = progress(tau, R["startS"], R["toFirstS"])
        metres = line_m * (0.35 * k * k + 0.65 * k) if k < 1 else line_m + min(R["pastM"], 5.5 * (tau - R["toFirstS"]))
        xy = (box[0] + first_way[0] * metres, box[1] + first_way[1] * metres)
        place(me.fig, xy, turn(facing_pitcher, first_way, beat(R, "turnS", tau)), poses.mix(poses.STAND, poses.sprint(metres / poses.STRIDE_M), beat(R, "turnS", tau)))
        state["metres"] = metres

    def drop_bat(tau, held_at, held_turn):
        F = CFG["batFall"]
        k = progress(tau, R["dropS"][0], R["dropS"][0] + F["s"])
        end = Vector((box[0], box[1], 0.0)) + Vector(F["at"])
        spot = Vector(held_at).lerp(end, k)
        spot.z = lerp(held_at[2], end.z, k * k)
        me.bat.location = spot
        me.bat.rotation_euler = [a + b * k for a, b in zip(held_turn, F["turns"])] if k < 1 else (math.pi / 2, 0.0, 1.1)

    def behind_the_plate(play, tau):
        """The catcher drops to block it, looks for it, goes after it, and tags me or throws."""
        spot, at = (lies.x, lies.y), C["at"]
        way = _unit(at, spot)
        near = (spot[0] - way[0] * C["shortM"], spot[1] - way[1] * C["shortM"])
        k = beat(C, "goS", tau)
        here = tuple(lerp(a, b, k) for a, b in zip(at, near))
        facing = turn((0.0, 1.0), way, beat(C, "lookS", tau))
        pose = poses.mix(baseball.POSES["catcher"], C["low"], beat(C, "dropS", tau))
        pose = poses.mix(pose, poses.sprint(math.dist(at, here) / poses.STRIDE_M), min(1.0, 4 * k))
        pose = poses.mix(poses.mix(pose, C["pick"], beat(C, "pickS", tau)), C["carry"], beat(C, "standS", tau))
        if tau > C["standS"][0] and play == "walk":
            gone = W["ms"] * (W["chaseS"][1] - W["startS"])
            meet = (box[0] + home_way[0] * gone, box[1] + home_way[1] * gone)
            back = _unit(near, meet)
            goal = (meet[0] - back[0] * W["gapM"], meet[1] - back[1] * W["gapM"])
            c = beat(W, "chaseS", tau)
            here = tuple(lerp(a, b, c) for a, b in zip(near, goal))
            facing = turn(way, back, beat(C, "standS", tau))
            moving = min(1.0, 5 * c) * (1.0 - ease(progress(c, 0.85, 1.0)))
            pose = poses.mix(poses.mix(pose, poses.sprint(math.dist(near, here) / poses.STRIDE_M), 0.7 * moving), C["tag"], beat(W, "tagS", tau))
        elif tau > C["standS"][0]:
            facing = turn(way, _unit(near, FIRST), beat(C, "standS", tau))
            pose = poses.mix(pose, C["tag"], ease(progress(tau, B["ballS"][0] - 0.25, B["ballS"][0])))
        place(catcher, here, facing, pose)
        state["catcher"] = here
        return Vector(catcher.position("wrist_l" if beat(W, "tagS", tau) > 0 and play == "walk" else "wrist_r"))

    def at_first(play, tau):
        """The man on the base, the throw to him, and the umpire's arms."""
        at = (FIRST[0] + B["at"][0], FIRST[1] + B["at"][1])
        reach = beat(B, "stretchS", tau) if play == "run" else 0.0
        place(baseman, at, _unit(at, (0.0, 0.0)), poses.mix(baseball.POSES["lead"], B["stretch"], reach))
        spot = (FIRST[0] + U["at"][0], FIRST[1] + U["at"][1])
        safe = ease(progress(tau, U["safeS"][0], U["safeS"][0] + U["s"])) if play == "run" else 0.0
        place(umpire, spot, _unit(spot, state["eyes"]) if play == "run" and tau > R["toFirstS"] - 0.6 else _unit(spot, FIRST), poses.mix(poses.STAND, U["safe"], safe))

    def eyes():
        if state["play"] == "run" and state["metres"] > 0.0:            # riding smoothly with the run, not shaking with his neck
            k = ease(progress(state["metres"], 0.0, 2.0))
            x, y, _ = me.fig.root.location
            ride = (x + first_way[0] * R["aheadM"], y + first_way[1] * R["aheadM"], R["eyeM"] + R["bobM"] * math.sin(4 * math.pi * state["metres"] / poses.STRIDE_M))
            return tuple(lerp(a, b, k) for a, b in zip(me.fig.eyes(), ride))
        return tuple(me.fig.eyes())

    at_bat.pose(R["dropS"][0])                                          # how he holds the bat when he lets it go
    held_at, held_turn = tuple(me.bat.location), tuple(me.bat.rotation_euler)
    place(plate, CFG["plateUmpire"]["at"], (0.0, 1.0), CFG["plateUmpire"]["pose"])

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        state.update(play=play, metres=0.0, eyes=me.fig.root.location[:2])
        seen = swing_through(tau)
        in_hand = behind_the_plate(play, tau)
        if play == "walk" and tau > W["turnS"][0]:
            walk_off(tau)
        elif play == "run" and tau > R["dropS"][0]:
            run_out(tau)
            drop_bat(tau, held_at, held_turn)
        at_first(play, tau)
        if tau < C["pickS"][1]:
            ball.location = seen
        elif play == "run" and tau > B["ballS"][0]:
            glove = Vector(baseman.position("wrist_l")) + Vector(B["gloveM"])
            k = progress(tau, *B["ballS"])
            start = state.setdefault("threw", in_hand.copy())
            ball.location = start.lerp(glove, k) + Vector((0.0, 0.0, 1.1 * math.sin(math.pi * k)))
        else:
            ball.location = in_hand
        ball.rotation_euler = (18.0 * min(tau, C["pickS"][0]), 7.0 * min(tau, C["pickS"][0]), 0.0)
        for name, tube in marks.items():
            shown = [ease(progress(t, a, a + M["growS"])) for n, a, b in spans if n == name and a <= t < b]
            draw.reveal(tube, 0.0, max(shown, default=0.0))
        marks["ring"].location = (*ball.location[:2], 0.0)
        hidden = not any(a <= t < b for a, b in outside)
        for part in head:
            part.hide_render = hidden
        cam.update(t)

    state.update(play="walk", metres=0.0, eyes=(0.0, 0.0), catcher=C["at"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"eyes": eyes, "ball": lambda: tuple(ball.location), "dugout": lambda: dugout, "plate": lambda: (0.0, 0.0, 0.0), "first": lambda: (*FIRST[:2], 0.0), "bat": lambda: tuple(me.bat.location),
                                                       "catcher": lambda: (*state["catcher"][:2], 0.0), "umpire": lambda: (*umpire.root.location[:2], 0.0), "pitcher": lambda: baseball.rubber_front()})
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *cam.targets(), *at_bat.targets(), *[(p, ("hide_render",)) for p in head], (marks["ring"], ("location",)),
                              *[x for f in (catcher, baseman, umpire) for x in f.targets()], *[x for c in marks.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(b for _, _, b in spans)])
