"""sport-pick-swat: a long throw on 4th down, seen through the defender's own eyes: catch it, or knock it down?

"Me" waits at his own 5 and is the camera (his head is left out of the picture); the quarterback, just behind
his line at the 40, throws him the same ball every time. Takes on one clock (seconds from when the ball reaches
him): the catch and the tackle, the swat, and a run back past the 40. A camera above the field shows the yards."""
import math

from mathutils import Vector

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Bounce, Flight, ease, facing_deg, lerp
from lib.timing import progress
from sports import football

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
OUT, HOME = (1.0, 0.0), (-1.0, 0.0)                 # downfield, away from his own goal; and back toward it
P = football.POSES
READY = {**P["stance"], "shoulder_l": (-62, -8, 0), "shoulder_r": (-62, 8, 0), "elbow_l": (-62, 0, 0), "elbow_r": (-62, 0, 0), "fingers_l": (10, 22, 0), "fingers_r": (10, 22, 0)}
CATCH = {**READY, "shoulder_l": (-116, -12, 0), "shoulder_r": (-116, 12, 0), "elbow_l": (-24, 0, 0), "elbow_r": (-24, 0, 0)}
SUPINE = {"hips": (-80, 0, 0), "waist": (14, 0, 0), "neck": (30, 0, 0), "hip_l": (-34, -8, 0), "knee_l": (52, 0, 0), "hip_r": (-18, 8, 0), "knee_r": (30, 0, 0), **P["tuck"],
          "shoulder_r": (-20, 38, 0), "elbow_r": (-30, 0, 0)}
CFG = {
    "gravityMs2": 9.81, "menM": 1.88,
    "yards": {"me": 5.0, "line": 40.0, "passer": 47.0}, "airS": 2.45,
    # he is up off the ground around the catch; the ball sits this far beyond his palms
    "jump": {"m": 0.28, "s": (-0.32, 0.34)}, "beyondPalmM": 0.05,
    "catch": {"reach": (-0.85, -0.38), "tuck": (0.02, 0.38), "fall": (0.55, 1.05), "backM": 0.55, "liftM": 0.13},
    "swat": {"reach": (-0.80, -0.30), "cock": (-0.45, -0.14), "hit": (-0.14, 0.02), "through": (0.02, 0.22), "rest": (0.35, 0.80), "ballMs": (2.2, 0.55, -4.6), "restitution": 0.50, "grip": 0.65,
             "up": {**READY, "shoulder_r": (-172, 10, 0), "elbow_r": (-38, 0, 0), "shoulder_l": (-84, -6, 0), "elbow_l": (-40, 0, 0), "fingers_r": (4, 8, 0)},
             "met": {**READY, "shoulder_r": (-128, -8, 0), "elbow_r": (-10, 0, 0), "shoulder_l": (-60, -14, 0), "elbow_l": (-40, 0, 0), "fingers_r": (4, 8, 0)},
             "down": {**READY, "shoulder_r": (-54, -12, 0), "elbow_r": (-6, 0, 0), "shoulder_l": (-30, -20, 0), "elbow_l": (-30, 0, 0), "fingers_r": (6, 10, 0)}},
    # running it back: from which yard line, how fast, and how high his eyes ride and bob
    "run": {"fromYard": 15.0, "ms": 7.4, "eyeM": 1.72, "aheadM": 0.16, "bobM": 0.035},
    # places round him are (metres downfield, metres to his left)
    "receiver": {"at": (1.55, -0.72), "wrapAt": (0.72, -0.12), "wrapS": (0.10, 0.58), "downAt": (1.25, -0.10), "liftM": 0.12, "jump": 0.45},
    "grab": {"waist": (34, 0, 0), "neck": (-18, 0, 0), "shoulder_l": (-82, 20, 0), "shoulder_r": (-82, -20, 0), "elbow_l": (-40, 0, 0), "elbow_r": (-40, 0, 0),
             "hip_l": (-34, 0, 0), "knee_l": (46, 0, 0), "hip_r": (14, 0, 0), "knee_r": (26, 0, 0)},
    "prone": {"hips": (80, 0, 0), "neck": (-30, 0, 0), "shoulder_l": (-120, -14, 0), "shoulder_r": (-120, 14, 0), "elbow_l": (-60, 0, 0), "elbow_r": (-60, 0, 0), "knee_l": (10, 0, 0), "knee_r": (26, 0, 0)},
    "over": {"from": (9.0, 2.8), "at": (2.15, 0.62), "runS": (-0.6, 1.15), "lean": {**P["stance"], "waist": (30, 0, 0), "neck": (14, 0, 0), "shoulder_l": (-24, -22, 0), "shoulder_r": (-24, 22, 0)}},
    "mate": {"from": (7.5, -3.4), "at": (2.1, -0.35), "runS": (0.2, 1.9), "joyS": (1.5, 1.9), "hopM": 0.22, "hopHz": 1.6},
    "official": {"heightM": 1.84, "at": (4.2, 1.0), "awayY": 9.0, "from": 0.45, "hz": 1.6, "settleS": 0.3,
                 "open": {"shoulder_l": (-52, -50, 0), "shoulder_r": (-52, 50, 0), "elbow_l": (-12, 0, 0), "elbow_r": (-12, 0, 0)},
                 "crossed": {"shoulder_l": (-52, 24, 0), "shoulder_r": (-52, -24, 0), "elbow_l": (-20, 0, 0), "elbow_r": (-20, 0, 0)}},
    "lines": {"acrossM": (-3.0, -1.0, 1.0, 3.0), "gapYards": 0.45},
    # the run back: his blockers keep these places ahead of him, the others come at him from these yard lines
    "blockers": [(5.2, 1.5), (7.5, -1.9)], "tacklers": [(27.0, -2.3, 2.6), (34.0, 2.5, 2.2), (41.0, -3.2, 1.5)],     # (yard line, metres to his left, m/s toward him)
    "throwS": 0.9, "spinRadS": 26.0,
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 2.2, "alpha": 0.45, "radiusM": 0.022, "samples": 160, "behindBall": 0.02},
    # lines of light on the field, each shown in the spans below
    "marks": {"look": {"color": (1.0, 0.70, 0.12), "strength": 5.0, "alpha": 0.92}, "radiusM": 0.13, "liftM": 0.10, "halfWidthM": 11.0, "growS": 0.7},
    "spans": [
        {"mark": "far", "from": ("word", "Now", "wrong"), "to": ("word", "Any", "why")},
        {"mark": "five", "from": ("word", "Now", "wrong"), "to": ("scene", "again")},
        {"mark": "back", "from": ("word", "goes back", "why"), "to": ("scene", "again")}, {"mark": "forty", "from": ("word", "goes back", "why", 0.4), "to": ("scene", "again")},
        {"mark": "five", "from": ("word", "That is", "win"), "to": ("scene", "twist")}, {"mark": "back", "from": ("word", "That is", "win", 0.1), "to": ("scene", "twist")},
        {"mark": "forty", "from": ("word", "That is", "win", 0.5), "to": ("scene", "twist")}, {"mark": "forty", "from": ("scene", "twist"), "to": ("scene", "loop")},
    ],
    "takes": [{"when": ("scene", "hook"), "play": "catch"}, {"when": ("scene", "again"), "play": "swat"}, {"when": ("scene", "twist"), "play": "run"}, {"when": ("scene", "loop"), "play": "catch"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -2.72}, {"when": ("word", "4th", "hook"), "v": -1.25}, {"when": ("word", "Pick", "hook"), "v": -0.44}, {"when": ("sceneEnd", "hook"), "v": -0.17}, {"when": ("sceneEnd", "count"), "v": -0.035},
        {"when": ("word", "caught", "wrong"), "v": 0.03}, {"when": ("word", "They", "wrong"), "v": 0.40}, {"when": ("word", "tackle", "wrong", 0.3), "v": 1.0}, {"when": ("word", "Now", "wrong"), "v": 1.7}, {"when": ("sceneEnd", "why"), "v": 2.4},
        {"when": ("scene", "again"), "v": -1.5, "cut": True}, {"when": ("word", "This", "again"), "v": -0.55}, {"when": ("word", "swat", "again", 0.15), "v": 0.0}, {"when": ("sceneEnd", "again"), "v": 0.42},
        {"when": ("word", "That is", "win"), "v": 2.3}, {"when": ("sceneEnd", "win"), "v": 3.4},
        {"when": ("scene", "twist"), "v": 0.0, "cut": True}, {"when": ("sceneEnd", "twist"), "v": 3.5},
        {"when": ("scene", "loop"), "v": -3.5, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -2.75},
    ],
    "outside": [{"from": ("word", "Now", "wrong"), "to": ("scene", "again")}, {"from": ("word", "That is", "win"), "to": ("scene", "twist")}],     # while the camera is not his eyes, he has a head
    "fStop": 11.0,
    "camera": [
        {"when": ("scene", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "passer", "look": (0, 0, 1.35), "fov": 9.0},
        {"when": ("word", "They", "hook", 0.75), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "passer", "look": (0, 0, 2.2), "fov": 13.0},
        {"when": ("word", "4th", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -2.2), "fov": 44.0},
        {"when": ("word", "Pick", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.6), "fov": 56.0},
        {"when": ("sceneEnd", "hook"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.22), "fov": 74.0},
        {"when": ("sceneEnd", "count"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.10), "fov": 82.0},
        {"when": ("word", "caught", "wrong", 0.1), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0.05, 0, -0.05), "fov": 84.0},
        {"when": ("word", "They", "wrong"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ahead", "look": (0, 0, -1.9), "fov": 84.0},
        {"when": ("word", "tackle", "wrong", 0.3), "eyeOn": "eyes", "eye": (0, 0, 0.12), "lookOn": "over", "look": (0, 0, 1.75), "fov": 84.0},
        {"when": ("word", "Now", "wrong", -0.001), "eyeOn": "eyes", "eye": (0, 0, 0.12), "lookOn": "over", "look": (0, -0.1, 1.55), "fov": 80.0},
        {"when": ("word", "Now", "wrong"), "on": "five", "eye": (-12.0, 1.5, 11.5), "look": (14.0, 0.0, -1.0), "fov": 74.0, "cut": True},
        {"when": ("scene", "why"), "on": "five", "eye": (-12.6, 0.8, 13.6), "look": (14.0, 0.0, 0.0), "fov": 74.0},
        {"when": ("sceneEnd", "why"), "on": "five", "eye": (-13.0, 0.0, 14.6), "look": (14.0, 0.0, 0.0), "fov": 72.0},
        {"when": ("scene", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -2.0), "fov": 44.0, "cut": True},
        {"when": ("word", "This", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.35), "fov": 76.0},
        {"when": ("word", "swat", "again", 0.15), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0, 0, -0.15), "fov": 84.0},
        {"when": ("sceneEnd", "again"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ball", "look": (0.5, 0, 0.1), "fov": 80.0},
        {"when": ("word", "team", "win"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "official", "look": (0, 0, 1.25), "fov": 60.0},
        {"when": ("word", "That is", "win", -0.001), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "mate", "look": (0, 0.1, 1.55), "fov": 80.0},
        {"when": ("word", "That is", "win"), "on": "five", "eye": (-12.0, 1.0, 12.0), "look": (14.0, 0.0, 0.5), "fov": 74.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "five", "eye": (-9.0, 0.5, 11.0), "look": (18.0, 0.0, 0.5), "fov": 72.0},
        {"when": ("scene", "twist"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ahead", "look": (0, 0, -2.4), "fov": 80.0, "cut": True},
        {"when": ("sceneEnd", "twist"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "ahead", "look": (0, 0, -1.7), "fov": 86.0},
        {"when": ("scene", "loop"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "passer", "look": (0, 0, 1.35), "fov": 13.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "eyeOn": "eyes", "eye": (0, 0, 0), "lookOn": "passer", "look": (0, 0, 1.35), "fov": 9.0},
    ],
    "aheadM": 10.0,                                     # looking straight ahead: a point this far downfield at eye height
}


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    C, S, R, W, V, M, O, T, L = (CFG[k] for k in ("catch", "swat", "run", "receiver", "over", "mate", "official", "trail", "marks"))
    yard = {k: football.yard_line_x(v, -1) for k, v in CFG["yards"].items()}
    here = (yard["me"], 0.0)
    me, receiver, passer, over, mate = (football.Player(n, CFG["menM"] + d, kit) for n, d, kit in (
        ("me", 0.0, BLUE), ("receiver", 0.03, DARK), ("passer", 0.02, DARK), ("over", 0.05, DARK), ("mate", -0.02, BLUE)))
    official = Figure("official", O["heightM"], GREY)
    gap = CFG["lines"]["gapYards"] * football.YD
    for side, kit, way in ((1, DARK, HOME), (-1, BLUE, OUT)):
        for i, y in enumerate(CFG["lines"]["acrossM"]):
            football.Player(f"line {side} {i}", CFG["menM"] + 0.02 * (i % 3), kit).stand((yard["line"] + side * gap, y), way, P["block"])
    blockers = [football.Player(f"blocker {i}", CFG["menM"], BLUE) for i in range(len(CFG["blockers"]))]
    tacklers = [football.Player(f"tackler {i}", CFG["menM"] + 0.02 * i, DARK) for i in range(len(CFG["tacklers"]))]
    ball, g = football.ball(), (0.0, 0.0, -CFG["gravityMs2"])

    def near(p):
        return (here[0] + p[0], here[1] + p[1])

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def palm(side):
        wrist, tip = Vector(me.fig.position(f"wrist{side}")), Vector(me.fig.fingertip(side))
        return wrist.lerp(tip, football.BALL["palmAt"])

    def up_by(tau):
        return CFG["jump"]["m"] * math.sin(math.pi * progress(tau, *CFG["jump"]["s"]))

    def catch(tau):
        """He goes up, takes it, tucks it away, and is put on his back; returns where he holds it and its axis."""
        tuck, fall = beat(C, "tuck", tau), beat(C, "fall", tau)
        pose = poses.mix(poses.mix(READY, CATCH, beat(C, "reach", tau)), {**P["stance"], **P["tuck"]}, tuck)
        me.stand((here[0] - C["backM"] * fall, here[1]), OUT, poses.mix(pose, SUPINE, fall))
        me.fig.root.location.z += up_by(tau) + C["liftM"] * fall
        between = (palm("_l") + palm("_r")) / 2 + Vector((CFG["beyondPalmM"], 0.0, CFG["beyondPalmM"]))
        put_away, axis = me.tucked_ball()
        return between.lerp(put_away, tuck), Vector(came_axis).lerp(axis.normalized(), tuck)

    def swat(tau):
        """He goes up and slaps it down with his right hand; returns his palm."""
        pose = poses.mix(READY, CATCH, beat(S, "reach", tau))
        for name, move in (("cock", S["up"]), ("hit", S["met"]), ("through", S["down"]), ("rest", P["stance"])):
            pose = poses.mix(pose, move, beat(S, name, tau))
        me.stand(here, OUT, pose)
        me.fig.root.location.z += up_by(tau)
        return palm("_r") + Vector((2 * CFG["beyondPalmM"], 0.0, 0.0))

    def throw(tau):
        passer.throw((yard["passer"], 0.0), HOME, max(0.0, 1.0 + (tau + CFG["airS"]) / CFG["throwS"]) if tau < -CFG["airS"] else min(1.5, 1.0 + tau + CFG["airS"]))
        return passer.held_ball()

    came_axis = (-0.8, 0.0, -0.6)                           # until the flight says better
    let_go = throw(-CFG["airS"])[0]
    flights = {name: Flight(let_go, met, g, CFG["airS"]) for name, met in (("catch", catch(0.0)[0]), ("swat", swat(0.0)))}
    down = Bounce(flights["swat"].at(CFG["airS"]), S["ballMs"], football.DIMENSIONS["ballShortCircM"] / (2 * math.pi), S["restitution"], S["grip"], CFG["gravityMs2"])
    glow = draw.glow("trail", {k: T[k] for k in ("color", "strength", "alpha")})
    trails = {name: draw.trail(f"trail {name}", f.at, f.seconds, T["samples"], T["radiusM"], glow) for name, f in flights.items()}
    gold, z, far = draw.glow("gold", L["look"]), L["liftM"], football.goal_line_x(1)
    marks = {name: draw.tube(name, pts, L["radiusM"], gold) for name, pts in {
        "five": [(here[0], -L["halfWidthM"], z), (here[0], L["halfWidthM"], z)], "forty": [(yard["line"], -L["halfWidthM"], z), (yard["line"], L["halfWidthM"], z)],
        "back": [(here[0], 0.0, z), (yard["line"], 0.0, z)], "far": [(here[0], 0.0, z), (far, 0.0, z)]}.items()}
    spans = [(s["mark"], when(timing, s["from"]), when(timing, s["to"])) for s in CFG["spans"]]
    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    outside = [(when(timing, k["from"]), when(timing, k["to"])) for k in CFG["outside"]]
    head, now = me.fig.head_parts(), {"play": None}

    def speed(play, tau):
        v0, s = flights[play].v0, max(0.0, min(CFG["airS"], tau + CFG["airS"]))
        return Vector((v0[0], v0[1], v0[2] - CFG["gravityMs2"] * s)).normalized()

    came_axis = tuple(speed("catch", 0.0))

    def eyes():
        if now["play"] != "run":
            return me.fig.eyes()
        x, y, _ = me.fig.root.location                       # riding smoothly with the run, not shaking with his neck
        return (x + R["aheadM"], y, R["eyeM"] + R["bobM"] * math.sin(4 * math.pi * now["metres"] / poses.STRIDE_M))

    def ahead():
        x, y, h = eyes()
        return (x + CFG["aheadM"], y, h)

    def runs(man, a, b, k, metres_scale=1.0):
        """A man at a run from a to b, k of the way; still at the end."""
        way = Vector((b[0] - a[0], b[1] - a[1]))
        spot = (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
        man.run(spot, tuple(way.normalized()), way.length * k * metres_scale, amount=ease(min(1.0, 5.0 * (1.0 - k))))
        return spot

    def the_receiver(play, tau):
        """The man it was thrown to: he jumps for it too, then wraps me up and brings me down."""
        jump = W["jump"] * math.sin(math.pi * progress(tau, *CFG["jump"]["s"]))
        wrap = beat(W, "wrapS", tau) if play == "catch" else 0.0
        fall = beat(C, "fall", tau) if play == "catch" else 0.0
        at = [lerp(lerp(a, b, wrap), c, fall) for a, b, c in zip(near(W["at"]), near(W["wrapAt"]), near(W["downAt"]))]
        up = poses.mix(READY, CATCH, beat(C, "reach", tau))
        up = poses.mix(up, P["stance"], ease(progress(tau, 0.2, 0.7)))
        turn = facing_deg(OUT) + wrap * (facing_deg(HOME) - facing_deg(OUT))
        receiver.stand(at, OUT, poses.mix(poses.mix(up, CFG["grab"], wrap), CFG["prone"], fall))
        receiver.fig.root.rotation_euler.z = math.radians(turn)
        receiver.fig.root.location.z += jump + W["liftM"] * fall

    def the_official(play, tau):
        """He waves it off, incomplete, when it is knocked down; otherwise he keeps away from the play."""
        since = tau - O["from"] if play == "swat" else -1.0
        at = near(O["at"] if play == "swat" and tau > 0 else (O["at"][0], O["awayY"]))
        sweep = poses.mix(O["open"], O["crossed"], 0.5 - 0.5 * math.cos(2 * math.pi * O["hz"] * max(0.0, since)))
        official.place((*at, 0.0), facing_deg((here[0] - at[0], here[1] - at[1])))
        official.pose(poses.onto(poses.STAND, sweep, ease(since / O["settleS"])))
        official.plant()

    def others(play, tau):
        the_receiver(play, tau)
        the_official(play, tau)
        k = progress(tau, *V["runS"]) if play == "catch" else 0.0
        spot = runs(over, near(V["from"]), near(V["at"]), k)
        if k >= 1:
            over.stand(spot, (here[0] - C["backM"] - spot[0], here[1] - spot[1]), V["lean"])
        k = progress(tau, *M["runS"]) if play == "swat" else 0.0
        spot, joy = runs(mate, near(M["from"]), near(M["at"]), k), beat(M, "joyS", tau) if play == "swat" else 0.0
        if joy > 0:
            mate.stand(spot, (here[0] - spot[0], here[1] - spot[1]), poses.mix(P["stance"], poses.CELEBRATE, joy))
            mate.fig.root.location.z += M["hopM"] * abs(math.sin(math.pi * M["hopHz"] * tau)) * joy

    def run_back(tau):
        """He takes it back the other way behind two blockers, past men coming at him."""
        metres = R["ms"] * tau
        x = football.yard_line_x(R["fromYard"], -1) + metres
        me.run((x, 0.0), OUT, metres, tucked=1.0)
        for man, (dx, y) in zip(blockers, CFG["blockers"]):
            man.run((x + dx, y), OUT, metres + dx)
        for man, (from_yard, y, ms) in zip(tacklers, CFG["tacklers"]):
            man.run((football.yard_line_x(from_yard, -1) - ms * tau, y), HOME, ms * tau)
        return metres, me.tucked_ball()

    def update(t):
        play, tau = [p for s, p in takes if t >= s][-1], clock.at(t)
        now.update(play=play, metres=0.0)
        in_hand = throw(tau if play != "run" else CFG["airS"])
        spin = CFG["spinRadS"] * tau
        if play == "run":
            now["metres"], held = run_back(tau)
            others("away", 0.0)
        else:
            held = catch(tau) if play == "catch" else (swat(tau), came_axis)
            others(play, tau)
        for man in (*blockers, *tacklers):                     # they only play in the run back
            for part in [man.fig.root, *man.fig.root.children_recursive]:
                part.hide_render = play != "run"
        for man in (receiver, over, mate):
            for part in [man.fig.root, *man.fig.root.children_recursive]:
                part.hide_render = play == "run"
        if play == "run" or (play == "catch" and tau >= 0):
            football.point_ball(ball, *held)
        elif tau < -CFG["airS"]:
            football.point_ball(ball, *in_hand)
        elif tau < 0:
            football.point_ball(ball, flights[play].at(tau + CFG["airS"]), speed(play, tau), spin)
        else:
            football.point_ball(ball, down.at(tau), (math.cos(9.0 * tau), 0.3, math.sin(9.0 * tau)))
        for name, trail in trails.items():
            share = (tau + CFG["airS"]) / CFG["airS"] - T["behindBall"]
            draw.reveal(trail, 0.0, share if name == play and tau < 0 else 0.0)
        for name, tube in marks.items():
            shown = [ease(progress(t, a, a + L["growS"])) for n, a, b in spans if n == name and a <= t < b]
            draw.reveal(tube, 0.0, max(shown, default=0.0))
        hidden = not any(a <= t < b for a, b in outside)
        for part in head:
            part.hide_render = hidden
        cam.update(t)

    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"eyes": eyes, "ahead": ahead, "ball": lambda: tuple(ball.location), "five": lambda: (*here, 0.0),
                                                       "passer": lambda: (yard["passer"], 0.0, 0.0), "over": lambda: (*over.fig.root.location[:2], 0.0), "mate": lambda: (*mate.fig.root.location[:2], 0.0), "official": lambda: (*official.root.location[:2], 0.0)})
    sometimes = [part for man in (*blockers, *tacklers, receiver, over, mate) for part in [man.fig.root, *man.fig.root.children_recursive]]
    people = [me, receiver, passer, over, mate, *blockers, *tacklers]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), *cam.targets(), *[(p, ("hide_render",)) for p in (*head, *sometimes)], *official.targets(), *[x for p in people for x in p.targets()],
                              *[x for c in (*trails.values(), *marks.values()) for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(b for _, _, b in spans), when(timing, ("word", "Now", "wrong")), when(timing, ("word", "That is", "win"))])
