"""sport-six-fouls: a man fouls out, but his team has nobody left, so the rule book keeps him on the court.

His sixth foul and what follows happen at the +Y basket; the team's 8 men line up at centre court and
leave one by one (CFG["leave"]) until 5 are left; the bench stands along the -X sideline."""
import math

from lib import lighting, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease
from lib.nodes import material
from lib.timing import progress
from sports import basketball as bb

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.16, 0.17, 0.18)
SIT = {"waist": (22, 0, 0), "neck": (-10, 0, 0), "hip_l": (-86, -8, 0), "knee_l": (82, 0, 0), "hip_r": (-86, 8, 0), "knee_r": (82, 0, 0),
       "shoulder_l": (-36, -4, 0), "elbow_l": (-50, 0, 0), "shoulder_r": (-36, 4, 0), "elbow_r": (-50, 0, 0)}
CFG = {
    "gravityMs2": 9.81, "menM": 1.96, "starM": 2.13, "refM": 1.85,
    # the foul: the shooter and the man fouling him (metres from the point under the basket: x, y toward the baseline), and his arm coming down
    "foul": {"shooter": (1.15, -3.1), "star": (0.75, -2.15), "jumpM": 0.34, "airS": 0.85, "miss": (0.24, -0.16, 0.05), "hitS": (-0.30, -0.02),
             "chop": {**bb.POSES["guard"], "shoulder_r": (-88, -16, 0), "elbow_r": (-18, 0, 0), "waist": (24, 0, -16), "fingers_r": (10, 10, 0)}},
    "block": {"shooter": (1.15, -3.1), "star": (0.80, -2.35), "jumpM": 0.30, "upS": (-0.35, 0.0), "away": (-3.4, -1.6, 1.1), "awayS": 0.75},
    "ref": {"at": (-0.75, -3.75), "near": (-0.05, -3.05), "fist": {**poses.STAND, "shoulder_r": (-174, 4, 0), "elbow_r": (-6, 0, 0), "fingers_r": (88, 50, 0)},
            "stay": {**poses.STAND, "shoulder_r": (-78, 0, 0), "elbow_r": (-6, 0, 0), "fingers_r": (4, 10, 0), "waist": (6, 0, 0)}, "moveS": 0.3},
    "plea": {**poses.STAND, "shoulder_l": (-34, -38, 0), "shoulder_r": (-34, 38, 0), "elbow_l": (-62, 0, 0), "elbow_r": (-62, 0, 0), "neck": (-6, 0, 0)},
    "free": {"jumpM": 0.05, "airS": 1.05},                   # the technical foul's free throw
    # the team at centre court: two rows of four, and who leaves it, when, to which side
    "row": {"gapM": 0.76, "backM": 0.95, "leaveMs": 2.6},
    "leave": [(3, ("word", "hurts", "fall"), 1), (0, ("word", "fouls", "fall"), -1), (7, ("word", "cramps", "fall"), 1)],
    "bench": {"x": -9.3, "chairs": 6, "gapM": 0.72, "seatM": (0.48, 0.50, 0.46), "backM": 0.42, "color": (0.03, 0.03, 0.035), "seated": (1, 2, 4), "goes": 3,
              "from": (3.4, 1.0), "walkMs": 1.5, "hipM": 0.12},
    "others": [{"at": (-3.9, -4.6), "kit": BLUE}, {"at": (-3.0, -5.5), "kit": DARK}],
    "huddleM": 0.78,
    "takes": [
        {"when": ("scene", "hook"), "play": "foul"}, {"when": ("word", "In 2014", "hook"), "play": "stay"}, {"when": ("scene", "normal"), "play": "sub"}, {"when": ("scene", "eight"), "play": "row"},
        {"when": ("scene", "sixth"), "play": "foul"}, {"when": ("word", "And", "sixth"), "play": "empty"}, {"when": ("scene", "rule"), "play": "stay"}, {"when": ("word", "The price", "rule"), "play": "free"},
        {"when": ("scene", "win"), "play": "block"}, {"when": ("word", "and the", "win"), "play": "cheer"}, {"when": ("scene", "loop"), "play": "foul"},
    ],
    "clock": [                                               # seconds from when the ball leaves the shooter's hands
        {"when": ("scene", "hook"), "v": -0.45}, {"when": ("word", "but the", "hook"), "v": 0.35}, {"when": ("word", "In 2014", "hook", -0.001), "v": 2.2, "hold": True},
        {"when": ("scene", "sixth"), "v": -0.95, "cut": True}, {"when": ("word", "picks", "sixth"), "v": -0.1}, {"when": ("word", "And", "sixth", -0.001), "v": 1.8, "hold": True},
        {"when": ("word", "The price", "rule"), "v": -1.0, "cut": True}, {"when": ("word", "technical", "rule"), "v": 0.0}, {"when": ("sceneEnd", "rule"), "v": 1.3},
        {"when": ("scene", "win"), "v": -0.7, "cut": True}, {"when": ("word", "and the", "win", -0.001), "v": 0.75, "hold": True},
        {"when": ("scene", "loop"), "v": -1.3, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -0.45},
    ],
    "fStop": 5.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "rim", "eye": (4.7, -2.7, 1.5), "look": (0.55, -2.75, 1.65), "fov": 46.0},
        {"when": ("word", "In 2014", "hook", -0.001), "on": "rim", "eye": (4.7, -3.4, 1.5), "look": (0.20, -2.95, 1.60), "fov": 46.0},
        {"when": ("word", "In 2014", "hook"), "on": "rim", "eye": (-3.5, 0.2, 1.6), "look": (0.35, -2.6, 1.45), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "rim", "eye": (-3.0, 0.1, 1.6), "look": (0.35, -2.6, 1.50), "fov": 46.0},
        {"when": ("scene", "normal"), "on": "bench", "eye": (4.6, -3.0, 1.7), "look": (0.3, 0.2, 0.95), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "normal"), "on": "bench", "eye": (4.0, -2.4, 1.6), "look": (0.4, 0.3, 0.95), "fov": 46.0},
        {"when": ("scene", "eight"), "eye": (0.6, -7.6, 2.4), "look": (0.0, 0.2, 1.05), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "fall"), "eye": (0.0, -6.9, 2.1), "look": (0.0, 0.2, 1.10), "fov": 44.0},
        {"when": ("scene", "sixth"), "on": "rim", "eye": (4.2, -1.3, 1.2), "look": (0.60, -2.7, 1.65), "fov": 48.0, "cut": True},
        {"when": ("word", "And", "sixth", -0.001), "on": "rim", "eye": (4.4, -1.9, 1.2), "look": (0.25, -2.85, 1.65), "fov": 48.0},
        {"when": ("word", "And", "sixth"), "on": "bench", "eye": (3.4, -2.8, 1.3), "look": (0.0, 0.2, 0.50), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "sixth"), "on": "bench", "eye": (2.8, -2.4, 1.2), "look": (0.0, 0.2, 0.52), "fov": 44.0},
        {"when": ("scene", "rule"), "on": "rim", "eye": (3.5, -5.5, 1.5), "look": (0.35, -2.6, 1.45), "fov": 46.0, "cut": True},
        {"when": ("word", "The price", "rule", -0.001), "on": "rim", "eye": (3.1, -5.2, 1.5), "look": (0.35, -2.6, 1.50), "fov": 46.0},
        {"when": ("word", "The price", "rule"), "on": "rim", "eye": (2.0, -7.4, 1.7), "look": (0.1, -3.2, 2.00), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "rim", "eye": (1.6, -7.0, 1.6), "look": (0.1, -2.8, 2.15), "fov": 50.0},
        {"when": ("scene", "win"), "on": "rim", "eye": (3.8, -4.6, 1.3), "look": (0.75, -2.6, 1.95), "fov": 48.0, "cut": True},
        {"when": ("word", "and the", "win", -0.001), "on": "rim", "eye": (3.5, -4.3, 1.2), "look": (0.45, -2.4, 1.95), "fov": 48.0},
        {"when": ("word", "and the", "win"), "on": "rim", "eye": (2.9, -6.8, 0.8), "look": (0.0, -3.0, 1.55), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "rim", "eye": (2.0, -6.8, 0.8), "look": (0.0, -3.0, 1.60), "fov": 48.0},
        {"when": ("scene", "loop"), "on": "rim", "eye": (5.0, -2.2, 1.5), "look": (0.65, -2.7, 1.60), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "rim", "eye": (4.7, -2.7, 1.5), "look": (0.55, -2.75, 1.65), "fov": 46.0},
    ],
    "away": (0.0, 40.0), "hide": (0.0, 0.0, -50.0),
}


def _toward(a, b):
    return (b[0] - a[0], b[1] - a[1])


def build(timing):
    bb.court("nba")
    lighting.indoor_arena()
    ball, rim, P = bb.ball(), bb.basket_center(1), bb.POSES
    F, B, R, V, W, L = (CFG[k] for k in ("foul", "block", "ref", "bench", "row", "free"))
    team = [Figure(f"team {i}", CFG["menM"] + 0.03 * ((i * 5) % 4 - 1.5), BLUE, outfit=bb.OUTFIT) for i in range(7)]
    star, shooter = Figure("star", CFG["starM"], BLUE, outfit=bb.OUTFIT), Figure("shooter", CFG["menM"], DARK, outfit=bb.OUTFIT)
    team.insert(4, star)
    rival, ref = Figure("rival", CFG["menM"] + 0.03, DARK, outfit=bb.OUTFIT), Figure("referee", CFG["refM"], GREY)
    seat = material("chairs", lambda g: g.principled(Base_Color=V["color"] + (1,), Roughness=0.5))
    (deep, wide, high), n = V["seatM"], V["chairs"]
    chairs = [(V["x"], (i - (n - 1) / 2) * V["gapM"]) for i in range(n)]
    for i, (x, y) in enumerate(chairs):
        mesh.box(f"chair {i}", (x, y, high - 0.03), (deep, wide, 0.06), seat)
        mesh.box(f"chair back {i}", (x - deep / 2, y, high + V["backM"] / 2), (0.04, wide, V["backM"]), seat)
        mesh.box(f"chair foot {i}", (x, y, (high - 0.06) / 2), (deep * 0.7, wide * 0.8, high - 0.06), seat)
    g = (0.0, 0.0, -CFG["gravityMs2"])

    def floor(xy):
        """A place given from the point under the basket."""
        return (rim[0] + xy[0], rim[1] + xy[1])

    def flight(at, jump, end, seconds):
        return Flight(bb.jump_shot(shooter, at, _toward(at, rim), 0.0, jump), end, g, seconds)

    foul_at, star_at, ref_at, near, line = floor(F["shooter"]), floor(F["star"]), floor(R["at"]), floor(R["near"]), bb.free_throw_spot(1)
    shot = flight(foul_at, F["jumpM"], [a + b for a, b in zip(rim, F["miss"])], F["airS"])
    free = flight(line, L["jumpM"], rim, L["airS"])
    blocked = flight(foul_at, F["jumpM"], (*floor(B["away"][:2]), B["away"][2]), B["awayS"])

    def put_away(*figs):
        for i, fig in enumerate(figs):
            bb.stand(fig, (CFG["away"][0] + 1.2 * i, CFG["away"][1]), (0, -1), poses.STAND)

    def others(watch):
        for fig, o in zip((team[0], rival), CFG["others"]):
            bb.stand(fig, floor(o["at"]), _toward(floor(o["at"]), watch), poses.STAND)

    def referee(k, pose, at=ref_at, face=None):
        bb.stand(ref, at, _toward(at, face or star_at), poses.mix(poses.STAND, pose, ease(k)))

    def foul(t, tau):
        """The shot, the arm that comes down on it, and the referee's fist."""
        put_away(*[f for f in team[1:] if f is not star])
        held = bb.jump_shot(shooter, foul_at, _toward(foul_at, rim), tau, F["jumpM"])
        others(foul_at)
        chop, plea = ease(progress(tau, *F["hitS"])), ease(progress(tau, 0.7, 1.2))
        bb.stand(star, star_at, _toward(star_at, foul_at if plea < 0.5 else ref_at), poses.mix(poses.mix(P["guard"], F["chop"], chop), CFG["plea"], plea))
        fist, stay = progress(tau, 0.15, 0.45), progress(tau, 1.2, 1.5)
        referee(1.0, poses.mix(poses.mix(poses.STAND, R["fist"], ease(fist)), R["stay"], ease(stay)))
        return held if tau < 0 else shot.at(tau) if tau < shot.seconds else CFG["hide"]

    def stay(t, tau):
        """The referee tells him: you stay."""
        foul(t, 2.4)
        put_away(shooter, *[f for f in team[1:] if f is not star])
        referee(1.0, R["stay"], near)
        sway = 5.0 * math.sin(1.9 * t)
        bb.stand(star, star_at, _toward(star_at, near), {**CFG["plea"], "head": (0.0, 0.0, sway)})
        return CFG["hide"]

    def sub(t, tau):
        """The usual thing: one man walks to the bench, another gets up from it and runs on."""
        put_away(star, shooter, rival, *[f for i, f in enumerate(team) if f is not star and i not in (*V["seated"], 0, 5)])
        for i in V["seated"]:
            sit(team[i], chairs[i], t + i)
        s, chair = t - starts["sub"], chairs[V["goes"]]
        gone = V["walkMs"] * s
        a = (chair[0] + V["from"][0], chair[1] + V["from"][1])
        way = _toward(a, chair)
        run = math.hypot(*way)
        here = [a[i] + way[i] / run * min(gone, run - 0.8) for i in (0, 1)]
        bb.stand(team[0], here, way, {**poses.mix(poses.STAND, poses.sprint(gone / poses.STRIDE_M * 1.4), 0.42), "neck": (22, 0, 0)})
        out = max(0.0, 3.2 * (s - 0.3))
        bb.stand(team[5], (chair[0] + 0.6 + out, chair[1] - 0.5 - 0.35 * out), (1.0, -0.35), poses.mix(poses.STAND, poses.sprint(out / poses.STRIDE_M), min(1.0, 2 * out)))
        referee(0.0, R["stay"], floor((3.0, -6.0)))
        return CFG["hide"]

    def sit(fig, chair, t):
        fig.place((chair[0] + 0.05, chair[1], 0.0), 90.0)
        fig.pose({**SIT, "head": (0.0, 0.0, 10.0 * math.sin(0.9 * t))})
        fig.root.location.z += high + V["hipM"] - fig.position("hip_l")[2]

    def row(t, tau):
        """The whole team at centre court; the injured and the fouled out walk out of the picture."""
        put_away(shooter, rival, ref)
        for i, fig in enumerate(team):
            back = i // 4
            x, y = (i % 4 - 1.5) * W["gapM"] + 0.30 * back - 0.15, back * W["backM"]
            gone, side = next(((max(0.0, t - s), side) for j, s, side in leaving if j == i), (0.0, 0))
            if gone:
                m = W["leaveMs"] * gone
                bb.stand(fig, (x + side * m, y - 0.4 * min(1.0, m)), (side, -0.15), poses.mix(poses.STAND, poses.sprint(m / poses.STRIDE_M * 1.3), 0.5))
            else:
                bb.stand(fig, (x, y), (0.0, -1.0), {**CFG["plea"], "shoulder_l": (8, -10, 0), "shoulder_r": (8, 10, 0), "elbow_l": (-24, 0, 0), "elbow_r": (-24, 0, 0), "head": (0.0, 0.0, 8.0 * math.sin(1.1 * t + i))})
        return CFG["hide"]

    def empty(t, tau):
        put_away(*team, shooter, rival, ref)
        return CFG["hide"]

    def free_throw(t, tau):
        """The price: one free throw for the other team, while he stands and watches."""
        put_away(*[f for f in team[1:] if f is not star])
        held = bb.jump_shot(shooter, line, _toward(line, rim), tau, L["jumpM"])
        others(line)
        here = (line[0] - 1.25, line[1] - 0.3)
        bb.stand(star, here, _toward(here, rim), {**CFG["plea"], "shoulder_l": (8, -10, 0), "shoulder_r": (8, 10, 0)})
        referee(0.0, R["stay"], floor((3.4, -3.0)), line)
        return held if tau < 0 else free.at(tau) if tau < free.seconds else bb.through_net(1, tau - free.seconds)

    def block(t, tau):
        """He plays on: the same shot, and this time he gets all of the ball."""
        put_away(*[f for f in team[1:] if f is not star])
        held = bb.jump_shot(shooter, foul_at, _toward(foul_at, rim), tau, F["jumpM"])
        others(foul_at)
        up, at = ease(progress(tau, *B["upS"])), floor(B["star"])
        lift = B["jumpM"] * math.sin(math.pi * progress(tau, -0.22, 0.5))
        bb.stand(star, at, _toward(at, foul_at), poses.mix(poses.mix(P["guard"], P["block"], up), P["swat"], ease(progress(tau, 0.0, 0.18))), lift)
        referee(0.0, R["stay"], floor((-2.4, -4.0)))
        return held if tau < 0 else blocked.at(tau)

    def cheer(t, tau):
        """The last five, arms up, in a ring."""
        five = [f for i, f in enumerate(team) if i not in [j for j, *_ in leaving]]
        put_away(shooter, rival, ref, *[f for f in team if f not in five])
        for i, fig in enumerate(five):
            a = 2 * math.pi * i / 5 + 0.3
            hop = 0.10 * abs(math.sin(2 * math.pi * 1.1 * t + i))
            bb.stand(fig, floor((CFG["huddleM"] * math.cos(a), -3.0 + CFG["huddleM"] * math.sin(a))), (-math.cos(a), -math.sin(a)), poses.CELEBRATE, hop)
        return CFG["hide"]

    pictures = {"foul": foul, "stay": stay, "sub": sub, "row": row, "empty": empty, "free": free_throw, "block": block, "cheer": cheer}
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    starts = {p: s for s, p in reversed(takes)}
    leaving = [(i, when(timing, at), side) for i, at, side in CFG["leave"]]
    clock = Track(timing, CFG["clock"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"rim": lambda: (*floor((0.0, 0.0)), 0.0), "bench": lambda: (V["x"], 0.0, 0.0)})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        ball.location = pictures[play](t, clock.at(t))
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location",)), *cam.targets(), *[x for f in (*team, shooter, rival, ref) for x in f.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
