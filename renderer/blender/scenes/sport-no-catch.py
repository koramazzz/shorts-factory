"""sport-no-catch: with 0.2 seconds left in an NBA game you may not catch the ball, only tip it.

Two plays under the +Y basket, each on its own clock (seconds from when the ball reaches the
player): a catch, turn and shot, the play that made the rule, and a tip straight off the pass, the
only play it leaves. The passer stands on the baseline, a defender beside the scorer."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp
from lib.timing import progress
from sports import basketball as bb

CFG = {
    "gravityMs2": 9.81,
    "scorer": {"heightM": 2.04, "kit": (0.55, 0.55, 0.53)}, "passer": {"heightM": 1.96, "kit": (0.55, 0.55, 0.53)},
    "defender": {"heightM": 2.05, "kit": (0.05, 0.055, 0.07)},
    "passerAt": (5.6, 0.45),                          # beside the lane, behind the baseline (y past it)
    # the catch and shoot: outside the arc on the right; he catches with his back half turned, then shoots
    "shoot": {"at": (4.7, 7.5), "guardAt": (3.4, 8.7), "passS": 0.7, "turnS": 0.55, "leaveS": 0.85, "airS": 1.25, "jumpM": 0.42,
              # when each part of it starts and ends (s): reaching for the pass, turning, crouching, in the air, straightening up
              "reach": (-0.7, -0.1), "turn": (0.05, 0.55), "load": (0.1, 0.55), "rise": (0.55, 0.85), "air": (0.63, 1.27), "down": (1.2, 1.65),
              "guardRise": (0.45, 0.85), "guardAir": (0.65, 1.35), "guardShare": 0.8},
    # the tip: at the rim, from a lob
    "tip": {"at": (0.55, 11.95), "guardAt": (-0.75, 11.4), "passS": 1.0, "airS": 0.24, "jumpM": 0.74,
            "load": (-0.9, -0.5), "rise": (-0.5, -0.12), "air": (-0.45, 0.45), "down": (0.21, 0.7), "guardShare": 0.75},
    "clock": [
        {"when": ("scene", "hook"), "v": -0.95},
        {"when": ("word", "Catch", "hook"), "v": 0.0},
        {"when": ("word", "So", "hook"), "v": 0.25},
        {"when": ("sceneEnd", "hook"), "v": 0.42},
        {"when": ("scene", "rule"), "v": 0.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "v": 1.0},
        {"when": ("scene", "tucker"), "v": -0.9, "cut": True},
        {"when": ("word", "caught", "tucker"), "v": 0.0},
        {"when": ("word", "won", "tucker"), "v": 1.9},
        {"when": ("sceneEnd", "tucker"), "v": 2.6},
        {"when": ("scene", "protest"), "v": 0.45, "cut": True},
        {"when": ("sceneEnd", "protest"), "v": 1.35},
        {"when": ("scene", "tip"), "v": -1.15, "cut": True},
        {"when": ("word", "tip", "tip"), "v": 0.0},
        {"when": ("sceneEnd", "tip"), "v": 0.55},
        {"when": ("scene", "proof"), "v": -1.3, "cut": True},
        {"when": ("word", "won", "proof"), "v": 0.0},
        {"when": ("sceneEnd", "proof"), "v": 1.5},
        {"when": ("scene", "loop"), "v": -0.35, "cut": True},
        {"when": ("word", "his hands", "loop", 0.3), "v": 0.3, "hold": True},
        {"when": ("word", "his hands", "loop", 0.301), "v": -1.2, "cut": True},
        {"when": ("sceneEnd", "loop"), "v": -0.95},
    ],
    "tipScenes": ("tip", "proof", "loop"), "loopShootsFrom": ("word", "his hands", "loop", 0.301),
    "throw": {"beforeS": 0.25, "restS": (0.3, 0.9)}, "holdReachM": 0.17, "dropMs": 1.6, "tipLookM": 0.3, "spinRadS": 11.0,
    "swish": {"squeeze": 0.22, "stretch": 0.18, "decayS": 0.35, "hz": 2.6},
    "trail": {"color": (1.0, 0.72, 0.20), "strength": 4.0, "alpha": 0.8, "radiusM": 0.025, "samples": 80},
    "fStop": 4.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "shooter", "eye": (-2.9, -3.0, 1.5), "look": (0.3, 0.5, 1.45), "fov": 42.0},
        {"when": ("sceneEnd", "hook"), "on": "shooter", "eye": (-2.4, -2.5, 1.35), "look": (0.0, 0.0, 1.60), "fov": 40.0},
        {"when": ("scene", "rule"), "on": "shooter", "eye": (2.6, -2.2, 1.2), "look": (0.0, 0.0, 1.55), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "shooter", "eye": (2.0, -2.9, 1.1), "look": (0.0, 0.0, 1.75), "fov": 42.0},
        {"when": ("scene", "tucker"), "on": "shooter", "eye": (2.4, -4.8, 2.1), "look": (-1.6, 2.8, 2.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "tucker"), "on": "shooter", "eye": (2.0, -5.4, 2.3), "look": (-2.6, 3.4, 2.5), "fov": 44.0},
        {"when": ("scene", "protest"), "on": "shooter", "eye": (1.5, 3.3, 1.0), "look": (0.0, 0.0, 1.75), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "protest"), "on": "shooter", "eye": (0.9, 3.5, 0.9), "look": (0.0, 0.0, 1.95), "fov": 44.0},
        {"when": ("scene", "tip"), "on": "rim", "eye": (-2.6, -4.2, -1.0), "look": (0.5, -0.1, -0.7), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "tip"), "on": "rim", "eye": (-2.2, -3.6, -0.8), "look": (0.35, -0.1, -0.4), "fov": 44.0},
        {"when": ("scene", "proof"), "on": "rim", "eye": (3.6, -5.6, -0.6), "look": (0.4, -0.2, -0.9), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "proof"), "on": "rim", "eye": (2.8, -5.0, -0.9), "look": (0.2, -0.2, -0.8), "fov": 44.0},
        {"when": ("scene", "loop"), "on": "rim", "eye": (-0.9, -1.6, 0.8), "look": (0.35, -0.2, -0.05), "fov": 48.0, "cut": True},
        {"when": ("word", "his hands", "loop", 0.3), "on": "rim", "eye": (-0.8, -1.5, 0.9), "look": (0.35, -0.2, -0.05), "fov": 48.0},
        {"when": ("word", "his hands", "loop", 0.301), "on": "shooter", "eye": (-3.1, -3.2, 1.55), "look": (0.3, 0.5, 1.45), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "shooter", "eye": (-2.9, -3.0, 1.5), "look": (0.3, 0.5, 1.45), "fov": 42.0},
    ],
}


def _mid(fig, reach):
    """Between a figure's hands and `reach` metres past them, along the forearms."""
    hands, elbows = ([(a + b) / 2 for a, b in zip(fig.position(f"{j}_l"), fig.position(f"{j}_r"))] for j in ("wrist", "elbow"))
    way = [h - e for h, e in zip(hands, elbows)]
    n = math.hypot(*way) or 1.0
    return [h + w / n * reach for h, w in zip(hands, way)]


def build(timing):
    nets = bb.court("nba")
    lighting.indoor_arena()
    ball = bb.ball()
    men = {k: Figure(k, CFG[k]["heightM"], CFG[k]["kit"], outfit=bb.OUTFIT) for k in ("scorer", "passer", "defender")}
    scorer, passer, defender = men["scorer"], men["passer"], men["defender"]
    rim, P, SH, TI = bb.basket_center(1), bb.POSES, CFG["shoot"], CFG["tip"]
    g = (0.0, 0.0, -CFG["gravityMs2"])
    passer_at = (CFG["passerAt"][0], bb.baseline_y(1) + CFG["passerAt"][1])

    def toward(a, b):
        return (b[0] - a[0], b[1] - a[1])

    def stand(fig, xy, way, pose, lift=0.0):
        fig.place((*xy, 0.0), facing_deg(way))
        fig.pose(pose)
        fig.plant(lift)

    def beat(spec, name, tau):
        return ease(progress(tau, *spec[name]))

    def air(spec, name, tau):
        """How high off the floor, as a share of his jump."""
        return math.sin(math.pi * progress(tau, *spec[name]))

    def pose_shoot(tau):
        """The catch, the turn and the jump shot; returns where his hands hold the ball."""
        turn = beat(SH, "turn", tau)
        way = [lerp(a, b, turn) for a, b in zip(toward(SH["at"], passer_at), toward(SH["at"], rim))]
        pose = poses.onto(P["guard"], P["hold"], beat(SH, "reach", tau))
        for name, move in (("load", P["load"]), ("rise", P["release"]), ("down", poses.STAND)):
            pose = poses.mix(pose, move, beat(SH, name, tau))
        stand(scorer, SH["at"], way, pose, SH["jumpM"] * air(SH, "air", tau))
        stand(defender, SH["guardAt"], toward(SH["guardAt"], SH["at"]), poses.mix(P["guard"], P["contest"], beat(SH, "guardRise", tau)),
              SH["guardShare"] * SH["jumpM"] * air(SH, "guardAir", tau))
        return _mid(scorer, CFG["holdReachM"])

    def pose_tip(tau):
        """The leap that meets the lob over the rim; returns the ball's place at his fingertips."""
        rise, back = beat(TI, "rise", tau), beat(TI, "down", tau)
        pose = poses.mix(poses.mix(poses.mix(P["guard"], P["load"], beat(TI, "load", tau)), P["release"], rise), poses.STAND, back)
        lift = TI["jumpM"] * air(TI, "air", tau)
        stand(scorer, TI["at"], toward(TI["at"], (rim[0], rim[1] + CFG["tipLookM"])), pose, lift)
        stand(defender, TI["guardAt"], toward(TI["guardAt"], TI["at"]), poses.mix(P["guard"], P["contest"], rise * (1 - back)),
              TI["guardShare"] * lift)
        return _mid(scorer, CFG["holdReachM"])

    def throw(tau, spec):
        """The passer lets go passS before the ball arrives."""
        W, since = CFG["throw"], tau + spec["passS"]
        thrown = poses.mix(P["hold"], P["release"], ease(progress(since, -W["beforeS"], 0.0)))
        stand(passer, passer_at, toward(passer_at, spec["at"]), poses.mix(thrown, poses.STAND, ease(progress(since, *W["restS"]))))
        return _mid(passer, CFG["holdReachM"])

    # every flight's ends come from the poses at its ends
    def flights(pose, spec, meets, leaves):
        start, caught, let_go = throw(-spec["passS"], spec), pose(meets), pose(leaves)
        return Flight(start, caught, g, spec["passS"]), Flight(let_go, rim, g, spec["airS"])

    pass_in, shot = flights(pose_shoot, SH, 0.0, SH["leaveS"])
    lob, tipped = flights(pose_tip, TI, 0.0, 0.0)
    print(f"tip meets the ball at {[round(c, 2) for c in tipped.start]}, rim {[round(c, 2) for c in rim]}", flush=True)
    T, S = CFG["trail"], CFG["swish"]
    mat = draw.glow("trail", T)
    trails = {True: draw.trail("tip", tipped.at, tipped.seconds, T["samples"], T["radiusM"], mat),
              False: draw.trail("shot", shot.at, shot.seconds, T["samples"], T["radiusM"], mat)}
    clock, back_to_shot = Track(timing, CFG["clock"]), when(timing, CFG["loopShootsFrom"])
    spans = {sid: timing.scene(sid) for sid in timing.scenes}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {"shooter": lambda: (*SH["at"], 0.0), "rim": lambda: rim})

    def dropping(since):
        """The ball through the net and down, since seconds after it passed the rim."""
        r = bb.DIMENSIONS["ballDiameterM"] / 2
        return (rim[0], rim[1], max(r, rim[2] - CFG["dropMs"] * since - 0.5 * CFG["gravityMs2"] * since ** 2))

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        tipping = now in CFG["tipScenes"] and t < back_to_shot
        tau = clock.at(t)
        spec, pose, came, went, leaves = (TI, pose_tip, lob, tipped, 0.0) if tipping else (SH, pose_shoot, pass_in, shot, SH["leaveS"])
        in_hands, from_passer = pose(tau), throw(tau, spec)
        made = leaves + went.seconds
        if tau < -spec["passS"]:
            ball.location = from_passer
        elif tau < 0:
            ball.location = came.at(tau + spec["passS"])
        elif tau < leaves:
            ball.location = in_hands
        elif tau < made:
            ball.location = went.at(tau - leaves)
        else:
            ball.location = dropping(tau - made)
        ball.rotation_euler = (CFG["spinRadS"] * tau, 0.0, 0.3 * CFG["spinRadS"] * tau)
        since = tau - made
        k = math.exp(-since / S["decayS"]) * math.cos(2 * math.pi * S["hz"] * since) if since > 0 else 0.0
        nets[1].scale = (1 - S["squeeze"] * k, 1 - S["squeeze"] * k, 1 + S["stretch"] * k)
        for is_tip, trail in trails.items():
            on = is_tip == tipping and tau > leaves
            draw.reveal(trail, 0.0, min(1.0, (tau - leaves) / went.seconds) if on else 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (nets[1], ("scale",)), *cam.targets(),
                              *[x for m in men.values() for x in m.targets()], *[x for c in trails.values() for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values())])
