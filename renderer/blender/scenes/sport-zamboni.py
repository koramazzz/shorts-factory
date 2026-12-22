"""sport-zamboni: the 42-year-old Zamboni driver who went in goal for an NHL team, and won.

The goalkeeper (light kit) faces shots at the +Y net from three shooters; CFG lists every shot,
when it is let go and whether it goes in. Between them: the crease emptied twice, the man in the
stands (street clothes, a gold ring), and the stick that went to the Hall of Fame, alone on the ice."""
import math

from mathutils import Vector

from lib import draw, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import when
from lib.motion import ease, facing_deg, lerp3
from lib.timing import progress
from sports import hockey

CFG = {
    "light": (0.62, 0.62, 0.60), "dark": (0.045, 0.05, 0.06), "goalieM": 1.85, "aheadM": 1.35,
    "shooters": [(9.0, -3.2), (10.5, 0.4), (8.4, 3.4)], "shooterM": 1.86,          # out from the goal line, to the side
    # every shot: when it leaves the stick, who takes it, where it goes on the goal's plane (side, height), saved or in
    "shots": [
        {"at": ("word", "his first", "hook"), "who": 0, "to": (0.62, 0.95), "in": True},
        {"at": ("word", "went in", "hook"), "who": 2, "to": (-0.66, 0.35), "in": True},
        {"at": ("word", "goal", "goals", -0.15), "who": 1, "to": (-0.64, 1.00), "in": True},
        {"at": ("word", "Shot 2", "goals", 0.45), "who": 2, "to": (0.60, 0.30), "in": True},
        *[{"at": ("scene", "saves", 0.25 + 0.42 * i), "who": i % 3, "to": to, "in": False} for i, to in enumerate(
            [(0.62, 0.95), (-0.55, 0.60), (0.45, 0.40), (-0.62, 0.95), (0.55, 0.75), (-0.40, 0.45), (0.62, 0.55), (-0.60, 0.90)])],
    ],
    "puckMs": 24.0, "windupS": 0.34, "saveM": 0.95, "saveReach": 0.48, "saveS": 0.14, "holdS": 0.10, "leanShare": 0.25, "lateShare": 0.35,
    "rebound": {"s": 0.5, "m": (2.4, -2.6)}, "restS": 1.2, "lampW": 130.0,
    "leaves": [{"from": ("word", "loses its", "setup"), "to": ("word", "Then", "setup")},
               {"from": ("word", "Then", "setup", 0.5), "to": ("sceneEnd", "setup")}],
    "leaveTo": (-8.5, 9.0), "leaveMs": 3.4,
    "fan": {"row": 3, "x": 0.4, "heightM": 1.80, "kit": (0.30, 0.09, 0.06), "outfit": {
                "jersey": {"from": 0.532, "sleeve": 0.95, "collarDrop": 0.016, "offset": 0.0162, "smooth": 160,
                           "gap": 0.0038, "folds": (0.0030, 14.0), "solid": 0.0016},
                "pants": {"top": 0.573, "hem": 0.06, "offset": 0.0141, "smooth": 50, "gap": 0.0054,
                          "folds": (0.0032, 14.8), "solid": 0.0016}},
            "wave": {"from": ("word", "Now", "stands"), "s": 0.5}},
    "mates": [(-1.6, 2.7, 0.5), (1.6, 2.5, -0.4), (2.3, 1.0, 0.1)],                      # round him at the end: x, out from the net, phase
    "winScene": "win", "cheerS": 0.5, "cheerStick": (0.35, 0.25, 1.35),
    "relic": {"scene": "close", "at": (0.0, 0.0), "topM": 1.52, "turnDegS": 26.0, "leanDeg": 9.0, "ringM": 0.95},
    "gold": {"color": (1.0, 0.72, 0.10), "strength": 5.0, "alpha": 0.95, "radiusM": 0.025, "liftM": 0.03, "ringM": 0.42},
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 5.0, "alpha": 0.85, "radiusM": 0.018, "showS": 0.5},
    "fStop": 5.6,
    "camera": [
        {"when": ("scene", "hook"), "on": "net", "eye": (1.7, -5.6, 1.35), "look": (-0.05, -0.9, 0.95), "fov": 38.0},
        {"when": ("sceneEnd", "hook"), "on": "net", "eye": (-0.9, -4.9, 1.15), "look": (0.0, -0.9, 0.95), "fov": 40.0},
        {"when": ("scene", "setup"), "on": "net", "eye": (3.2, -6.4, 1.8), "look": (-0.6, -0.9, 0.85), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "on": "net", "eye": (0.6, -5.0, 1.2), "look": (0.0, -0.2, 0.75), "fov": 40.0},
        {"when": ("scene", "stands"), "on": "fan", "eye": (1.6, 7.5, 1.3), "look": (0.0, 0.0, 1.30), "fov": 34.0, "cut": True},
        {"when": ("sceneEnd", "stands"), "on": "fan", "eye": (0.6, 4.4, 1.5), "look": (0.0, 0.0, 1.40), "fov": 34.0},
        {"when": ("scene", "goals"), "on": "net", "eye": (2.0, 2.6, 1.9), "look": (-0.1, -3.2, 0.7), "fov": 50.0, "cut": True},
        {"when": ("word", "Shot 2", "goals"), "on": "net", "eye": (-2.8, -5.4, 1.2), "look": (0.0, -0.7, 0.80), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "goals"), "on": "net", "eye": (-2.3, -4.8, 1.1), "look": (0.0, -0.7, 0.80), "fov": 40.0},
        {"when": ("scene", "saves"), "on": "net", "eye": (2.7, -7.2, 1.7), "look": (0.0, -1.3, 0.90), "fov": 36.0, "cut": True},
        {"when": ("sceneEnd", "saves"), "on": "net", "eye": (-2.2, -6.8, 1.5), "look": (0.0, -1.3, 0.90), "fov": 36.0},
        {"when": ("scene", "win"), "on": "net", "eye": (1.6, -7.8, 1.2), "look": (0.0, -1.8, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "net", "eye": (-1.2, -7.0, 1.0), "look": (0.0, -1.8, 1.35), "fov": 42.0},
        {"when": ("scene", "close"), "eye": (0.5, -4.6, 1.0), "look": (0.0, 0.0, 1.00), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "close"), "eye": (-0.4, -3.9, 0.9), "look": (0.0, 0.0, 1.00), "fov": 38.0},
    ],
    "away": (0.0, 70.0),
}
IN, OUT = (0.0, 1.0), (0.0, -1.0)


class Shot:
    """One shot from CFG["shots"]: its flight from the shooter's blade to the net or to the goalkeeper."""

    def __init__(self, spec, release_s, origin, goal_y, net_back, puck_z, trail):
        self.release, self.origin, self.scores, self.trail = release_s, origin, spec["in"], trail
        side, height = spec["to"]
        plane = goal_y - (0.0 if self.scores else CFG["saveM"])
        self.target = (side, plane, height)
        self.seconds = math.dist(origin, self.target) / CFG["puckMs"]
        self.arrives = release_s + self.seconds
        B = CFG["rebound"]
        self.rest = (side, net_back, puck_z) if self.scores else (side + math.copysign(B["m"][0], side), plane + B["m"][1], puck_z)
        self.side = "_l" if side > 0 else "_r"              # his hand on that side (he faces out)

    def puck(self, t):
        k = (t - self.release) / self.seconds
        if k <= 1.0:
            return lerp3(self.origin, self.target, max(0.0, k))
        return lerp3(self.target, self.rest, ease(min(1.0, (t - self.arrives) / CFG["rebound"]["s"])))

    def reach(self, t):
        """How far he is into the stretch at t: in time for a save, too late for a goal."""
        up = ease(progress(t, self.arrives - CFG["saveS"], self.arrives))
        down = ease(progress(t, self.arrives + CFG["holdS"], self.arrives + CFG["holdS"] + CFG["saveS"]))
        return up * (1 - down) * (CFG["lateShare"] if self.scores else 1.0)


def build(timing):
    hockey.rink()
    hockey.lights()
    net_back = hockey.goal(1)
    hockey.goal(-1)
    lit, unlit, lamp = hockey.goal_lamp(1)
    gl, puck_z = hockey.goal_line_y(), hockey.DIMENSIONS["puckM"][1] / 2
    puck = hockey.puck()
    goalie = hockey.Goalie("goalie", CFG["goalieM"], CFG["light"])
    shooters = [hockey.Skater(f"shooter {i}", CFG["shooterM"] + 0.02 * i, CFG["dark"]) for i in range(len(CFG["shooters"]))]
    mates = [hockey.Skater(f"mate {i}", CFG["shooterM"] + 0.02 * i, CFG["light"]) for i in range(len(CFG["mates"]))]
    places = [(y, gl - x) for x, y in CFG["shooters"]]
    N, R, Q, T = CFG["fan"], CFG["relic"], CFG["gold"], CFG["trail"]
    fan = Figure("fan", N["heightM"], N["kit"], outfit=N["outfit"])
    fan_at = hockey.seat_at(N["row"], N["x"])
    relic = hockey.Stick("relic")
    gold, trail_mat = draw.glow("gold", Q), draw.glow("trail", T)

    def ring(name, centre, radius):
        x, y, z = centre
        return draw.tube(name, [(x + radius * math.cos(a), y + radius * math.sin(a), z + Q["liftM"]) for a in
                                (2 * math.pi * i / 48 for i in range(49))], Q["radiusM"], gold)

    rings = {"stands": ring("the fan", fan_at, Q["ringM"]), "close": ring("the stick", (*R["at"], 0.0), R["ringM"])}

    def aim(who, target, k):
        """A shooter at k of his wrist shot; returns where the puck is on his blade."""
        xy = places[who]
        d = math.dist(xy, target[:2])
        pose, deg = hockey.wrist_shot(k)
        heel, lean = shooters[who].set(xy, ((target[0] - xy[0]) / d, (target[1] - xy[1]) / d), pose, deg)
        return shooters[who].puck_spot(heel, lean)

    shots = []
    for i, s in enumerate(CFG["shots"]):
        origin = aim(s["who"], (s["to"][0], gl), 1.0)
        shot = Shot(s, when(timing, s["at"]), origin, gl, net_back[1], puck_z, None)
        shot.trail, shot.who = draw.tube(f"shot {i}", [origin, shot.target], T["radiusM"], trail_mat), s["who"]
        shots.append(shot)
    leaves = [(when(timing, x["from"]), when(timing, x["to"])) for x in CFG["leaves"]]
    spans = {sid: timing.scene(sid) for sid in timing.scenes}
    wave_s = when(timing, N["wave"]["from"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"net": lambda: (0.0, gl, 0.0), "fan": lambda: fan_at})
    crease = (0.0, gl - CFG["aheadM"])

    def current(t):
        """The shot being taken, or the last one taken in this scene."""
        a, b = next((s for s in reversed(list(spans.values())) if t >= s[0]))
        mine = [s for s in shots if a <= s.release < b]
        taken = [s for s in mine if t >= s.release]
        return taken[-1] if taken else (mine[0] if mine else None)

    def stretch(t):
        """How far each hand is stretched, and the lean that goes with it: shots can overlap."""
        reach, lean = {}, 0.0
        for s in shots:
            k = s.reach(t)
            if k > 0:
                out = -1.0 if s.side == "_r" else 1.0
                reach[s.side] = (out * CFG["saveReach"] * k, 0.0, (s.target[2] - hockey.GUARD[s.side][2]) * k)
                lean += s.target[0] * CFG["leanShare"] * k
        return reach, lean

    def keep(t, now):
        """The goalkeeper: at his work, off hurt (twice), or cheering."""
        if now == "setup":
            for a, b in leaves:
                if a <= t < b:
                    gone = CFG["leaveMs"] * (t - a)
                    way = Vector((CFG["leaveTo"][0] - crease[0], -CFG["leaveTo"][1])).normalized()
                    goalie.set((crease[0] + way.x * gone, crease[1] + way.y * gone), tuple(way))
                    return
            if t >= leaves[-1][0]:
                goalie.set(CFG["away"], OUT)
                return
        if now == CFG["winScene"]:
            k = ease(progress(t, spans[now][0], spans[now][0] + CFG["cheerS"]))
            f = goalie.fig
            f.place((*crease, 0.0), facing_deg(OUT))
            f.pose(poses.mix(hockey.POSES["ready"], {**poses.CELEBRATE, "fingers_r": (70, 40, 0)}, k))
            f.plant(hockey.skate_height())
            top = Vector(f.position("wrist_r"))
            goalie.stick.hold(top, top + Vector(CFG["cheerStick"]), (1.0, 0.0))
            return
        reach, lean = stretch(t)
        goalie.set((lean, crease[1]), OUT, reach)

    def the_shooters(t, now):
        for i in range(len(shooters)):
            if now in ("stands", CFG["winScene"], R["scene"]):
                shooters[i].set((CFG["away"][0] + 2 * i, CFG["away"][1]), OUT, hockey.POSES["glide"], hockey.SHOT["carryDeg"])
                continue
            # his own next shot, or the one he has just taken
            mine = next((s for s in shots if s.who == i and t < s.arrives), None)
            winding = mine and t >= mine.release - CFG["windupS"]
            aim(i, mine.target if winding else (0.0, gl), progress(t, mine.release - CFG["windupS"], mine.release) if winding else 0.0)

    def the_puck(t, now):
        shot = current(t)
        for s in shots:
            on = s.release < t < s.arrives + T["showS"]
            draw.reveal(s.trail, 0.0, min(1.0, (t - s.release) / s.seconds) if on else 0.0)
        if shot is None:
            return (*places[1], puck_z), False
        if t < shot.release:
            return aim(shot.who, shot.target, progress(t, shot.release - CFG["windupS"], shot.release)), False
        return shot.puck(t), shot.scores and t >= shot.arrives

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        the_shooters(t, now)
        keep(t, now)
        puck.location, scored = the_puck(t, now)
        lit.hide_render, unlit.hide_render = not scored, scored
        lamp.energy = CFG["lampW"] if scored else 0.0
        for man, (x, out, phase) in zip(mates, CFG["mates"]):
            if now == CFG["winScene"]:
                at = (x, crease[1] + CFG["aheadM"] - out)
                d = math.dist(at, crease)
                man.set(at, ((crease[0] - at[0]) / d, (crease[1] - at[1]) / d), hockey.stride(hockey.POSES["glide"], t + phase, 1.0, 0.4),
                        hockey.SHOT["carryDeg"])
            else:
                man.set((CFG["away"][0] - 2 - x, CFG["away"][1] + 3), OUT, hockey.POSES["glide"], hockey.SHOT["carryDeg"])
        k = ease(progress(t, wave_s, wave_s + N["wave"]["s"]))
        fan.place(fan_at, facing_deg(IN))
        fan.pose(poses.onto(poses.STAND, {"shoulder_r": (-150, 18, 0), "elbow_r": (-30, 0, 0)}, k))
        fan.plant(fan_at[2])
        turn = math.radians(R["turnDegS"] * (t - spans[R["scene"]][0]))
        if now == R["scene"]:
            lean = math.tan(math.radians(R["leanDeg"])) * R["topM"]
            way = (math.cos(turn), math.sin(turn))
            relic.hold((R["at"][0] - way[0] * lean, R["at"][1] - way[1] * lean, R["topM"]), (*R["at"], 0.0), way)
        else:
            relic.hold((*CFG["away"], R["topM"]), (*CFG["away"], 0.0), (1.0, 0.0))
        for sid, r in rings.items():
            draw.reveal(r, 0.0, ease(progress(t, spans[sid][0] + 0.2, spans[sid][0] + 0.8)) if now == sid else 0.0)
        cam.update(t)

    curves = [*rings.values(), *(s.trail for s in shots)]
    rig.bake(timing, update, [(puck, ("location",)), (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)),
                              *cam.targets(), *goalie.targets(), *fan.targets(), *relic.targets(),
                              *[x for man in (*shooters, *mates) for x in man.targets()],
                              *[x for c in curves for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values()), leaves[-1][0]])
