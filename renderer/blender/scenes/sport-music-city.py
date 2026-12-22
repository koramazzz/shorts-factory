"""sport-music-city: the throw across the field that saved a season, and the line it had to respect.

The return team (light kit) attacks +X from its own 25-yard line. One play runs through every shot,
on a clock in seconds from the moment the throw leaves the passer's hand (CFG["clock"]): the kick
comes down, is handed over, is thrown across the field along the 25, is caught and run in. The
throw's path never goes forward, and the line it must not cross is drawn on the turf."""
import math

from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Flight, ease, lerp, lerp3
from lib.timing import progress
from sports import football

CFG = {
    "gravityMs2": 9.81, "yardToM": 0.9144,
    "lineYard": 25, "kickFromYard": 70,      # yards from the return team's goal line (the kicker's own 30)
    "light": None, "dark": (0.05, 0.055, 0.07),
    # the play's own clock (s, 0 = the throw is released); places are metres from where the 25-yard
    # line crosses the middle of the field: x upfield (toward the far goal), y to the thrower's left
    "kick": {"landS": -4.2, "seconds": 3.4, "at": (-2.3, -1.5, 1.2), "teeM": 0.17},
    "catcher": {"at": (-2.9, -1.5)},                         # takes the kick, hands it over
    "handS": -3.3,
    "passer": {"from": (-1.2, -5.6), "meets": (-2.2, -2.3), "throwsAt": (-0.15, -13.5), "stopS": -0.9, "windupS": 0.75},
    "throw": {"to": (-0.75, 13.0, 1.25), "seconds": 1.55, "handZ": 2.0},
    "runner": {"waitsAt": (-0.75, 13.6), "speedMs": 8.8, "laneM": 17.0, "gainS": 1.0},
    "blockers": {"at": [(5.5, 20.0), (8.0, 22.5)], "pace": 0.9},       # they lead him out on the far side; he passes them
    "chasers": [{"from": (17.0, -9.0), "to": (2.6, -12.2)}, {"from": (18.0, -4.0), "to": (2.2, -8.4)},
                {"from": (19.0, -15.5), "to": (4.0, -15.2)}],     # the coverage closes on the passer
    "chaseMs": 7.6, "pursuers": [(-4.8, -1.8), (-6.4, 1.2)],      # behind the runner on his way
    "clock": [
        {"when": ("scene", "hook"), "v": -0.35},
        {"when": ("word", "But", "hook"), "v": 0.35},
        {"when": ("sceneEnd", "hook"), "v": 1.15},
        {"when": ("scene", "setup"), "v": -8.4, "cut": True},
        {"when": ("word", "kicks", "setup"), "v": -7.6},
        {"when": ("sceneEnd", "setup"), "v": -6.9},
        {"when": ("scene", "play"), "v": -4.6, "cut": True},
        {"when": ("word", "He", "play"), "v": -1.3},
        {"when": ("word", "throws", "play"), "v": -0.1},
        {"when": ("sceneEnd", "play"), "v": 1.75},
        {"when": ("scene", "rule"), "v": -0.02, "cut": True},
        {"when": ("scene", "line"), "v": -0.45, "cut": True},
        {"when": ("word", "25-yard", "line"), "v": 0.03},
        {"when": ("word", "If", "line"), "v": 0.25},
        {"when": ("sceneEnd", "line"), "v": 1.3},
        {"when": ("scene", "ruling"), "v": 1.2, "cut": True},
        {"when": ("word", "Not", "ruling"), "v": 1.55},
        {"when": ("sceneEnd", "ruling"), "v": 1.62},
        {"when": ("scene", "run"), "v": 3.0, "cut": True},
        {"when": ("word", "and", "run"), "v": 5.6, "hold": True},
        {"when": ("word", "and", "run", 0.001), "v": 9.0, "cut": True},
        {"when": ("sceneEnd", "run"), "v": 11.0},
        {"when": ("scene", "close"), "v": -0.3, "cut": True},
        {"when": ("sceneEnd", "close"), "v": 1.5},
    ],
    "line": {"color": (1.0, 0.72, 0.10), "strength": 5.0, "alpha": 0.95, "radiusM": 0.07, "liftM": 0.09,
             "show": [("scene", "line"), ("scene", "run")], "hook": ("word", "But", "hook")},
    "over": {"color": (0.9, 0.03, 0.02), "strength": 1.1, "alpha": 0.42, "depthM": 9.0,
             "from": ("word", "ahead", "line"), "to": ("scene", "ruling")},
    # the rule's three arrows from the thrower: the direction, its word and whether it is allowed
    "arrows": {"lengthM": 4.6, "shaftM": 0.14, "head": (1.2, 0.5), "liftM": 0.5, "startM": 1.0, "growS": 0.35,
               "ok": {"color": (0.12, 0.95, 0.30), "strength": 3.0, "alpha": 0.95},
               "no": {"color": (1.0, 0.06, 0.04), "strength": 3.0, "alpha": 0.95},
               "ways": [{"way": (0.0, 1.0), "word": "sideways", "look": "ok"}, {"way": (-0.75, 0.66), "word": "backward", "look": "ok"},
                        {"way": (0.75, 0.66), "word": "forward", "look": "no"}]},
    "trail": {"color": (1.0, 0.85, 0.45), "strength": 5.0, "alpha": 0.85, "radiusM": 0.045, "samples": 90},
    "fStop": 8.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "spot", "eye": (3.6, 15.5, 2.0), "look": (-0.4, -13.0, 1.9), "fov": 20.0},
        {"when": ("sceneEnd", "hook"), "on": "spot", "eye": (3.2, 17.5, 2.6), "look": (-0.4, -8.0, 1.9), "fov": 29.0},
        {"when": ("scene", "setup"), "on": "tee", "eye": (7.0, -2.6, 1.5), "look": (-6.0, 0.4, 1.4), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "on": "tee", "eye": (8.0, -3.0, 2.4), "look": (-12.0, 0.6, 4.0), "fov": 46.0},
        {"when": ("scene", "play"), "on": "spot", "eye": (7.5, -8.0, 2.6), "look": (-2.4, -2.4, 0.9), "fov": 36.0, "cut": True},
        {"when": ("word", "He", "play"), "on": "spot", "eye": (7.5, -20.5, 3.2), "look": (-0.6, -12.0, 1.1), "fov": 38.0},
        {"when": ("word", "throws", "play", 0.15), "on": "spot", "eye": (3.4, -21.0, 3.0), "look": (-0.6, -9.0, 1.6), "fov": 40.0},
        {"when": ("sceneEnd", "play"), "on": "spot", "eye": (1.8, -20.5, 3.4), "look": (-0.8, 6.0, 0.8), "fov": 34.0},
        {"when": ("scene", "rule"), "on": "thrower", "eye": (0.0, -9.0, 15.0), "look": (0.0, 3.6, 0.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "thrower", "eye": (0.0, -8.0, 14.0), "look": (0.0, 3.7, 0.0), "fov": 48.0},
        {"when": ("scene", "line"), "on": "spot", "eye": (0.05, -20.5, 2.6), "look": (-0.1, 10.0, 0.6), "fov": 34.0, "cut": True},
        {"when": ("word", "If", "line"), "on": "spot", "eye": (0.05, -21.0, 4.2), "look": (0.0, 8.0, 0.3), "fov": 36.0},
        {"when": ("sceneEnd", "line"), "on": "spot", "eye": (0.6, 2.0, 6.4), "look": (0.4, 14.5, 0.4), "fov": 46.0},
        {"when": ("scene", "ruling"), "on": "spot", "eye": (4.2, 10.2, 1.5), "look": (-0.6, 13.3, 1.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "ruling"), "on": "spot", "eye": (3.4, 11.0, 1.4), "look": (-0.6, 13.3, 1.1), "fov": 44.0},
        {"when": ("scene", "run"), "on": "runner", "eye": (6.0, -5.2, 1.5), "look": (-0.8, 0.0, 0.95), "fov": 40.0, "cut": True},
        {"when": ("word", "and", "run", 0.001), "on": "goal", "eye": (9.5, 14.5, 1.4), "look": (-2.0, 17.0, 1.2), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "run"), "on": "goal", "eye": (11.5, 15.2, 1.5), "look": (4.0, 17.0, 1.3), "fov": 36.0},
        {"when": ("scene", "close"), "on": "spot", "eye": (-4.5, 22.0, 3.4), "look": (-0.6, -12.0, 2.2), "fov": 27.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "spot", "eye": (-3.6, 20.5, 2.8), "look": (-0.6, -9.0, 1.9), "fov": 30.0},
    ],
    "celebrate": {"yard": 101.5, "overM": 3.0},
    # how everyone starts and stops: a man stands until he has gone "stillM", is at a full sprint by
    # "gatherM", and pulls up over "pullUpM"
    "gait": {"stillM": 0.3, "gatherM": 3.0, "pullUpM": 1.5, "cutM": 15.0},
    "hands": {"giveS": 0.8, "readyS": 0.6, "tuckS": 0.35, "followS": 1.0, "turnBow": 0.6, "upfield": (0.35, -1.0)},
    "spin": {"kickRadS": 9.0, "throwRadS": 25.0}, "teeLean": (0.12, 0.0, 1.0),
    "reveal": {"lineS": 0.6, "trailFades": 1.6},
    "hide": (0.0, 0.0, -50.0),
}
UP, DOWN = (1.0, 0.0), (-1.0, 0.0)


def yard_x(yard):
    """The x of a yard line counted from the return team's own goal line."""
    return lerp(-football.goal_line_x(), football.goal_line_x(), yard / 100)


def _toward(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    football.field()
    lighting.stadium_day(football.DAY)
    spot = (yard_x(CFG["lineYard"]), 0.0)

    def at(place, z=0.0):
        """A CFG place on the field."""
        return (spot[0] + place[0], spot[1] + place[1], place[2] if len(place) > 2 else z)

    KO, PA, TH, RU, G, HA = (CFG[k] for k in ("kick", "passer", "throw", "runner", "gait", "hands"))
    tee = (yard_x(CFG["kickFromYard"]), 0.0)
    g = (0.0, 0.0, -CFG["gravityMs2"])
    kick = Flight((*tee, KO["teeM"]), at(KO["at"]), g, KO["seconds"])
    kicked = KO["landS"] - KO["seconds"]
    ball = football.ball()
    kicker = football.Kicker(CFG["dark"], tee, kicked)
    taker = football.Player("taker", 1.82, CFG["light"])
    passer = football.Player("passer", 1.88, CFG["light"])
    runner = football.Player("runner", 1.85, CFG["light"])
    blockers = [football.Player(f"blocker {i}", 1.88, CFG["light"]) for i in range(len(CFG["blockers"]["at"]))]
    chasers = [football.Player(f"chaser {i}", 1.84, CFG["dark"]) for i in range(len(CFG["chasers"]))]

    throws_at, catches_at = at(PA["throwsAt"]), at(TH["to"])
    aim = _toward(throws_at, catches_at)
    passer.throw(throws_at, aim, 1.0)
    let_go = list(passer.held_ball()[0])
    assert catches_at[0] <= let_go[0], "the throw must not go forward"
    flight = Flight(let_go, catches_at, g, TH["seconds"])
    print(f"released {let_go[0] - spot[0]:.2f} m, caught {catches_at[0] - spot[0]:.2f} m from the 25", flush=True)

    L, OV, A, TR = CFG["line"], CFG["over"], CFG["arrows"], CFG["trail"]
    half = football.DIMENSIONS["halfWidthM"]
    line = draw.tube("the 25", [(spot[0], -half, L["liftM"]), (spot[0], half, L["liftM"])], L["radiusM"], draw.glow("line", L))
    over = mesh.mesh_object("ahead of the line", [(0, -half, 0), (OV["depthM"], -half, 0), (OV["depthM"], half, 0), (0, half, 0)],
                            [(0, 1, 2, 3)], draw.glow("over", OV), smooth=False)
    trail = draw.trail("throw", flight.at, flight.seconds, TR["samples"], TR["radiusM"], draw.glow("trail", TR))
    looks = {k: draw.glow(k, A[k]) for k in ("ok", "no")}
    arrows = []
    for w in A["ways"]:
        way = Vector((*w["way"], 0.0)).normalized()
        obj = draw.arrow(w["word"], A["lengthM"], A["shaftM"], A["head"], looks[w["look"]])
        obj.location = Vector((throws_at[0], throws_at[1], A["liftM"])) + way * A["startM"]
        obj.rotation_euler = Vector((0.0, 0.0, 1.0)).rotation_difference(way).to_euler()
        arrows.append((obj, when(timing, ("word", w["word"], "rule"))))

    clock = Track(timing, CFG["clock"])
    rule_ends = timing.scene("rule")[1]
    shown = [when(timing, k) for k in L["show"]]
    in_hook, hook_ends = when(timing, L["hook"]), timing.scene("hook")[1]
    ahead = [when(timing, OV[k]) for k in ("from", "to")]
    here = {"runner": at(RU["waitsAt"])}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "spot": lambda: (*spot, 0.0), "tee": lambda: (*tee, 0.0), "thrower": lambda: throws_at,
        "runner": lambda: here["runner"], "goal": lambda: (yard_x(100), 0.0, 0.0)})
    caught_s = TH["seconds"]

    def returning(tau):
        """The runner after his catch: how far he has got and where he is."""
        s = max(0.0, tau - caught_s)
        gone = RU["speedMs"] * (s - RU["gainS"] * (1 - math.exp(-s / RU["gainS"])))
        start = at(RU["waitsAt"])
        return gone, (start[0] + gone, lerp(start[1], RU["laneM"], ease(gone / G["cutM"])))

    def move_passer(tau):
        meets, thrower, start = at(PA["meets"]), throws_at, at(PA["from"])
        if tau < CFG["handS"]:
            k = progress(tau, CFG["handS"] - HA["giveS"], CFG["handS"])
            passer.run(lerp3(start, meets, k), _toward(start, meets), math.dist(start, meets) * k, amount=k)
        elif tau < PA["stopS"]:
            k = progress(tau, CFG["handS"], PA["stopS"])
            passer.run(lerp3(meets, thrower, k), _toward(meets, thrower), math.dist(meets, thrower) * k, tucked=ease(4 * k))
        elif tau < -PA["windupS"]:
            k = ease(progress(tau, PA["stopS"], -PA["windupS"]))
            way = Vector(HA["upfield"]).lerp(Vector(aim), k)              # he turns through upfield
            passer.throw(thrower, (way.x + HA["turnBow"] * math.sin(math.pi * k), way.y), 0.0)
        else:
            passer.throw(thrower, aim, 1.0 + tau / PA["windupS"] if tau < 0 else 1.0 + tau / HA["followS"])

    def move_runner(tau):
        gone, xy = returning(tau)
        here["runner"] = (*xy, 0.0)
        body_way = UP if gone > G["stillM"] else _toward(xy, throws_at)
        if xy[0] > yard_x(CFG["celebrate"]["yard"]):
            up = {j: a for j, a in poses.CELEBRATE.items() if j.endswith("_r")}
            k = ease((xy[0] - yard_x(CFG["celebrate"]["yard"])) / CFG["celebrate"]["overM"])
            runner.stand(xy, UP, poses.onto(poses.onto(poses.sprint(gone / poses.STRIDE_M), football.POSES["tuck"], 1.0), up, k))
        elif gone > G["stillM"]:
            runner.run(xy, UP, gone, tucked=1.0, amount=min(1.0, gone / G["gatherM"]))
        else:
            k = ease(progress(tau, caught_s - HA["readyS"], caught_s))
            tuck = ease(progress(tau, caught_s, caught_s + HA["tuckS"]))
            runner.stand(xy, body_way, poses.onto(poses.onto(football.POSES["stance"], football.POSES["catch"], k * (1 - tuck)),
                                                  football.POSES["tuck"], tuck))

    def move_ball(tau):
        if tau < kicked:
            football.point_ball(ball, (*tee, KO["teeM"]), CFG["teeLean"])
        elif tau < KO["landS"]:
            s = tau - kicked
            football.point_ball(ball, kick.at(s), (math.cos(CFG["spin"]["kickRadS"] * s), 0.0, math.sin(CFG["spin"]["kickRadS"] * s)))
        elif tau < CFG["handS"]:
            football.point_ball(ball, *taker.tucked_ball())
        elif tau < PA["stopS"]:
            football.point_ball(ball, *passer.tucked_ball())
        elif tau < 0:
            football.point_ball(ball, *passer.held_ball())
        elif tau < caught_s:
            football.point_ball(ball, flight.at(tau), (*aim, 0.0), spin=CFG["spin"]["throwRadS"] * tau)
        else:
            football.point_ball(ball, *runner.tucked_ball())

    def move_others(tau):
        taker.stand(at(CFG["catcher"]["at"]), UP, poses.onto(football.POSES["stance"], football.POSES["catch"], 1.0)
                    if tau < KO["landS"] else poses.onto(football.POSES["stance"], football.POSES["tuck"], 1.0))
        gone, xy = returning(tau)
        for b, place in zip(blockers, CFG["blockers"]["at"]):
            start = at(place)
            if gone > G["stillM"]:
                ran = gone * CFG["blockers"]["pace"]
                b.run((start[0] + ran, start[1]), UP, ran + start[1], amount=min(1.0, gone / G["gatherM"]))
            else:
                b.stand(start, UP, football.POSES["stance"])
        for i, (c, spec) in enumerate(zip(chasers, CFG["chasers"])):
            start, stop = at(spec["from"]), at(spec["to"])
            whole = math.dist(start, stop)
            if gone > 6.0 and i < len(CFG["pursuers"]):
                dx, dy = CFG["pursuers"][i]
                c.run((xy[0] + dx, xy[1] + dy), UP, gone + 1.7 * i)
                continue
            left = max(0.0, min(whole, -tau * CFG["chaseMs"]))
            way = _toward(start, stop)
            if left > 0:
                c.run(lerp3(start, stop, 1 - left / whole), way, whole - left, amount=min(1.0, left / G["pullUpM"]))
            else:
                c.stand(stop, way, football.POSES["block"])

    def update(t):
        tau = clock.at(t)
        kicker.update(tau)
        move_passer(tau)
        move_runner(tau)
        move_others(tau)
        move_ball(tau)
        flown = max(0.0, tau) / flight.seconds
        draw.reveal(trail, 0.0, min(1.0, flown) if 0 < flown < CFG["reveal"]["trailFades"] else 0.0)
        for obj, start in arrows:
            obj.scale = [ease(progress(t, start - 0.1, start - 0.1 + A["growS"])) if t < rule_ends else 0.0] * 3
        if t < hook_ends:
            k = ease(progress(t, in_hook, in_hook + CFG["reveal"]["lineS"]))
        else:
            k = ease(progress(t, shown[0], shown[0] + CFG["reveal"]["lineS"])) if t < shown[1] else 0.0
        draw.reveal(line, 0.0, k)
        over.location = (spot[0] + L["radiusM"], 0.0, L["liftM"] * 0.5) if ahead[0] <= t < ahead[1] else CFG["hide"]
        cam.update(t)

    movers = [kicker.man, taker, passer, runner, *blockers, *chasers]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (over, ("location",)), *cam.targets(),
                              *[(obj, ("scale",)) for obj, _ in arrows], *[x for p in movers for x in p.targets()],
                              *draw.reveal_targets(line), *draw.reveal_targets(trail)],
             cuts=[*cam.cuts(), *(k["t"] for k in clock.keys if k.get("cut")), *shown, *ahead])
