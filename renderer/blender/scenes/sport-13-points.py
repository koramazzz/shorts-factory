"""sport-13-points: down 8 with 35 seconds left, and one man wins it with four threes.

Every shot at the +Y basket is the same jump shot from another spot (CFG["shots"]), on a clock in
seconds from the moment the ball leaves his hands. Between the third and the last, the man with the
ball (dark kit) slips near midcourt, and the shooter picks it up and runs the floor."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp, lerp3
from lib.timing import progress
from sports import basketball as bb

LIGHT, DARK = (0.55, 0.55, 0.53), (0.05, 0.055, 0.07)
CFG = {
    "gravityMs2": 9.81, "scorerM": 2.03, "guardM": 2.01,
    # where he shoots from and where his man stands (metres from the point under the basket: x, y
    # toward the baseline), how high he jumps, and how long the ball is in the air
    "shots": {
        "one": {"at": (-4.6, -6.2), "guard": (-3.75, -5.1), "jumpM": 0.42, "airS": 1.25},
        "two": {"at": (5.3, -5.4), "guard": (4.85, -4.75), "jumpM": 0.42, "airS": 1.25, "fall": 16.0},
        "free": {"at": (0.0, -4.32), "guard": None, "jumpM": 0.04, "airS": 0.95},
        "three": {"at": (2.1, -7.65), "guard": (1.6, -6.3), "jumpM": 0.42, "airS": 1.35},
        "last": {"at": (-3.3, -6.95), "guard": (-2.2, -5.9), "jumpM": 0.45, "airS": 1.25},
    },
    # when each part of the jump shot starts and ends (s; 0 = the ball leaves his hands)
    "moves": {"load": (-0.8, -0.35), "rise": (-0.35, -0.02), "air": (-0.25, 0.42), "down": (0.35, 0.8),
              "guardRise": (-0.3, 0.05), "guardAir": (-0.12, 0.52), "fall": (0.0, 0.6)},
    "guardShare": 0.85,
    # which play each part of the video shows, and its clock
    "takes": [
        {"when": ("scene", "hook"), "play": "last"}, {"when": ("scene", "one"), "play": "one"},
        {"when": ("scene", "two"), "play": "two"}, {"when": ("word", "the free", "two"), "play": "free"},
        {"when": ("scene", "three"), "play": "three"}, {"when": ("scene", "slip"), "play": "slip"},
        {"when": ("word", "shoots", "four", -0.35), "play": "last"}, {"when": ("scene", "close"), "play": "cheer"},
    ],
    "clock": [
        {"when": ("scene", "hook"), "v": -0.85},
        {"when": ("word", "Fans", "hook"), "v": -0.28},
        {"when": ("sceneEnd", "hook"), "v": 0.2},
        {"when": ("scene", "one"), "v": -1.3, "cut": True},
        {"when": ("word", "scores", "one"), "v": 0.35},
        {"when": ("word", "35", "one"), "v": 1.5},
        {"when": ("sceneEnd", "one"), "v": 2.6},
        {"when": ("scene", "two"), "v": -0.9, "cut": True},
        {"when": ("word", "hit", "two"), "v": -0.05},
        {"when": ("word", "It goes", "two"), "v": 0.45},
        {"when": ("word", "anyway", "two", 0.2), "v": 1.55},
        {"when": ("word", "the free", "two"), "v": -0.7, "cut": True},
        {"when": ("word", "That", "two"), "v": 0.95},
        {"when": ("sceneEnd", "two"), "v": 1.9},
        {"when": ("scene", "three"), "v": -1.6, "cut": True},
        {"when": ("word", "third", "three"), "v": -0.1},
        {"when": ("word", "Now", "three"), "v": 1.4},
        {"when": ("sceneEnd", "three"), "v": 2.4},
        {"when": ("scene", "slip"), "v": -3.6, "cut": True},                  # 0: his feet go
        {"when": ("word", "slips", "slip"), "v": 0.0},
        {"when": ("sceneEnd", "slip"), "v": 0.75},
        {"when": ("scene", "four"), "v": 0.75},
        {"when": ("word", "runs", "four"), "v": 1.9},
        {"when": ("word", "shoots", "four", -0.351), "v": 4.3, "hold": True},
        {"when": ("word", "shoots", "four", -0.35), "v": -0.7, "cut": True},
        {"when": ("word", "seconds", "four"), "v": 0.35},
        {"when": ("word", "Good", "four"), "v": 1.27},
        {"when": ("sceneEnd", "four"), "v": 3.6},
        {"when": ("scene", "close"), "v": 0.0, "cut": True},
        {"when": ("sceneEnd", "close"), "v": 3.6},
    ],
    # the loose ball: where he dribbles to and falls (from the middle of the court), where the ball
    # runs, where the scorer comes from, and his run up the floor
    "slip": {"from": (1.4, -9.4), "at": (3.0, -5.2), "slideM": 0.9, "fallS": 0.55, "rollTo": (0.6, -3.9), "rollS": 1.3,
             "waits": (-1.2, -7.2), "startS": 0.1, "grabS": 1.3, "bendS": 0.35, "runMs": 6.8, "runTo": (-3.0, 5.0),
             "pressAt": (0.2, -6.4), "dribbleHz": 1.7, "handM": (0.30, -0.42, 0.95)},
    "slipPose": {"hips": (-62, 0, 14), "waist": (24, 0, 0), "hip_l": (-62, 0, 0), "knee_l": (30, 0, 0), "hip_r": (-20, 0, 0),
                 "knee_r": (62, 0, 0), "shoulder_l": (55, -35, 0), "elbow_l": (-20, 0, 0), "shoulder_r": (-60, 40, 0),
                 "elbow_r": (-25, 0, 0), "neck": (22, 0, 0)},
    "bend": {"waist": (72, 0, 0), "hip_l": (-62, 0, 0), "knee_l": (58, 0, 0), "hip_r": (-20, 0, 0), "knee_r": (50, 0, 0),
             "shoulder_l": (-62, 0, 0), "shoulder_r": (-62, 0, 0), "elbow_l": (-10, 0, 0), "elbow_r": (-10, 0, 0), "neck": (-25, 0, 0)},
    # the others round the lane, both teams, turned to the ball
    "others": [{"at": (-5.6, -1.2), "kit": LIGHT}, {"at": (-4.4, -1.3), "kit": DARK}, {"at": (2.7, -1.0), "kit": LIGHT},
               {"at": (1.7, -1.5), "kit": DARK}, {"at": (6.4, -1.6), "kit": LIGHT}, {"at": (5.3, -1.6), "kit": DARK}],
    "cheer": {"at": (-1.2, -1.5), "from": (0.0, 0.45), "hops": 3, "hopM": 0.14},
    "holdReachM": 0.17, "dropMs": 1.6, "spinRadS": 11.0,
    "swish": {"squeeze": 0.22, "stretch": 0.18, "decayS": 0.35, "hz": 2.6},
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.8, "radiusM": 0.028, "samples": 80},
    "fStop": 4.5,
    "camera": [
        {"when": ("scene", "hook"), "on": "last", "eye": (-1.7, 3.4, 1.0), "look": (0.25, 0.2, 1.35), "fov": 44.0},
        {"when": ("sceneEnd", "hook"), "on": "last", "eye": (-1.3, 3.2, 0.8), "look": (0.25, 0.2, 1.75), "fov": 44.0},
        {"when": ("scene", "one"), "on": "one", "eye": (-2.3, -3.9, 1.5), "look": (1.6, 2.4, 1.9), "fov": 46.0, "cut": True},
        {"when": ("word", "35", "one"), "on": "one", "eye": (-1.4, -4.2, 1.7), "look": (2.6, 3.4, 2.5), "fov": 44.0},
        {"when": ("sceneEnd", "one"), "on": "one", "eye": (-1.2, -4.2, 1.8), "look": (2.6, 3.4, 2.4), "fov": 42.0},
        {"when": ("scene", "two"), "on": "two", "eye": (-3.3, -1.6, 1.2), "look": (-0.2, 0.2, 1.45), "fov": 44.0, "cut": True},
        {"when": ("word", "It goes", "two"), "on": "two", "eye": (-3.0, -2.4, 1.2), "look": (-0.2, 0.3, 1.60), "fov": 44.0},
        {"when": ("word", "It goes", "two", 0.001), "on": "rim", "eye": (-1.6, -3.3, -0.9), "look": (0.2, -0.1, 0.25), "fov": 50.0, "cut": True},
        {"when": ("word", "the free", "two"), "on": "free", "eye": (1.9, -3.2, 1.6), "look": (-0.2, 1.4, 2.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "two"), "on": "free", "eye": (1.4, -2.9, 1.5), "look": (-0.1, 1.8, 2.25), "fov": 48.0},
        {"when": ("scene", "three"), "on": "three", "eye": (3.0, 1.6, 1.0), "look": (0.0, 0.1, 1.45), "fov": 44.0, "cut": True},
        {"when": ("word", "third", "three", 0.1), "on": "three", "eye": (2.6, 1.9, 0.9), "look": (0.0, 0.1, 1.85), "fov": 44.0},
        {"when": ("word", "third", "three", 0.101), "on": "three", "eye": (1.4, -3.8, 2.4), "look": (-0.9, 3.4, 2.6), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "three"), "on": "three", "eye": (0.8, -3.2, 2.3), "look": (-1.3, 4.2, 2.6), "fov": 42.0},
        {"when": ("scene", "slip"), "on": "holder", "eye": (2.6, 4.6, 1.3), "look": (-0.2, 0.0, 0.95), "fov": 42.0, "cut": True},
        {"when": ("word", "slips", "slip"), "on": "holder", "eye": (1.6, 4.4, 1.0), "look": (-0.3, 0.0, 0.75), "fov": 42.0},
        {"when": ("sceneEnd", "slip"), "on": "holder", "eye": (1.0, 4.6, 1.0), "look": (-0.8, 0.2, 0.55), "fov": 46.0},
        {"when": ("scene", "four"), "on": "scorer", "eye": (2.4, 4.8, 1.0), "look": (0.0, 0.2, 0.85), "fov": 44.0, "cut": True},
        {"when": ("word", "shoots", "four", -0.351), "on": "scorer", "eye": (1.8, 4.6, 1.1), "look": (0.0, 0.0, 1.05), "fov": 44.0},
        {"when": ("word", "shoots", "four", -0.35), "on": "last", "eye": (-1.7, -4.0, 1.5), "look": (1.0, 2.6, 2.1), "fov": 48.0, "cut": True},
        {"when": ("word", "Good", "four"), "on": "last", "eye": (-1.1, -3.6, 1.8), "look": (1.6, 3.6, 2.6), "fov": 46.0},
        {"when": ("sceneEnd", "four"), "on": "last", "eye": (-1.0, -3.5, 1.8), "look": (1.6, 3.6, 2.5), "fov": 44.0},
        {"when": ("scene", "close"), "on": "cheer", "eye": (0.9, -4.4, 0.9), "look": (0.0, 0.0, 1.45), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "cheer", "eye": (-0.7, -3.7, 0.8), "look": (0.0, 0.0, 1.50), "fov": 44.0},
    ],
    "away": (0.0, 60.0),
}


def _mid(fig, reach):
    """Between a figure's hands and `reach` metres past them, along the forearms."""
    hands, elbows = ([(a + b) / 2 for a, b in zip(fig.position(f"{j}_l"), fig.position(f"{j}_r"))] for j in ("wrist", "elbow"))
    way = [h - e for h, e in zip(hands, elbows)]
    n = math.hypot(*way) or 1.0
    return [h + w / n * reach for h, w in zip(hands, way)]


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


def _stand(fig, xy, way, pose, lift=0.0):
    fig.place((*xy[:2], 0.0), facing_deg(way))
    fig.pose(pose)
    fig.plant(lift)


def build(timing):
    nets = bb.court("nba")
    lighting.indoor_arena()
    ball = bb.ball()
    rim, P, M, SL = bb.basket_center(1), bb.POSES, CFG["moves"], CFG["slip"]
    radius = bb.DIMENSIONS["ballDiameterM"] / 2
    scorer = Figure("scorer", CFG["scorerM"], LIGHT, outfit=bb.OUTFIT)
    guard = Figure("guard", CFG["guardM"], DARK, outfit=bb.OUTFIT)
    helper = Figure("helper", CFG["guardM"], LIGHT, outfit=bb.OUTFIT)
    others = [Figure(f"other {i}", CFG["guardM"], o["kit"], outfit=bb.OUTFIT) for i, o in enumerate(CFG["others"])]
    g = (0.0, 0.0, -CFG["gravityMs2"])

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    def beat(name, tau):
        return ease(progress(tau, *M[name]))

    def air(name, tau):
        return math.sin(math.pi * progress(tau, *M[name]))

    def shoot(name, tau):
        """The jump shot at tau; returns where his hands hold the ball."""
        S = CFG["shots"][name]
        at = floor(S["at"])
        pose = poses.mix(poses.mix(poses.mix(P["hold"], P["load"], beat("load", tau)), P["release"], beat("rise", tau)),
                         poses.STAND, beat("down", tau))
        if "fall" in S:                                        # knocked back as he lets go
            pose = {**pose, "hips": (-S["fall"] * beat("fall", tau), 0, 0)}
        _stand(scorer, at, _toward(at, rim), pose, S["jumpM"] * air("air", tau))
        if S["guard"]:
            man = floor(S["guard"])
            _stand(guard, man, _toward(man, at), poses.mix(P["guard"], P["contest"], beat("guardRise", tau)),
                   CFG["guardShare"] * S["jumpM"] * air("guardAir", tau))
        else:
            _stand(guard, CFG["away"], (0, 1), poses.STAND)
        return _mid(scorer, CFG["holdReachM"])

    flights = {name: Flight(shoot(name, 0.0), rim, g, S["airS"]) for name, S in CFG["shots"].items()}
    T, W = CFG["trail"], CFG["swish"]
    mat = draw.glow("trail", T)
    trails = {name: draw.trail(name, f.at, f.seconds, T["samples"], T["radiusM"], mat) for name, f in flights.items()}

    def dribbled(xy, way, tau):
        """The ball bouncing at the hand of a man at xy going way."""
        n = math.hypot(*way) or 1.0
        fx, fy = way[0] / n, way[1] / n
        side, ahead, top = SL["handM"]
        up = abs(math.cos(math.pi * SL["dribbleHz"] * tau))
        return (xy[0] + fx * -ahead + fy * side, xy[1] + fy * -ahead - fx * side, radius + (top - radius) * up)

    def slip(tau):
        """The slip, the loose ball, the pick-up and the run; returns the ball's place."""
        start, at, rolled = SL["from"], SL["at"], SL["rollTo"]
        way = _toward(start, at)
        walked = progress(tau, -3.6, 0.0)
        holder = lerp3((*start, 0), (*at, 0), walked)[:2]
        if tau < 0:
            gone = math.dist(start, at) * walked
            _stand(guard, holder, way, poses.onto(poses.mix(P["dribble"], poses.sprint(gone / poses.STRIDE_M), 0.35),
                                                  {"shoulder_r": P["dribble"]["shoulder_r"], "elbow_r": P["dribble"]["elbow_r"]}, 1.0))
        else:
            n = math.hypot(*way)
            slid = SL["slideM"] * ease(progress(tau, 0.0, 2 * SL["fallS"]))
            _stand(guard, (at[0] + way[0] / n * slid, at[1] + way[1] / n * slid), way,
                   poses.mix(P["dribble"], CFG["slipPose"], ease(progress(tau, 0.0, SL["fallS"]))))
        press = (SL["pressAt"][0], SL["pressAt"][1])
        _stand(helper, press, _toward(press, holder), P["guard"])
        # the scorer: to the ball, down to it, and away with it
        grab, waits = SL["grabS"], SL["waits"]
        if tau < grab:
            k = ease(progress(tau, SL["startS"], grab))
            d = math.dist(waits, rolled)
            here = lerp3((*waits, 0), (*rolled, 0), k * (1 - 0.45 / d))
            run = poses.mix(P["guard"], poses.sprint(d * k / poses.STRIDE_M), min(1.0, 4 * k) if k < 1 else 0.0)
            _stand(scorer, here, _toward(here, rolled), poses.mix(run, CFG["bend"], ease(progress(tau, grab - SL["bendS"], grab))))
            place = here
        else:
            s = tau - grab
            gone = SL["runMs"] * max(0.0, s - 0.35 * (1 - math.exp(-s / 0.35)))
            aim = _toward(rolled, SL["runTo"])
            n = math.hypot(*aim)
            place = (rolled[0] + aim[0] / n * gone, rolled[1] + aim[1] / n * gone)
            _stand(scorer, place, aim, poses.mix(CFG["bend"], poses.sprint(gone / poses.STRIDE_M), ease(progress(s, 0.0, 0.45))))
            if s > 0.3:
                ball_at = dribbled(place, aim, s)
                return lerp3(_mid(scorer, 0.05), ball_at, ease(progress(s, 0.3, 0.6))), place, holder
            return _mid(scorer, CFG["holdReachM"] * 0.6), place, holder
        if tau < 0:
            return dribbled(holder, way, tau), place, holder
        dropped = dribbled(at, way, 0.0)
        k = progress(tau, 0.0, SL["rollS"])
        x, y, _ = lerp3((*dropped[:2], 0), (*rolled, 0), 1 - (1 - k) ** 2)
        bounce = abs(math.cos(2.5 * math.pi * k)) * (1 - k) ** 2 * dropped[2]
        return (x, y, radius + bounce), place, holder

    def cheer(tau):
        C = CFG["cheer"]
        at = floor(C["at"])
        _stand(scorer, at, (0.0, -1.0), poses.mix(poses.STAND, {**poses.CELEBRATE}, ease(progress(tau, *C["from"]))),
               C["hopM"] * abs(math.sin(math.pi * C["hops"] * progress(tau, 0.3, 3.6))))
        _stand(guard, CFG["away"], (0, 1), poses.STAND)

    clock = Track(timing, CFG["clock"])
    takes = [(when(timing, t["when"]), t["play"]) for t in CFG["takes"]]
    here = {"scorer": (0.0, 0.0, 0.0), "holder": (0.0, 0.0, 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        **{name: (lambda S=S: (*floor(S["at"]), 0.0)) for name, S in CFG["shots"].items()},
        "rim": lambda: rim, "scorer": lambda: here["scorer"], "holder": lambda: here["holder"],
        "cheer": lambda: (*floor(CFG["cheer"]["at"]), 0.0)})

    def the_ball(play, tau):
        """Where the ball is, and how long ago it went through the net (or None)."""
        if play == "slip":
            at, scorer_at, holder = slip(tau)
            here["scorer"], here["holder"] = (*scorer_at[:2], 0.0), (*holder[:2], 0.0)
            return at, None
        if play == "cheer":
            cheer(tau)
            return (rim[0] + 1.5, rim[1] - 0.6, radius), None
        hands, f = shoot(play, tau), flights[play]
        if tau < 0:
            return hands, None
        if tau < f.seconds:
            return f.at(tau), None
        since = tau - f.seconds
        return (rim[0], rim[1], max(radius, rim[2] - CFG["dropMs"] * since - 0.5 * CFG["gravityMs2"] * since ** 2)), since

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau = clock.at(t)
        if play != "slip":
            _stand(helper, (CFG["away"][0] + 2, CFG["away"][1]), (0, 1), poses.STAND)
        ball.location, since = the_ball(play, tau)
        ball.rotation_euler = (CFG["spinRadS"] * tau, 0.0, 0.3 * CFG["spinRadS"] * tau)
        k = math.exp(-since / W["decayS"]) * math.cos(2 * math.pi * W["hz"] * since) if since is not None else 0.0
        nets[1].scale = (1 - W["squeeze"] * k, 1 - W["squeeze"] * k, 1 + W["stretch"] * k)
        for name, trail in trails.items():
            draw.reveal(trail, 0.0, min(1.0, tau / flights[name].seconds) if name == play and tau > 0 else 0.0)
        for man, o in zip(others, CFG["others"]):
            at = floor(o["at"])
            up = play == "cheer" and o["kit"] == LIGHT
            pose = poses.mix(P["lane"], poses.CELEBRATE, ease(progress(tau, 0.1, 0.6))) if up else P["lane"]
            _stand(man, at, _toward(at, ball.location) if play not in ("slip", "cheer") else (0.2 * at[0], -1.0), pose)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *cam.targets(),
                              *[x for m in (scorer, guard, helper, *others) for x in m.targets()],
                              *[x for c in trails.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
