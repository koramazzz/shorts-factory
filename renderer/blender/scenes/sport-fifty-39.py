"""sport-fifty-39: "Who scored 50 goals in 39 games?" A faceless skater carries the puck up the ice
with a chaser a stride behind, loops behind the net and, as the narration says "empty", snaps a
wrist shot into the empty net; the goal lamp lights. The camera tracks him low, rises over the rink
for the old record, drops to his skates, sits behind the shot, circles him while the clues land,
pushes in on him for the countdown, looks into the net for the reveal and pulls back for the close.

Every action is timed to the narration's words; the route, poses, framing and look are in CFG."""
import math

import bpy
from mathutils import Vector

from lib import camera, poses, rig
from lib.figure import PROPORTIONS, Figure
from lib.motion import Flight, ease, lerp, lerp3
from lib.path import Path
from lib.timing import progress
from sports import hockey

CFG = {
    "end": 1,                                   # the goal he scores on: +Y
    "skaters": {
        "attacker": {"height": 1.83, "jersey": (0.045, 0.05, 0.06), "pants": (0.012, 0.012, 0.014)},
        "chaser": {"height": 1.88, "jersey": (0.62, 0.62, 0.60), "pants": (0.012, 0.012, 0.014)},
    },
    # the attacker's route (rink metres): up the ice, round behind the net, out to the slot
    "route": [(-7.0, -27.0), (-6.5, -12.0), (1.5, 4.0), (8.0, 17.0), (9.0, 24.5), (5.5, 29.0), (0.0, 29.6),
              (-5.5, 29.0), (-9.0, 24.0), (-7.0, 19.5), (-3.6, 17.6), (-1.6, 17.3)],
    "glide": [(-1.6, 17.3), (1.5, 18.6), (5.0, 21.5), (7.0, 24.0)],
    "glideEase": 2.2,                           # how sharply he slows after the shot
    "chase": {"lagS": 1.1, "stopShortM": 6.0, "coastStride": 0.3},  # a stride behind, pulling up before the shot spot
    "strideHz": 1.25, "handleHz": 1.6, "handleDeg": 12.0,
    "stickDeg": {"carry": 28.0, "windup": 105.0, "release": 15.0},   # blade's lean left of facing
    "forehandDeg": -90.0,                       # the blade's forehand side, from its toe
    "lowerGrip": 0.36,                          # the left hand's place down the shaft (0 top, 1 heel)
    "elbowPole": (0.8, -0.6),                   # the left elbow points out (to his left) and down
    "puckGapM": 0.045,                          # puck centre in front of the blade face
    "turnToNetDeg": 55.0,                       # how far he turns toward the net as he shoots
    "words": {"windup": "the last", "release": "empty", "scene": "clue2"},
    "puckSpeedMs": 28.0, "gravity": (0.0, 0.0, -9.81), "netHitZ": 0.35, "settleS": 0.35,
    "poses": {
        "carry": {"hips": (25, 0, 0), "waist": (28, 0, 8), "neck": (-35, 0, 0), "hip_l": (-73, 0, 0), "knee_l": (72, 0, 0),
                  "ankle_l": (-22, 0, 0), "hip_r": (-73, 0, 0), "knee_r": (72, 0, 0), "ankle_r": (-22, 0, 0),
                  "shoulder_r": (-35, 0, -25), "elbow_r": (-55, 0, 0), "shoulder_l": (-55, 0, 10), "elbow_l": (-25, 0, 0)},
        "push_l": {"hip_l": (-45, -24, 0), "knee_l": (42, 0, 0), "ankle_l": (-5, 0, 0)},
        "windup": {"waist": (25, 0, 40), "shoulder_r": (-20, 0, -10), "elbow_r": (-70, 0, 0),
                   "shoulder_l": (-10, 0, 45), "elbow_l": (-20, 0, 0)},
        "follow": {"waist": (20, 0, -35), "shoulder_r": (-70, 0, -30), "elbow_r": (-20, 0, 0),
                   "shoulder_l": (-85, 0, -10), "elbow_l": (-5, 0, 0)},
        "glide": {"hips": (18, 0, 0), "waist": (22, 0, 0), "neck": (-28, 0, 0), "hip_l": (-55, 0, 0), "knee_l": (55, 0, 0),
                  "ankle_l": (-18, 0, 0), "hip_r": (-55, 0, 0), "knee_r": (55, 0, 0), "ankle_r": (-18, 0, 0),
                  "shoulder_r": (-60, 0, -20), "elbow_r": (-40, 0, 0), "shoulder_l": (-70, 0, 15), "elbow_l": (-15, 0, 0)},
    },
    "settleToGlideS": 1.2,
    "lampLagS": 0.25,                           # the goal judge's lamp comes on just after the puck lands
    "lampW": 400.0,
    # camera: one shot per scene; eye and aim are offsets from the shot's subject (skater, net or
    # ice: a fixed point), eye moving from "eye" to "eyeEnd" through the scene; or an orbit
    # round the subject: radius, height and angle (degrees from +X) from start to end; or behind the
    # subject on the line from the net (side: metres to its right), aiming part way toward the net
    "shots": {
        "hook": {"subject": "skater", "eye": (3.2, 7.5, 0.55), "eyeEnd": (2.4, 5.6, 0.45), "aim": (0.0, 0.0, 1.3), "fov": (38, 34)},
        "record": {"subject": "skater", "eye": (-16.0, -15.0, 13.0), "eyeEnd": (-11.0, -9.0, 17.0), "aim": (0.0, 5.0, 0.0), "fov": (44, 46)},
        "clue1": {"subject": "skater", "eye": (3.0, -6.0, 0.7), "eyeEnd": (-2.5, -5.5, 0.6), "aim": (0.0, 0.0, 1.3), "fov": (36, 34)},
        "clue2": {"subject": "skater", "behind": {"distance": (4.6, 3.6), "side": (-1.2, -0.8), "height": (1.6, 1.4)},
                  "aim": (0.0, 0.0, 1.5), "towardNet": 0.45, "fov": (42, 38)},
        "clue3": {"subject": "skater", "orbit": {"radius": (6.8, 6.2), "height": (1.2, 1.0), "deg": (250, 320)}, "aim": (0.0, 0.0, 1.5), "fov": (38, 36)},
        "ask": {"subject": "skater", "orbit": {"radius": (8.5, 7.0), "height": (0.5, 0.5), "deg": (135, 150)}, "aim": (0.0, 0.0, 1.5), "fov": (30, 28)},
        "reveal": {"subject": "net", "eye": (2.6, -8.5, 1.3), "eyeEnd": (1.9, -7.0, 1.1), "aim": (0.0, 1.0, 0.4), "fov": (46, 42)},
        "follow": {"subject": "ice", "point": (0.0, 12.0, 0.0), "eye": (12.0, -10.0, 12.0), "eyeEnd": (15.0, -20.0, 22.0), "aim": (0.0, 0.0, 0.0), "fov": (42, 44)},
    },
    "blendS": 0.7,                              # the camera glides from one shot to the next this long
    "fStop": 2.8,
}


def _turn(v, deg):
    a = math.radians(deg)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def _facing_deg(direction):
    """The figure's facing_deg for a heading (unit x, y): rest faces -Y."""
    return math.degrees(math.atan2(direction[0], -direction[1]))


class Skater:
    """A dressed figure with a stick, skating a route; its root height follows its bent legs."""

    def __init__(self, name, spec):
        self.fig = Figure(name, height=spec["height"], kit=spec["jersey"])
        hockey.dress(self.fig, spec["pants"])
        self.stick = hockey.Stick(name)
        self.ankle = PROPORTIONS["ankle"] * self.fig.h + hockey.skate_height()

    def set(self, xy, heading, pose, stick_deg):
        """Stand at xy facing heading (unit x, y) in pose; the stick, held at its top by the right
        hand, leans stick_deg left of heading and the left hand grips it lower down. Returns the
        blade's (heel, toe direction)."""
        f = self.fig
        f.place((xy[0], xy[1], 0.0), _facing_deg(heading))
        f.pose(pose)
        low = min(f.position("ankle_l")[2], f.position("ankle_r")[2])
        f.place((xy[0], xy[1], self.ankle - low))
        top = f.position("wrist_r")
        lean = _turn(heading, stick_deg)
        heel = self.stick.heel_toward(top, lean)
        self.stick.hold(top, heel, lean)
        grip = Vector(top).lerp(Vector(heel), CFG["lowerGrip"])
        out, down = CFG["elbowPole"]
        left = _turn(heading, 90.0)
        f.reach("_l", grip, (left[0] * out, left[1] * out, down))
        return heel, lean

    def targets(self):
        return self.fig.targets() + self.stick.targets()


def _stride(base, t, hz, amount=1.0):
    """The skating stride over a base pose: each leg in turn pushes out and back."""
    s = math.sin(2 * math.pi * hz * t) * amount
    push_l = CFG["poses"]["push_l"]
    pose = poses.mix(base, {**base, **push_l}, max(0.0, s))
    return poses.mix(pose, {**pose, **poses.mirror(push_l)}, max(0.0, -s))


def _blend(a, b, k):
    return poses.mix(a, {**a, **b}, k)


class Shot:
    """The camera's eye and aim for one scene."""

    def __init__(self, spec, span, subjects):
        self.spec, self.span, self.subjects = spec, span, subjects

    def at(self, t):
        s = self.spec
        k = ease(progress(t, *self.span))
        base = Vector(s["point"]) if s["subject"] == "ice" else Vector(self.subjects[s["subject"]]())
        if "behind" in s:
            b, net = s["behind"], Vector(self.subjects["net"]())
            back = (base - net).to_2d().normalized()
            right = Vector((back.y, -back.x))
            eye = base + (back * lerp(*b["distance"], k) + right * lerp(*b["side"], k)).to_3d() \
                + Vector((0.0, 0.0, lerp(*b["height"], k)))
        elif "orbit" in s:
            o = s["orbit"]
            a = math.radians(lerp(*o["deg"], k))
            r = lerp(*o["radius"], k)
            eye = base + Vector((r * math.cos(a), r * math.sin(a), lerp(*o["height"], k)))
        else:
            eye = base + Vector(lerp3(s["eye"], s["eyeEnd"], k))
        aim = (base + Vector(s["aim"])).lerp(Vector(self.subjects["net"]()), s.get("towardNet", 0.0))
        return eye, aim, lerp(*s["fov"], k)


def build(timing):
    hockey.rink()
    hockey.lights()
    end = CFG["end"]
    net_back = hockey.goal(end)
    hockey.goal(-end)
    lit, unlit, lamp = hockey.goal_lamp(end)
    puck = hockey.puck()
    attacker = Skater("attacker", CFG["skaters"]["attacker"])
    chaser = Skater("chaser", CFG["skaters"]["chaser"])
    focus = bpy.data.objects.new("focus", None)
    bpy.context.scene.collection.objects.link(focus)
    cam = camera.create(focus=focus, fstop=CFG["fStop"])

    W, P = CFG["words"], CFG["poses"]
    windup = timing.at(W["windup"], W["scene"])
    release = timing.at(W["release"], W["scene"])
    route, glide = Path(CFG["route"]), Path(CFG["glide"])
    speed = route.length / release
    shot_from = route.at(route.length)
    target = (net_back[0], net_back[1], CFG["netHitZ"])
    puck_r = hockey.DIMENSIONS["puckM"][1] / 2
    goal_line = end * hockey.goal_line_y()
    mouth = (0.0, goal_line, hockey.DIMENSIONS["goalHeightM"] / 2)
    state = {"flight": None, "landed": None}

    def attacker_at(t):
        if t <= release:
            s = speed * t
            return route.at(s), route.heading(s)
        k = 1 - (1 - min(1.0, (t - release) * speed / glide.length)) ** CFG["glideEase"]
        s = glide.length * k
        return glide.at(s), glide.heading(max(s, 0.05))

    def chaser_at(t):
        s = min(speed * max(0.0, t - CFG["chase"]["lagS"]), route.length - CFG["chase"]["stopShortM"])
        return route.at(s), route.heading(s)

    subjects = {
        "skater": lambda: [*attacker.fig.root.location[:2], 0.0],
        "net": lambda: mouth,
    }
    shots = [Shot(CFG["shots"][sid], timing.scene(sid), subjects) for sid in timing.scenes]
    starts = [timing.scene(sid)[0] for sid in timing.scenes]

    def camera_at(t):
        i = max(j for j, s in enumerate(starts) if s <= t + 1e-9)
        eye, aim, fov = shots[i].at(t)
        k = ease(progress(t, starts[i], starts[i] + CFG["blendS"])) if i else 1.0
        if k < 1.0:
            e0, a0, f0 = shots[i - 1].at(t)
            eye, aim, fov = e0.lerp(eye, k), a0.lerp(aim, k), lerp(f0, fov, k)
        return eye, aim, fov

    def attacker_pose(t, heading):
        S = CFG["stickDeg"]
        if t < windup:
            pose = _stride(P["carry"], t, CFG["strideHz"])
            deg = S["carry"] + CFG["handleDeg"] * math.sin(2 * math.pi * CFG["handleHz"] * t)
            return pose, deg, heading
        to_net = Vector((target[0], target[1])) - Vector(shot_from)
        to_net.normalize()
        turn = ease(progress(t, windup, release))
        face = Vector(heading).lerp(to_net, turn * CFG["turnToNetDeg"] / 90.0).normalized()
        if t < release:
            k = progress(t, windup, release)
            wind = ease(min(1.0, k / 0.6))
            sweep = ease(max(0.0, (k - 0.6) / 0.4))
            pose = _blend(_blend(P["carry"], P["windup"], wind), P["follow"], sweep)
            deg = lerp(lerp(S["carry"], S["windup"], wind), S["release"], sweep)
            return pose, deg, tuple(face)
        k = progress(t, release, release + CFG["settleToGlideS"])
        pose = _blend(_blend(P["carry"], P["follow"], 1.0), P["glide"], ease(k))
        return pose, S["release"], tuple(face.lerp(Vector(heading), ease(k)).normalized())

    def update(t):
        xy, heading = attacker_at(t)
        pose, deg, face = attacker_pose(t, heading)
        heel, lean = attacker.set(xy, face, pose, deg)
        mid = attacker.stick.blade_middle(heel, lean)
        fore = _turn(lean, CFG["forehandDeg"])
        on_blade = (mid[0] + fore[0] * CFG["puckGapM"], mid[1] + fore[1] * CFG["puckGapM"], puck_r)
        if t < release:
            puck.location = on_blade
        else:
            if state["flight"] is None:
                dist = (Vector(target) - Vector(on_blade)).length
                state["flight"] = Flight(on_blade, target, CFG["gravity"], dist / CFG["puckSpeedMs"])
            f = state["flight"]
            tau = t - release
            if tau <= f.seconds:
                puck.location = f.at(tau)
            else:
                k = ease(progress(tau, f.seconds, f.seconds + CFG["settleS"]))
                puck.location = (target[0], target[1], lerp(target[2], puck_r, k))
        cxy, cheading = chaser_at(t)
        stride = 1.0 if t < release else CFG["chase"]["coastStride"]
        chaser.set(cxy, cheading, _stride(P["carry"], t, CFG["strideHz"], stride), CFG["stickDeg"]["carry"])

        landed = release + state["flight"].seconds + CFG["lampLagS"] if state["flight"] else math.inf
        on = t >= landed
        lit.hide_render, unlit.hide_render = not on, on
        lamp.energy = CFG["lampW"] if on else 0.0

        eye, aim, fov = camera_at(t)
        focus.location = aim
        camera.aim(cam, list(eye), list(aim), fov)

    rig.bake(timing, update, [(puck, ("location",)), *attacker.targets(), *chaser.targets(),
                              (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)),
                              (focus, ("location",)), cam, cam.data])
