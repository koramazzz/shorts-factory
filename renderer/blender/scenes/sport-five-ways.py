"""sport-five-ways: who scored five goals five different ways in one game? A quiz with three clues.

The scorer (dark kit) carries the puck up the ice as the question is asked; then five quick shots,
one per way, each with the men that situation puts on the ice around him: even strength, a man
down, a man up, a penalty shot, and no goalkeeper at all. Confetti falls for the date, the puck
crosses the empty net's line for the last second, he sets up a team-mate for the assists, and the
close runs into the start of the video again."""
import math
import random

from mathutils import Vector

from lib import draw, mesh, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import ease, facing_deg, lerp, lerp3
from lib.timing import progress
from sports import hockey

CFG = {
    "dark": (0.045, 0.05, 0.06), "light": (0.62, 0.62, 0.60),
    "hero": {"height": 1.93}, "others": 1.85, "strideHz": 1.2, "handleHz": 1.6, "handleDeg": 12.0,
    "goalieAheadM": 1.25, "far": (0.0, 60.0),            # where a man out of the shot waits: beyond the stands
    # the scorer's rush up the middle of the ice (metres along it, y), by the narration
    "rush": [{"when": ("scene", "hook"), "v": -23.0}, {"when": ("sceneEnd", "hook"), "v": 14.0, "hold": True},
             {"when": ("scene", "loop"), "v": -26.0, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -23.0}],
    "rushX": 1.5, "rushScenes": ("hook", "loop"), "rushRivals": [(-2.2, -2.6), (1.9, -3.6)],
    # the five goals: on its word; where he shoots from (metres out from the goal line, to his right),
    # who else is there (same frame), and where the puck goes in (side, height)
    "ways": [
        {"word": "full", "from": (8.5, -2.2), "mates": [(6.5, 3.2), (11.5, 1.0)], "rivals": [(5.2, -0.7), (6.0, 2.2)], "in": (0.62, 0.95)},
        {"word": "man down", "from": (7.5, 2.4), "mates": [], "rivals": [(5.6, 3.9), (8.6, 0.6), (4.4, 0.9)], "in": (-0.66, 0.30)},
        {"word": "man up", "from": (9.5, 1.2), "mates": [(4.5, -2.6), (7.5, 4.0), (11.8, -2.4)], "rivals": [(5.4, 0.3)], "in": (0.60, 0.35)},
        {"word": "penalty", "from": (5.0, 0.6), "mates": [], "rivals": [], "in": (-0.62, 1.00)},
        {"word": "empty", "from": (12.0, -1.0), "mates": [], "rivals": [(11.4, 1.6)], "in": (0.1, 0.15), "noGoalie": True},
    ],
    "waysScene": "ways", "shotShare": 0.42, "puckMs": 24.0, "driftMs": 2.2, "saveReach": 0.34,
    "slide": {"scene": "clue2", "to": ("word", "1 second", "clue2"), "fromM": 17.0, "x": (-0.8, 0.25), "restM": 0.55, "lampLagS": 0.1},
    "assist": {"scene": "clue3", "hero": (7.4, -1.7), "mate": (5.2, 2.0), "rival": (3.6, -1.6), "pass": ("word", "set", "clue3"),
               "passS": 0.55, "holdS": 0.35, "shotS": 0.22, "in": (-0.55, 0.45)},
    "alone": {"y": 2.0, "facing": (0.2, -1.0), "glideMs": 0.35},          # the date, the countdown and the answer
    "cheer": {"scene": "answer", "seconds": 0.4, "stickUp": (0.35, 0.25, 1.35)},
    "confetti": {"scenes": ("clue1", "answer"), "count": 90, "boxM": (3.4, 3.0, 5.5), "fallMs": 0.9, "swayM": 0.22, "swayHz": 0.45,
                 "spinHz": 0.7, "sizeM": (0.055, 0.03), "seed": 5,
                 "colors": [(1.0, 0.72, 0.10), (0.95, 0.95, 0.95), (0.20, 0.55, 1.0), (1.0, 0.20, 0.15)], "strength": 1.3},
    "lampW": 130.0,
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 6.0, "alpha": 0.9, "radiusM": 0.022},
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "hero", "eye": (2.0, 6.4, 1.0), "look": (-0.2, 0.0, 1.35), "fov": 38.0},
        {"when": ("sceneEnd", "hook"), "on": "hero", "eye": (-1.6, 5.0, 0.8), "look": (-0.1, 0.0, 1.45), "fov": 40.0},
        {"when": ("word", "full", "ways", -0.12), "on": "net", "eye": (-3.4, -13.0, 2.3), "look": (0.2, -2.4, 0.9), "fov": 38.0, "cut": True},
        {"when": ("word", "man down", "ways"), "on": "net", "eye": (5.6, -12.6, 2.0), "look": (1.0, -3.6, 0.8), "fov": 40.0, "cut": True},
        {"when": ("word", "man up", "ways"), "on": "net", "eye": (2.6, 2.9, 2.6), "look": (0.2, -5.0, 0.6), "fov": 46.0, "cut": True},
        {"when": ("word", "penalty", "ways"), "on": "net", "eye": (3.6, -9.0, 1.7), "look": (0.3, -2.8, 0.95), "fov": 44.0, "cut": True},
        {"when": ("word", "empty", "ways"), "on": "net", "eye": (-2.4, -16.0, 1.9), "look": (0.0, -3.0, 0.7), "fov": 34.0, "cut": True},
        {"when": ("scene", "clue1"), "on": "hero", "eye": (2.4, -5.4, 0.8), "look": (0.0, 0.0, 1.45), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "clue1"), "on": "hero", "eye": (1.0, -5.0, 0.8), "look": (0.0, 0.0, 1.50), "fov": 40.0},
        {"when": ("scene", "clue2"), "on": "puck", "eye": (0.5, -2.4, 0.42), "look": (0.0, 3.0, 0.45), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "clue2"), "on": "puck", "eye": (1.1, -3.2, 0.60), "look": (0.0, 1.5, 0.50), "fov": 44.0},
        {"when": ("scene", "clue3"), "on": "net", "eye": (0.4, -15.5, 3.6), "look": (0.1, -4.0, 0.5), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "clue3"), "on": "net", "eye": (0.9, -14.0, 3.0), "look": (0.2, -3.6, 0.6), "fov": 44.0},
        {"when": ("scene", "ask"), "on": "hero", "eye": (3.2, -3.4, 0.5), "look": (0.0, 0.0, 1.55), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "ask"), "on": "hero", "eye": (1.4, -3.4, 0.6), "look": (0.0, 0.0, 1.85), "fov": 40.0},
        {"when": ("scene", "answer"), "on": "hero", "eye": (0.9, -5.2, 1.0), "look": (0.0, 0.0, 1.45), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "answer"), "on": "hero", "eye": (-0.9, -5.8, 0.9), "look": (0.0, 0.0, 1.50), "fov": 42.0},
        {"when": ("scene", "loop"), "on": "hero", "eye": (2.7, 6.7, 1.05), "look": (-0.2, 0.0, 1.35), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "hero", "eye": (2.0, 6.4, 1.0), "look": (-0.2, 0.0, 1.35), "fov": 38.0},
    ],
}
UP_ICE = (0.0, 1.0)


class Confetti:
    """Paper falling through a box of air round a point, each piece swaying and turning; the same
    fall every time (seeded)."""

    def __init__(self):
        C = CFG["confetti"]
        rand = random.Random(C["seed"])
        mats = [draw.glow(f"paper {i}", {"color": c, "strength": C["strength"], "alpha": 1.0}) for i, c in enumerate(C["colors"])]
        w, h = (x / 2 for x in C["sizeM"])
        self.pieces = [(mesh.mesh_object(f"confetti {i}", [(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [(0, 1, 2, 3)],
                                         mats[i % len(mats)], smooth=False), [rand.random() for _ in range(5)]) for i in range(C["count"])]

    def fall(self, t, centre):
        """Falling round centre at video second t; centre None: put away."""
        C = CFG["confetti"]
        bx, by, bz = C["boxM"]
        for obj, (a, b, c, d, e) in self.pieces:
            if centre is None:
                obj.location, obj.scale = (*CFG["far"], 0.0), (0.0, 0.0, 0.0)
                continue
            z = bz * ((c - t * C["fallMs"] * (0.7 + 0.6 * d) / bz) % 1.0)
            sway = C["swayM"] * math.sin(2 * math.pi * (C["swayHz"] * t + e))
            obj.location = (centre[0] + bx * (a - 0.5) + sway, centre[1] + by * (b - 0.5), z)
            obj.rotation_euler = (2 * math.pi * (C["spinHz"] * t + d), 2 * math.pi * (C["spinHz"] * t * 0.6 + e), 0.0)
            obj.scale = (1.0, 1.0, 1.0)

    def targets(self):
        return [obj for obj, _ in self.pieces]


def _toward(a, b):
    d = Vector((b[0] - a[0], b[1] - a[1]))
    return tuple(d.normalized())


def build(timing):
    hockey.rink()
    hockey.lights()
    net_back = hockey.goal(1)
    hockey.goal(-1)
    lit, unlit, lamp = hockey.goal_lamp(1)
    gl, puck_z = hockey.goal_line_y(), hockey.DIMENSIONS["puckM"][1] / 2
    puck = hockey.puck()
    hero = hockey.Skater("hero", CFG["hero"]["height"], CFG["dark"])
    most = {side: max(len(w[side]) for w in CFG["ways"]) for side in ("mates", "rivals")}
    mates = [hockey.Skater(f"mate {i}", CFG["others"] + 0.02 * i, CFG["dark"]) for i in range(most["mates"])]
    rivals = [hockey.Skater(f"rival {i}", CFG["others"] + 0.03 * i, CFG["light"]) for i in range(most["rivals"])]
    goalie = hockey.Goalie("goalie", CFG["others"], CFG["light"])
    confetti = Confetti()

    spans = {sid: timing.scene(sid) for sid in timing.scenes}
    starts = [when(timing, ("word", w["word"], CFG["waysScene"])) for w in CFG["ways"]]
    ends = [*starts[1:], spans[CFG["waysScene"]][1]]
    starts[0] = spans[CFG["waysScene"]][0]
    rush = Track(timing, CFG["rush"])
    A, S, AL, CH = CFG["assist"], CFG["slide"], CFG["alone"], CFG["cheer"]
    slid, passed = when(timing, S["to"]), when(timing, A["pass"])
    here = {"hero": (0.0, 0.0, 0.0), "puck": (0.0, 0.0, 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "hero": lambda: here["hero"], "puck": lambda: here["puck"], "net": lambda: (0.0, gl, 0.0)})

    def ice(place):
        """A CFG place in front of the goal: metres out from its line, metres to the right of a man facing it."""
        return (place[1], gl - place[0])

    def carrying(skater, xy, heading, t, stride=1.0):
        """Skate with the puck: returns where it lies against the blade."""
        deg = hockey.SHOT["carryDeg"] + CFG["handleDeg"] * math.sin(2 * math.pi * CFG["handleHz"] * t)
        heel, lean = skater.set(xy, heading, hockey.stride(hockey.POSES["carry"], t, CFG["strideHz"], stride), deg)
        return skater.puck_spot(heel, lean)

    def shooting(skater, xy, target, k):
        """The wrist shot at k: returns where the puck is while it is on his blade."""
        pose, deg = hockey.wrist_shot(k)
        heel, lean = skater.set(xy, _toward(xy, target), pose, deg)
        return skater.puck_spot(heel, lean)

    def goal_from(name, skater, place, into):
        """A shot from a CFG place: its target in the goal's mouth, where the puck leaves his blade, its trail."""
        target = (into[0], gl, into[1])
        origin = shooting(skater, ice(place), target, 1.0)
        return target, origin, draw.tube(f"shot {name}", [origin, target], T["radiusM"], trail_mat)

    def fly(shot, since):
        """The puck on its way in, since seconds after the release: its place, and whether it is in."""
        target, origin, trail = shot
        k = since * CFG["puckMs"] / (Vector(target) - Vector(origin)).length
        draw.reveal(trail, 0.0, min(1.0, k))
        if k < 1.0:
            return lerp3(origin, target, k), False
        return lerp3(target, (target[0], net_back[1], puck_z), ease(k - 1.0)), True

    def others(ours, theirs, t):
        """Everyone else, gliding toward the net; those a situation leaves out are off the ice."""
        for men, places, facing in ((mates, ours, UP_ICE), (rivals, theirs, None)):
            for i, man in enumerate(men):
                xy = places[i] if i < len(places) else (CFG["far"][0] + 2 * i, CFG["far"][1])
                man.set(xy, facing or _toward(xy, here["hero"]), hockey.stride(hockey.POSES["glide"], t + i, CFG["strideHz"], 0.5),
                        hockey.SHOT["carryDeg"])

    def guard(target=None, k=0.0, present=True):
        """The goalkeeper, stretching toward the puck and a little late."""
        if not present:
            goalie.set(CFG["far"], (0.0, -1.0))
            return
        side = "_r" if target and target[0] > 0 else "_l"
        way = 0.0 if target is None else (-1.0 if side == "_r" else 1.0)
        lift = 0.0 if target is None else target[2] - hockey.GUARD[side][2]
        goalie.set((0.1 * (target[0] if target else 0.0) * k, gl - CFG["goalieAheadM"]), (0.0, -1.0),
                   reach=(way * CFG["saveReach"] * k, 0.0, lift * k * 0.6), side=side)

    def one_way(i, t):
        """The i-th goal: he drifts in, shoots at shotShare of its time, and it goes in."""
        w, t0, t1 = CFG["ways"][i], starts[i], ends[i]
        shot = lerp(t0, t1, CFG["shotShare"])
        drift = CFG["driftMs"] * (t - shot)
        xy = ice((w["from"][0] - drift, w["from"][1]))
        target = shots[i][0]
        here["hero"] = (*xy, 0.0)
        spot = shooting(hero, xy, target, progress(t, t0, shot))
        others([ice((x - drift, y)) for x, y in w["mates"]], [ice((x - 0.5 * drift, y)) for x, y in w["rivals"]], t)
        guard(target, ease(progress(t, shot, shot + 0.3)), not w.get("noGoalie"))
        return (spot, False) if t < shot else fly(shots[i], t - shot)

    def set_up(t):
        """The assist: he slides it across and his mate scores."""
        h, m, target = ice(A["hero"]), ice(A["mate"]), mate_shot[0]
        here["hero"] = (*h, 0.0)
        shot = passed + A["passS"] + A["holdS"]
        others([m], [ice(A["rival"])], t)
        on_mate = shooting(mates[0], m, target, progress(t, shot - A["shotS"] * 2, shot))
        guard(target, ease(progress(t, shot, shot + 0.3)))
        on_hero = shooting(hero, h, m, progress(t, passed - A["shotS"] * 2, passed))
        if t < passed:
            return on_hero, False
        if t < passed + A["passS"]:
            return lerp3(on_hero, on_mate, progress(t, passed, passed + A["passS"])), False
        if t < shot:
            return on_mate, False
        return fly(mate_shot, t - shot)

    def alone(t, now):
        """He glides at centre ice; for the answer his arms and his stick go up."""
        xy = (AL["glideMs"] * (t - spans[now][0]), AL["y"])
        here["hero"] = (*xy, 0.0)
        if now != CH["scene"]:
            heel, lean = hero.set(xy, AL["facing"], hockey.POSES["glide"], hockey.SHOT["carryDeg"])
            return hero.puck_spot(heel, lean), False
        k = ease(progress(t, spans[now][0], spans[now][0] + CH["seconds"]))
        f = hero.fig
        f.place((*xy, 0.0), facing_deg(AL["facing"]))
        f.pose(poses.mix(hockey.POSES["glide"], {**poses.CELEBRATE, "fingers_r": (70, 40, 0)}, k))
        f.plant(hockey.skate_height())
        top = Vector(f.position("wrist_r"))
        tip = top + Vector(CH["stickUp"])
        hero.stick.hold(top, tip, (1.0, 0.0))
        return (xy[0], xy[1] + 1.0, puck_z), False

    T = CFG["trail"]
    trail_mat = draw.glow("trail", T)
    shots = [goal_from(w["word"], hero, w["from"], w["in"]) for w in CFG["ways"]]
    mate_shot = goal_from("assist", mates[0], A["mate"], A["in"])
    trails = [trail for *_, trail in (*shots, mate_shot)]

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        for trail in trails:
            draw.reveal(trail, 0.0, 0.0)
        if now == CFG["waysScene"]:
            at, scored = one_way(max(j for j, s in enumerate(starts) if t >= s), t)
        elif now == A["scene"]:
            at, scored = set_up(t)
        else:
            guard(present=now != S["scene"])
            if now in CFG["rushScenes"]:
                y = rush.at(t)
                here["hero"] = (CFG["rushX"], y, 0.0)
                at, scored = carrying(hero, here["hero"], UP_ICE, t), False
                others([], [], t)
                for man, (dx, dy) in zip(rivals, CFG["rushRivals"]):
                    man.set((CFG["rushX"] + dx, y + dy), UP_ICE, hockey.stride(hockey.POSES["carry"], t + dx, CFG["strideHz"]), hockey.SHOT["carryDeg"])
            else:
                at, scored = alone(t, now)
                others([], [], t)
            if now == S["scene"]:
                k = progress(t, spans[now][0], slid)
                y = gl - S["fromM"] * (1 - k) + S["restM"] * ease(progress(t, slid, slid + 0.5))
                at, scored = (lerp(*S["x"], k), y, puck_z), t >= slid + S["lampLagS"]
        puck.location = here["puck"] = tuple(at)
        lit.hide_render, unlit.hide_render = not scored, scored
        lamp.energy = CFG["lampW"] if scored else 0.0
        confetti.fall(t, here["hero"] if now in CFG["confetti"]["scenes"] else None)
        cam.update(t)

    rig.bake(timing, update, [(puck, ("location",)), (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)),
                              *cam.targets(), *confetti.targets(), *goalie.targets(), *hero.targets(),
                              *[x for man in (*mates, *rivals) for x in man.targets()],
                              *[x for trail in trails for x in draw.reveal_targets(trail)]],
             cuts=[*cam.cuts(), *starts, *(a for a, _ in spans.values())])
