"""sport-wrong-way: 66 yards, all alone, into his own end zone.

The dark team's own goal is at -X, and that is the way he runs. Where he is comes from one track in
yards from that goal, which jumps with the cuts, so every shot shows a real sprint. Ends in the end
zone: he throws the ball away, a light player pats his arm, and the zone glows red."""
import math

from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Bounce, Flight, ease
from lib.timing import progress
from sports import football

LIGHT, DARK, OWN = None, (0.05, 0.055, 0.07), -1             # OWN: the end of the field that is his own
CFG = {
    "heroM": 1.93, "menM": 1.86, "laneM": -11.0,
    "light": {**football.DAY, "floods": [{"azimuthDeg": -58, "elevationDeg": 50, "strength": 4.8}]},     # the sun in his face
    "run": [                                                # his yards from his own goal line, by the narration
        {"when": ("scene", "hook"), "v": 48.0},
        {"when": ("word", "So", "hook", -0.05), "v": 28.0, "hold": True},
        {"when": ("word", "So", "hook", -0.049), "v": -5.0, "cut": True},
        {"when": ("scene", "when"), "v": 80.0, "cut": True},
        {"when": ("word", "Jim", "scoop", -0.6), "v": 80.0},
        {"when": ("word", "scoops", "scoop", 0.15), "v": 66.0},
        {"when": ("sceneEnd", "scoop"), "v": 52.0, "hold": True},
        {"when": ("scene", "run"), "v": 60.0, "cut": True},
        {"when": ("word", "The 50", "run", 0.35), "v": 50.0},
        {"when": ("word", "The 20", "run", -0.1), "v": 45.0, "hold": True},
        {"when": ("word", "The 20", "run", -0.099), "v": 24.0, "cut": True},
        {"when": ("word", "Nobody", "run", -0.05), "v": 15.0, "hold": True},
        {"when": ("word", "Nobody", "run", -0.049), "v": 38.0, "cut": True},
        {"when": ("sceneEnd", "run"), "v": 24.0, "hold": True},
        {"when": ("scene", "yell"), "v": 32.0, "cut": True},
        {"when": ("sceneEnd", "yell"), "v": 6.0, "hold": True},
        {"when": ("scene", "oops"), "v": 1.5, "cut": True},
        {"when": ("word", "ball", "oops"), "v": -5.0},
    ],
    # the fumble: who loses the ball where (yards, metres beside the lane), when, and how it bounces to where he gets it
    "fumble": {"yard": 71.0, "sideM": 0.9, "at": ("word", "drops", "scoop"), "velocity": (-2.6, -0.5, 2.0), "gripS": 0.25,
               "bounce": {"restitution": 0.45, "grip": 0.72}, "spinRadS": 9.0, "bendS": 0.45,
               "bend": {"waist": (72, 0, 0), "shoulder_l": (-70, -5, 0), "shoulder_r": (-80, 5, 0), "elbow_l": (-20, 0, 0), "elbow_r": (-15, 0, 0)}},
    # the lines before that snap (metres downfield from the ball's yard, y)
    "lines": {"yard": 64.0, "scene": "when", "light": [(0.9, y * 1.35) for y in range(-3, 4)] + [(4.2, 0.2), (6.0, -1.2), (1.0, 13.0), (1.0, -14.0)],
              "dark": [(-0.9, y * 1.7 + 0.5) for y in (-3, -2, -1, 0, 1, 2)] + [(-4.5, 3.0), (-4.5, -2.6), (-4.0, 12.6), (-4.0, -13.6), (-11.0, 1.0)]},
    "mates": [{"behindM": b, "sideM": s, "arm": a} for b, s, a in ((-0.2, 0.0, "_l"), (0.9, 1.0, "_r"), (1.9, -0.4, "_l"), (3.0, 0.8, "_r"))],
    "sidelineOutM": 1.7,
    "throw": {"from": ("word", "throws", "oops", -0.25), "s": 0.55, "seconds": 1.6, "to": (-9.0, -9.0, 0.3), "spinRadS": 14.0},
    # the man who thanks him: from where (metres from him), how long it takes, and where his hand lands
    "thanks": {"from": (7.0, 2.6), "at": (0.35, 0.78), "start": ("word", "opponent", "oops", -0.5), "arrive": ("word", "pats", "oops"),
               "patHz": 2.2, "patM": 0.05, "armUp": 0.35},
    "sink": {"at": ("word", "thanks", "oops"), "s": 0.7, "pose": {"neck": (34, 0, 0), "waist": (12, 0, 0), "shoulder_l": (4, -10, 0), "shoulder_r": (4, 10, 0)}},
    "ending": {"mates": [((-1.25, 0.5), (0.5, -0.4)), ((1.2, 0.55), (-0.5, -0.4)), ((-0.6, 1.5), (0.3, -1.0)), ((0.75, 1.6), (-0.3, -1.0))],
               "facing": (0.0, -1.0), "up": ("word", "look", "close"), "s": 0.4, "hopM": 0.14, "hopS": 0.6},
    "zone": {"from": ("word", "own", "why"), "to": ("sceneEnd", "why"), "liftM": 0.03, "look": {"color": (0.95, 0.03, 0.02), "strength": 1.4, "alpha": 0.55}},
    "fStop": 6.3,
    "camera": [
        {"when": ("scene", "hook"), "on": "hero", "eye": (-6.4, 2.2, 1.0), "look": (0.5, 0.0, 1.08), "fov": 40.0},
        {"when": ("word", "So", "hook", -0.05), "on": "hero", "eye": (-4.6, 1.5, 0.9), "look": (0.5, 0.0, 1.12), "fov": 40.0},
        {"when": ("word", "So", "hook", -0.049), "on": "hero", "eye": (-3.3, 1.9, 1.45), "look": (0.1, 0.35, 1.32), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "hero", "eye": (-2.8, 1.75, 1.45), "look": (0.1, 0.35, 1.36), "fov": 40.0},
        {"when": ("scene", "when"), "on": "snap", "eye": (-15.0, -12.0, 8.5), "look": (0.0, 0.0, 0.6), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "when"), "on": "snap", "eye": (-10.5, -8.5, 4.6), "look": (0.4, 0.0, 0.8), "fov": 42.0},
        {"when": ("scene", "scoop"), "on": "fumble", "eye": (-5.6, -3.4, 1.0), "look": (-0.2, 0.2, 0.85), "fov": 44.0, "cut": True},
        {"when": ("word", "scoops", "scoop"), "on": "fumble", "eye": (-8.6, -3.2, 0.9), "look": (-3.8, 0.0, 0.75), "fov": 42.0},
        {"when": ("word", "up", "scoop", 0.05), "on": "hero", "eye": (4.2, 0.9, 2.3), "look": (-7.0, -0.1, 0.9), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "scoop"), "on": "hero", "eye": (3.8, 0.8, 2.2), "look": (-7.0, -0.1, 0.9), "fov": 44.0},
        {"when": ("scene", "run"), "on": "hero", "eye": (-1.4, -5.6, 1.3), "look": (0.5, 0.0, 1.0), "fov": 42.0, "cut": True},
        {"when": ("word", "The 20", "run", -0.099), "on": "hero", "eye": (-7.5, -1.2, 3.4), "look": (0.8, 0.0, 0.7), "fov": 40.0, "cut": True},
        {"when": ("word", "Nobody", "run", -0.049), "on": "hero", "eye": (10.0, 6.0, 8.5), "look": (-4.0, 0.0, 0.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "run"), "on": "hero", "eye": (13.0, 7.0, 11.0), "look": (-4.0, 0.0, 0.0), "fov": 48.0},
        {"when": ("scene", "yell"), "on": "sideline", "eye": (-3.0, -7.4, 2.0), "look": (-0.1, 3.0, 1.15), "fov": 54.0, "cut": True},
        {"when": ("sceneEnd", "yell"), "on": "sideline", "eye": (-2.4, -6.6, 1.8), "look": (0.1, 3.0, 1.15), "fov": 54.0},
        {"when": ("scene", "oops"), "on": "hero", "eye": (-5.2, -2.6, 1.0), "look": (0.6, 0.2, 1.35), "fov": 46.0, "cut": True},
        {"when": ("word", "Then", "oops", -0.05), "on": "hero", "eye": (-4.6, -2.8, 1.0), "look": (0.2, 0.2, 1.35), "fov": 46.0},
        {"when": ("word", "Then", "oops"), "on": "zone", "eye": (-3.7, 2.2, 1.45), "look": (0.2, 0.35, 1.28), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "oops"), "on": "zone", "eye": (-2.9, 1.8, 1.45), "look": (0.1, 0.35, 1.34), "fov": 40.0},
        {"when": ("scene", "why"), "on": "zone", "eye": (-9.5, -7.0, 2.6), "look": (2.0, 2.2, 1.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "zone", "eye": (-15.0, -10.0, 7.5), "look": (3.0, 4.6, 0.6), "fov": 50.0},
        {"when": ("scene", "close"), "on": "zone", "eye": (0.6, -4.6, 1.1), "look": (0.0, 0.4, 1.30), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "zone", "eye": (-0.3, -3.9, 1.0), "look": (0.0, 0.4, 1.42), "fov": 42.0},
    ],
    "away": (0.0, 75.0),
}
HOME, BACK = (float(OWN), 0.0), (-float(OWN), 0.0)            # toward his own goal, and the right way


def _x(yard):
    return football.yard_line_x(yard, OWN)


def _lines():
    """Both teams in their stance before the snap; returns the men and their places."""
    L, P, spots = CFG["lines"], football.POSES, []
    for side, kit, way in (("light", LIGHT, HOME), ("dark", DARK, BACK)):
        for i, (dx, y) in enumerate(L[side]):
            man = football.Player(f"{side} line {i}", CFG["menM"] + 0.02 * (i % 4), kit)
            man.stand((_x(L["yard"]) + dx, y), way, P["set"] if abs(dx) < 1.0 and abs(y) < 9 else P["block"])
            spots.append((man, man.fig.root.location.copy()))
    return spots


def build(timing):
    football.field(posts_on_goal_line=True)
    lighting.stadium_day(CFG["light"])
    lane, F, H, K, S, E, Z = (CFG[k] for k in ("laneM", "fumble", "throw", "thanks", "sink", "ending", "zone"))
    hero = football.Player("hero", CFG["heroM"], DARK)
    loser, thanker = football.Player("loser", CFG["menM"], LIGHT), football.Player("thanker", CFG["menM"] + 0.02, LIGHT)
    mates = [football.Player(f"mate {i}", CFG["menM"] + 0.03 * (i % 3), DARK) for i in range(len(CFG["mates"]))]
    line_men, ball = _lines(), football.ball()
    P, D = football.POSES, football.DIMENSIONS
    ends = sorted((_x(0.0), football.end_line_x(OWN)))
    zone = mesh.mesh_object("own end zone", [(x, y, 0) for x, y in ((ends[0], -D["halfWidthM"]), (ends[1], -D["halfWidthM"]),
                                                                   (ends[1], D["halfWidthM"]), (ends[0], D["halfWidthM"]))],
                            [(0, 1, 2, 3)], draw.glow("own end zone", Z["look"]), smooth=False)
    run, spans = Track(timing, CFG["run"]), {sid: timing.scene(sid) for sid in timing.scenes}
    at = {name: when(timing, key) for name, key in {
        "drop": F["at"], "scoop": ("word", "scoops", "scoop", 0.15), "throw": H["from"], "start": K["start"], "arrive": K["arrive"],
        "sink": S["at"], "up": E["up"], "red": Z["from"], "redOff": Z["to"], "thank": ("word", "So", "hook", -0.05)}.items()}
    dropped = (_x(F["yard"]), lane + F["sideM"])
    stop = (_x(-5.0), lane)
    loser.run(dropped, HOME, 0.0, tucked=1.0)
    loose = Bounce(loser.tucked_ball()[0], F["velocity"], D["ballLengthM"] / 3, gravity=9.81, **F["bounce"])
    hero.throw(stop, HOME, 1.0)
    released = Vector(hero.held_ball()[0])
    away = Flight(released, released + Vector(H["to"]), (0.0, 0.0, -9.81), H["seconds"])
    here = {"hero": (0.0, lane, 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "hero": lambda: here["hero"], "snap": lambda: (_x(CFG["lines"]["yard"]), 0.0, 0.0), "fumble": lambda: (*dropped, 0.0), "zone": lambda: (*stop, 0.0),
        "sideline": lambda: (here["hero"][0], OWN * (D["halfWidthM"] + CFG["sidelineOutM"]), 0.0)})

    def pat(t, k):
        """The light player beside him, his hand patting his arm (k: how far he has come)."""
        place = [s + b + (a - b) * k for s, a, b in zip(stop, K["at"], K["from"])]
        gone = math.dist(K["from"], K["at"]) * k
        if k < 1:
            way = Vector((K["at"][0] - K["from"][0], K["at"][1] - K["from"][1])).normalized()
            thanker.run(place, tuple(way), gone, amount=0.7)
            return
        thanker.stand(place, (stop[0] - place[0], stop[1] - place[1]), P["stance"])
        shoulder, elbow = (Vector(hero.fig.position(j)) for j in ("shoulder_r", "elbow_r"))
        lift = Vector((0.0, 0.0, K["patM"] * (1 + math.sin(2 * math.pi * K["patHz"] * t))))
        thanker.fig.reach("_r", shoulder.lerp(elbow, K["armUp"]) + lift + Vector((0.0, 0.10, 0.03)), (0.3, 0.3, -1.0))

    def the_ball(t, now, throwing):
        if now == "scoop" and t < at["scoop"]:
            if t < at["drop"]:
                return loser.tucked_ball()
            s = t - at["drop"]
            return loose.at(s), (math.cos(F["spinRadS"] * s), 0.3, math.sin(F["spinRadS"] * s))
        if now == "oops" and throwing:
            s = t - at["throw"] - H["s"]
            if s < 0:
                return hero.held_ball()
            a = H["spinRadS"] * s
            return away.at(min(s, H["seconds"])), (math.cos(a), 0.0, math.sin(a))
        if now in ("why", "close", "when") or (now == "hook" and t >= at["thank"]):
            return (*CFG["away"], 0.2), (*HOME, 0.0)
        return hero.tucked_ball()

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        x = _x(run.at(t))
        here["hero"] = (x, lane, 0.0)
        throwing, thanked = t >= at["throw"], now == "hook" and t >= at["thank"]
        if now == "close":
            k = ease(progress(t, at["up"], at["up"] + E["s"]))
            hero.stand(stop, E["facing"], poses.mix({**P["stance"], **S["pose"]}, {**poses.STAND, "neck": (-14, 0, 0)}, k))
        elif now == "why" or thanked or (now == "oops" and t >= at["throw"] + 1.5 * H["s"]):
            k = 1.0 if now != "oops" else ease(progress(t, at["sink"], at["sink"] + S["s"]))
            done = at["throw"] + 1.5 * H["s"]                      # arms up once the ball is gone, down as the other man comes
            up = ease(progress(t, done, done + E["s"])) * (1 - ease(progress(t, at["start"], at["arrive"]))) if now == "oops" else 0.0
            hero.stand(stop, HOME, poses.mix(poses.onto(P["stance"], S["pose"], k if now != "hook" else 0.0), poses.CELEBRATE, up))
        elif now == "oops" and throwing:
            hero.throw((x, lane), HOME, (t - at["throw"]) / H["s"])
        else:
            bend = max(0.0, 1.0 - abs(t - at["scoop"]) / F["bendS"]) if now == "scoop" else 0.0
            tucked = ease(progress(t, at["scoop"], at["scoop"] + F["gripS"])) if now == "scoop" else 1.0
            hero.run((x, lane), HOME, x, tucked=tucked)
            if bend > 0:
                body = poses.onto(poses.onto(poses.sprint(x / poses.STRIDE_M), P["tuck"], tucked), F["bend"], ease(bend))
                hero.stand((x, lane), HOME, body)
        if now == "scoop":
            slow = progress(t, at["drop"], at["drop"] + 1.6)
            pose = {**P["stance"], "waist": (30 * slow, 0, 0), "neck": (20 * slow, 0, 0)}
            loser.stand(dropped, HOME, poses.onto(pose, P["tuck"], 1.0 if t < at["drop"] else 0.0))
        else:
            loser.stand(CFG["away"], HOME, P["stance"])
        arriving = progress(t, at["start"], at["arrive"])
        if thanked or (now == "oops" and arriving > 0):
            pat(t, 1.0 if thanked else min(1.0, arriving))
        else:
            thanker.stand((CFG["away"][0] + 2, CFG["away"][1]), HOME, P["stance"])
        for i, (m, spec) in enumerate(zip(mates, CFG["mates"])):
            if now == "close":
                (dx, dy), way = E["mates"][i]
                hop = math.sin(math.pi * ((t / E["hopS"] + 0.3 * i) % 1.0))
                m.stand((stop[0] + dx, stop[1] + dy), way, poses.mix(poses.STAND, poses.CELEBRATE, 0.8 + 0.2 * hop))
                m.fig.plant(E["hopM"] * hop)
                continue
            mx = x + spec["behindM"] if now == "yell" else CFG["away"][0] - 3 - 2 * i
            my = OWN * (D["halfWidthM"] + CFG["sidelineOutM"] + spec["sideM"]) if now == "yell" else CFG["away"][1]
            m.run((mx, my), HOME, x + 1.1 * i)
            wave = 20 * math.sin(2 * math.pi * 1.6 * t + i)
            side = spec["arm"]
            m.stand((mx, my), HOME, {**poses.sprint((x + 1.1 * i) / poses.STRIDE_M), f"shoulder{side}": (-150 + wave, (-1 if side == "_l" else 1) * 14, 0),
                                     f"elbow{side}": (-14, 0, 0)})
        for man, place in line_men:
            man.fig.root.location = place if now == CFG["lines"]["scene"] else (*CFG["away"], 0.0)
        football.point_ball(ball, *the_ball(t, now, throwing))
        zone.location.z = Z["liftM"] if at["red"] <= t < at["redOff"] else -50.0
        cam.update(t)

    movers = [hero, loser, thanker, *mates]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (zone, ("location",)), *[(m.fig.root, ("location",)) for m, _ in line_men],
                              *cam.targets(), *[x for m in movers for x in m.targets()]],
             cuts=[*cam.cuts(), *(k["t"] for k in run.keys if k.get("cut")), *(a for a, _ in spans.values())])
