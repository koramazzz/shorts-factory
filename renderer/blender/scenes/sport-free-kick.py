"""sport-free-kick: the fair catch kick, the free field goal NFL teams almost never take.

The kicking team (light kit) attacks -X. A punt is caught with an arm up; from that very spot the
ball is held for a kick, 57 yards from the posts, with the defence kept 10 yards away by a line on
the turf. One clock (seconds from the strike) runs the kick through every shot; a punt caught deep
in his own half shows why it almost never works."""
import math

from lib import draw, lighting, poses, rig
from lib.director import Camera
from lib.keys import Track, when
from lib.motion import Flight, ease
from lib.timing import progress
from sports import football

CFG = {
    "gravityMs2": 9.81, "yards": 57, "backYards": 10, "deepYards": 85,
    "light": None, "dark": (0.05, 0.055, 0.07), "heightM": 1.85,
    "flight": {"seconds": 3.4, "barClearM": 4.2, "afterS": 0.7, "spinRadS": 17.0},
    "defence": [-7.5, -5.2, -3.0, -1.0, 1.1, 3.1, 5.3, 7.4], "defenceBackM": 0.6,     # across the field, on their line
    "mates": [(1.2, -6.0), (1.2, 6.2), (1.0, -9.5), (1.0, 9.0)],                          # the kicker's own men, level with the ball
    "clock": [                                                                          # seconds from the strike
        {"when": ("scene", "hook"), "v": -2.6},
        {"when": ("sceneEnd", "hook"), "v": -1.15},
        {"when": ("scene", "setup"), "v": -2.6, "cut": True},
        {"when": ("scene", "kick"), "v": -2.2, "cut": True},
        {"when": ("word", "Cameron", "kick"), "v": -1.15},
        {"when": ("word", "runs", "kick", 0.25), "v": 0.0},
        {"when": ("word", "good", "kick"), "v": 2.9},
        {"when": ("sceneEnd", "kick"), "v": 4.0},
        {"when": ("scene", "since"), "v": 2.0, "cut": True},
        {"when": ("sceneEnd", "since"), "v": 3.8},
        {"when": ("scene", "close"), "v": 0.6, "cut": True},
        {"when": ("sceneEnd", "close"), "v": 3.6},
    ],
    # the punts that come down: into his hands at the good spot, and deep in his own half
    "catches": [{"scene": "rule", "deep": False, "from": ("scene", "rule"), "to": ("word", "punt", "rule", 0.2)},
                {"scene": "why", "deep": True, "from": ("scene", "why"), "to": ("word", "punt", "why", 0.2)}],
    "punt": {"seconds": 2.2, "fromM": -34.0, "handsM": (0.34, 0.0, 1.45), "waveHz": 1.1, "waveDeg": 22.0, "tuckS": 0.4},
    "lines": {"color": (1.0, 0.72, 0.10), "strength": 5.0, "alpha": 0.95, "radiusM": 0.08, "liftM": 0.1, "halfM": 11.0, "growS": 0.5,
              "spot": {"from": ("word", "you", "rule"), "to": ("sceneEnd", "rule")},
              "back": {"from": ("word", "The defense", "rule"), "to": ("sceneEnd", "rule")},
              "way": {"from": ("word", "from 57", "setup"), "to": ("sceneEnd", "setup")},
              "far": {"from": ("word", "close enough", "why"), "to": ("sceneEnd", "why")}},
    "red": {"color": (1.0, 0.07, 0.04), "strength": 4.0, "alpha": 0.95},
    "trail": {"color": (1.0, 0.86, 0.55), "strength": 5.0, "alpha": 0.85, "radiusM": 0.05, "samples": 120, "fromS": 0.2},
    "cheer": {"scene": "close", "seconds": 0.5},
    "fStop": 6.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "spot", "eye": (7.6, 1.6, 1.5), "look": (-8.0, -0.4, 1.7), "fov": 40.0},
        {"when": ("sceneEnd", "hook"), "on": "spot", "eye": (6.2, 1.1, 1.2), "look": (-8.0, -0.3, 1.8), "fov": 40.0},
        {"when": ("scene", "rule"), "on": "spot", "eye": (-5.6, -2.0, 1.2), "look": (0.0, 0.0, 1.75), "fov": 42.0, "cut": True},
        {"when": ("word", "you", "rule"), "on": "spot", "eye": (-5.0, -2.4, 1.3), "look": (0.0, 0.0, 1.45), "fov": 42.0},
        {"when": ("word", "The defense", "rule", -0.1), "on": "spot", "eye": (10.5, 2.0, 7.0), "look": (-5.0, 0.0, 0.0), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "rule"), "on": "spot", "eye": (11.5, 2.4, 8.0), "look": (-5.0, 0.0, 0.0), "fov": 48.0},
        {"when": ("scene", "setup"), "on": "spot", "eye": (9.0, -3.0, 4.0), "look": (-20.0, 0.0, 1.5), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "setup"), "on": "spot", "eye": (13.0, -3.0, 12.0), "look": (-28.0, 0.0, 0.0), "fov": 42.0},
        {"when": ("scene", "kick"), "on": "spot", "eye": (-3.2, 3.3, 0.8), "look": (1.6, -0.2, 0.95), "fov": 44.0, "cut": True},
        {"when": ("word", "runs", "kick", 0.45), "on": "spot", "eye": (-3.4, 2.8, 0.8), "look": (0.6, -0.1, 0.95), "fov": 44.0},
        {"when": ("word", "runs", "kick", 0.451), "on": "spot", "eye": (6.5, 0.9, 1.6), "look": (-26.0, 0.0, 9.0), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "kick"), "on": "spot", "eye": (4.5, 0.7, 2.0), "look": (-46.0, 0.0, 7.0), "fov": 24.0},
        {"when": ("scene", "since"), "on": "posts", "eye": (-7.5, 1.6, 1.4), "look": (4.0, 0.0, 6.0), "fov": 62.0, "cut": True},
        {"when": ("sceneEnd", "since"), "on": "posts", "eye": (-8.5, 1.2, 1.3), "look": (4.0, 0.0, 5.4), "fov": 62.0},
        {"when": ("scene", "why"), "on": "deep", "eye": (-4.8, -2.2, 1.4), "look": (0.0, 0.0, 1.60), "fov": 42.0, "cut": True},
        {"when": ("word", "close enough", "why", -0.1), "on": "deep", "eye": (-4.4, -2.4, 1.4), "look": (0.0, 0.0, 1.50), "fov": 42.0},
        {"when": ("word", "close enough", "why", -0.099), "on": "deep", "eye": (9.0, -2.0, 9.0), "look": (-24.0, 0.0, 0.0), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "why"), "on": "deep", "eye": (13.0, -2.0, 19.0), "look": (-34.0, 0.0, 0.0), "fov": 46.0},
        {"when": ("scene", "close"), "on": "spot", "eye": (-4.6, 1.6, 1.0), "look": (0.4, -0.2, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "close"), "on": "spot", "eye": (-5.4, 0.6, 1.0), "look": (0.4, -0.2, 1.30), "fov": 42.0},
    ],
    "hide": (0.0, 0.0, -50.0), "parked": (0.0, 72.0),        # where a man out of the shot waits: outside the bowl
}
KICK, BACK = (-1.0, 0.0), (1.0, 0.0)


def build(timing):
    football.field(dome=True)
    lighting.indoor_arena(football.DOME_LIGHTS)
    bar = football.crossbar_top(-1)
    spot = (bar[0] + CFG["yards"] * football.YD, 0.0)
    deep = (bar[0] + CFG["deepYards"] * football.YD, 0.0)
    half = football.DIMENSIONS["ballLengthM"] / 2
    rest = (*spot, half)
    H, D, P = CFG["heightM"], CFG["defence"], CFG["punt"]
    ball = football.ball()
    held_by = football.holder(CFG["light"], H, spot, (*spot, 2 * half), KICK)
    held_at = held_by.root.location.copy()
    kicker = football.Kicker(CFG["light"], (*spot, half), 0.0)
    line_x = spot[0] - CFG["backYards"] * football.YD
    for i, y in enumerate(D):
        football.Player(f"defender {i}", H + 0.02 * (i % 4), CFG["dark"]).stand((line_x - CFG["defenceBackM"], y), BACK, football.POSES["stance"])
    for i, (x, y) in enumerate(CFG["mates"]):
        football.Player(f"mate {i}", H + 0.03 * (i % 3), CFG["light"]).stand((spot[0] + x, y), KICK, football.POSES["stance"])
    catcher = football.Player("catcher", 1.82, CFG["light"])

    F, L, T = CFG["flight"], CFG["lines"], CFG["trail"]
    g = (0.0, 0.0, -CFG["gravityMs2"])
    kick = Flight(rest, (bar[0], 0.0, bar[2] + F["barClearM"]), g, F["seconds"])

    def flown(tau):
        """The kicked ball tau seconds after the strike, on past the bar for afterS."""
        s = min(max(tau, 0.0), F["seconds"] + F["afterS"])
        return [a + v * s + 0.5 * c * s * s for a, v, c in zip(kick.start, kick.v0, kick.accel)]

    punts = {}
    for c in CFG["catches"]:
        at = deep if c["deep"] else spot
        hands = (at[0] - P["handsM"][0], at[1], P["handsM"][2])
        punts[c["scene"]] = (at, Flight((at[0] + P["fromM"], 0.0, 1.0), hands, g, P["seconds"]), when(timing, c["from"]), when(timing, c["to"]))
    gold, red = draw.glow("gold", L), draw.glow("red", CFG["red"])
    across = lambda name, x: draw.tube(name, [(x, -L["halfM"], L["liftM"]), (x, L["halfM"], L["liftM"])], L["radiusM"], gold)
    lines = {"spot": across("the spot", spot[0]), "back": across("10 yards", line_x),
             "way": draw.tube("57 yards", [(*spot, L["liftM"]), (bar[0], 0.0, L["liftM"])], L["radiusM"] * 2, gold),
             "far": draw.tube("too far", [(*deep, L["liftM"]), (bar[0], 0.0, L["liftM"])], L["radiusM"] * 2, red)}
    spans = {k: (when(timing, L[k]["from"]), when(timing, L[k]["to"])) for k in lines}
    trail = draw.trail("kick", flown, F["seconds"] + F["afterS"], T["samples"], T["radiusM"], draw.glow("trail", T))
    clock = Track(timing, CFG["clock"])
    scenes = {sid: timing.scene(sid) for sid in timing.scenes}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "spot": lambda: (*spot, 0.0), "deep": lambda: (*deep, 0.0), "posts": lambda: (bar[0], 0.0, 0.0)})

    def catch(t, now):
        """A punt coming down to a man who has waved for a fair catch, then in his arm."""
        at, punt, t0, t1 = punts[now]
        s = P["seconds"] - (t1 - t)
        if s < P["seconds"]:
            wave = {"shoulder_r": (-172, P["waveDeg"] * math.sin(2 * math.pi * P["waveHz"] * t), 0), "elbow_r": (-8, 0, 0)}
            up = ease(progress(s, P["seconds"] - 0.9, P["seconds"] - 0.2))
            catcher.stand(at, KICK, poses.mix({**football.POSES["stance"], **wave}, {**football.POSES["stance"], **football.POSES["catch"]}, up))
            v = [a + b * s for a, b in zip(punt.v0, punt.accel)]
            football.point_ball(ball, punt.at(s), v)
        else:
            k = ease(progress(t, t1, t1 + P["tuckS"]))
            catcher.stand(at, KICK, poses.mix({**football.POSES["stance"], **football.POSES["catch"]}, {**football.POSES["stance"], **football.POSES["tuck"]}, k))
            football.point_ball(ball, *catcher.tucked_ball())

    def the_kick(t, now):
        tau = clock.at(t)
        catcher.stand(CFG["parked"], KICK, football.POSES["stance"])
        held_by.root.location = held_at
        kicker.update(tau)
        if now == CFG["cheer"]["scene"]:
            k = ease(progress(t, scenes[now][0], scenes[now][0] + CFG["cheer"]["seconds"]))
            kicker.man.stand(spot, KICK, poses.mix(football.POSES["stance"], poses.CELEBRATE, k))
            held_by.root.location = CFG["hide"]
        if tau < 0:
            football.point_ball(ball, rest, (0.0, 0.0, 1.0))
        else:
            football.point_ball(ball, flown(tau), (math.sin(F["spinRadS"] * tau), 0.0, math.cos(F["spinRadS"] * tau)))
        whole = F["seconds"] + F["afterS"]
        draw.reveal(trail, T["fromS"] / whole if tau > T["fromS"] else 0.0, min(1.0, tau / whole) if tau > T["fromS"] else 0.0)

    def update(t):
        now = next(sid for sid, (a, _) in reversed(scenes.items()) if t >= a)
        if now in punts:
            kicker.man.stand(CFG["parked"], KICK, football.POSES["stance"])
            held_by.root.location = CFG["hide"]
            draw.reveal(trail, 0.0, 0.0)
            catch(t, now)
        else:
            the_kick(t, now)
        for name, tube in lines.items():
            a, b = spans[name]
            draw.reveal(tube, 0.0, ease(progress(t, a, a + L["growS"])) if t < b else 0.0)
        cam.update(t)

    curves = [trail, *lines.values()]
    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), (held_by.root, ("location",)), *cam.targets(),
                              *catcher.targets(), *kicker.man.targets(), *[x for c in curves for x in draw.reveal_targets(c)]],
             cuts=[*cam.cuts(), *(a for a, _ in scenes.values())])
