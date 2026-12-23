"""sport-first-mask: the night a bare-faced goalie said he would only go back in with his mask.

Everything happens at the +Y net, no one wears a helmet (it is 1959) until the last scene's modern
goalkeeper. The scenes are pictures (CFG["takes"]) on the narration's clock: the shot, the hurt
goalkeeper bent over his stick, the empty net, the mask on top of the goal between him and his coach,
the masked man back in his crease, and 11 pucks for 11 games without a loss."""
import math

from mathutils import Vector

from lib import draw, gear, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure, vinyl
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp3
from lib.timing import progress
from sports import hockey

LIGHT, DARK = (0.27, 0.285, 0.32), (0.045, 0.05, 0.06)
CFG = {
    "goalieM": 1.83, "menM": 1.80, "aheadM": 1.15, "strideHz": 1.2,
    "mask": {"gap": 0.012, "spanZ": (-0.138, 0.078), "spanDeg": 80.0, "taper": 0.34, "thickM": 0.005, "grid": (150, 140), "color": (0.80, 0.74, 0.62),
             "holes": [(-25.0, 0.004, 13.0, 0.017), (25.0, 0.004, 13.0, 0.017), (0.0, -0.088, 17.0, 0.011)]},
    "takes": [
        {"when": ("scene", "hook"), "play": "ready"}, {"when": ("word", "What", "hook"), "play": "shot"}, {"when": ("scene", "shot"), "play": "shot"},
        {"when": ("word", "face", "shot", 0.12), "play": "hurt"}, {"when": ("scene", "nobody"), "play": "hurt"}, {"when": ("word", "And", "nobody"), "play": "empty"},
        {"when": ("scene", "deal"), "play": "deal"}, {"when": ("scene", "back"), "play": "deal"}, {"when": ("word", "Plante", "back", -0.05), "play": "return"},
        {"when": ("word", "and Montreal", "back"), "play": "win"}, {"when": ("scene", "streak"), "play": "streak"}, {"when": ("scene", "loop"), "play": "modern"},
        {"when": ("word", "It", "loop"), "play": "ready"},
    ],
    "clock": [                                               # seconds from when the puck leaves the stick
        {"when": ("scene", "hook"), "v": 0.0}, {"when": ("word", "What", "hook"), "v": -1.0, "cut": True}, {"when": ("sceneEnd", "hook"), "v": -0.35, "hold": True},
        {"when": ("scene", "shot"), "v": -3.4, "cut": True}, {"when": ("word", "hits", "shot", -0.3), "v": 0.0}, {"when": ("word", "face", "shot", 0.12), "v": 0.55},
        {"when": ("sceneEnd", "loop"), "v": 0.6},
    ],
    "shooter": {"from": (-6.4, 19.0), "at": (-2.6, 9.2), "windupS": 0.8}, "airS": 0.55, "gravityMs2": 9.81, "faceM": 1.60,
    "others": {"light": [(-4.6, 11.5, 0.6), (3.6, 7.5, 0.3), (5.4, 13.5, 0.4)], "dark": [(4.6, 9.0, 0.4), (-3.0, 5.6, 0.2), (1.8, 14.5, 0.5)]},      # side, out, drift
    "hurt": {"pose": {"hips": (16, 0, 0), "waist": (52, 0, 0), "neck": (24, 0, 0), "hip_l": (-66, -12, 0), "knee_l": (72, 0, 0), "ankle_l": (-20, 0, 0),
                      "hip_r": (-66, 12, 0), "knee_r": (72, 0, 0), "ankle_r": (-20, 0, 0), "fingers_l": (30, 20, 0), "fingers_r": (60, 40, 0)},
             "bendS": 0.45, "handsM": {"_l": (0.10, -0.17, -0.03), "_r": (-0.10, -0.17, -0.05)}, "poles": {"_l": (1.0, 0.2, -0.8), "_r": (-1.0, 0.2, -0.8)},
             "stick": {"top": (-1.5, 0.35, 0.03), "heel": (-0.35, -0.75, 0.0)}},
    "deal": {"goalie": ((-0.80, -1.00), (0.55, -0.83)), "coach": ((0.82, -0.95), (-0.62, -0.78)), "coachM": 1.76, "suit": (0.05, 0.045, 0.04),
             "maskAt": (0.0, 0.18, 1.40), "hz": 0.9, "shakeDeg": 26.0, "no": ("word", "no mask", "deal"),
             "crossed": {"_l": (-0.074, -0.131, 0.665), "_r": (0.080, -0.153, 0.636)}, "elbows": {"_l": (1.0, -0.2, -0.7), "_r": (-1.0, -0.2, -0.7)},
             "stand": {"shoulder_l": (-20, -14, 0), "elbow_l": (-60, 0, 0), "shoulder_r": (-10, 14, 0), "elbow_r": (-30, 0, 0), "fingers_r": (70, 40, 0)}},
    "return": {"from": (2.8, 9.5), "s": 1.9},
    "win": {"mates": [(-1.5, 2.0), (1.45, 2.1), (-2.5, 3.6)], "stick": (0.30, 0.0, 0.92), "s": 0.4},
    "streak": {"pucks": 11, "stepM": 0.125, "outM": 2.55, "from": ("word", "11", "streak", -0.1), "overS": 1.1, "dropM": 0.35, "dropS": 0.16},
    "trail": {"color": (1.0, 0.78, 0.22), "strength": 4.0, "alpha": 0.8, "radiusM": 0.022, "samples": 60},
    "fStop": 4.5,
    "camera": [
        {"when": ("scene", "hook"), "on": "crease", "eye": (0.75, -2.7, 1.45), "look": (0.0, 0.0, 1.28), "fov": 38.0},
        {"when": ("word", "What", "hook", -0.001), "on": "crease", "eye": (0.45, -1.9, 1.52), "look": (0.0, 0.0, 1.40), "fov": 36.0},
        {"when": ("word", "What", "hook"), "on": "crease", "eye": (0.75, 1.75, 1.75), "look": (-1.1, -5.0, 0.95), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "crease", "eye": (0.55, 1.35, 1.75), "look": (-1.2, -5.0, 1.0), "fov": 44.0},
        {"when": ("scene", "shot"), "on": "shooter", "eye": (2.6, 3.0, 1.2), "look": (-0.2, -0.4, 0.95), "fov": 46.0, "cut": True},
        {"when": ("word", "hits", "shot", -0.25), "on": "shooter", "eye": (2.0, 2.3, 1.1), "look": (0.0, 0.0, 0.95), "fov": 44.0},
        {"when": ("word", "hits", "shot", -0.249), "on": "crease", "eye": (0.65, 1.55, 1.80), "look": (-0.7, -4.0, 1.15), "fov": 44.0, "cut": True},
        {"when": ("word", "face", "shot", 0.119), "on": "crease", "eye": (0.55, 1.45, 1.80), "look": (-0.6, -4.0, 1.20), "fov": 42.0},
        {"when": ("word", "face", "shot", 0.12), "on": "crease", "eye": (-3.0, -3.4, 1.3), "look": (0.0, 0.0, 0.85), "fov": 38.0, "cut": True},
        {"when": ("word", "And", "nobody", -0.001), "on": "crease", "eye": (-2.0, -3.0, 1.1), "look": (-0.1, 0.0, 0.85), "fov": 38.0},
        {"when": ("word", "And", "nobody"), "on": "crease", "eye": (2.4, -5.6, 1.5), "look": (0.0, 0.6, 0.65), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "nobody"), "on": "crease", "eye": (1.0, -4.2, 1.2), "look": (0.0, 0.8, 0.65), "fov": 42.0},
        {"when": ("scene", "deal"), "on": "net", "eye": (0.30, -0.85, 1.56), "look": (0.0, 0.10, 1.39), "fov": 34.0, "cut": True},
        {"when": ("word", "His", "deal", -0.001), "on": "net", "eye": (0.12, -0.70, 1.50), "look": (0.0, 0.10, 1.39), "fov": 34.0},
        {"when": ("word", "His", "deal"), "on": "net", "eye": (0.15, -6.8, 1.55), "look": (0.0, -0.6, 1.02), "fov": 40.0, "cut": True},
        {"when": ("word", "no mask", "deal", -0.151), "on": "net", "eye": (0.1, -6.2, 1.55), "look": (0.0, -0.6, 1.05), "fov": 40.0},
        {"when": ("word", "no mask", "deal", -0.15), "on": "net", "eye": (0.25, -3.1, 1.60), "look": (-0.78, -1.0, 1.50), "fov": 38.0, "cut": True},
        {"when": ("sceneEnd", "deal"), "on": "net", "eye": (0.10, -2.8, 1.60), "look": (-0.80, -1.0, 1.53), "fov": 36.0},
        {"when": ("scene", "back"), "on": "net", "eye": (-0.3, -3.3, 1.5), "look": (0.80, -0.95, 1.35), "fov": 40.0, "cut": True},
        {"when": ("word", "Plante", "back", -0.05), "on": "goalie", "eye": (-3.0, 0.9, 1.30), "look": (0.0, 0.1, 1.15), "fov": 42.0, "cut": True},
        {"when": ("word", "and Montreal", "back", -0.001), "on": "goalie", "eye": (-1.5, -2.2, 1.45), "look": (0.0, -0.3, 1.32), "fov": 40.0},
        {"when": ("word", "and Montreal", "back"), "on": "crease", "eye": (0.8, -5.8, 1.3), "look": (0.0, -0.5, 1.42), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "back"), "on": "crease", "eye": (0.4, -5.2, 1.2), "look": (0.0, -0.5, 1.46), "fov": 44.0},
        {"when": ("scene", "streak"), "on": "crease", "eye": (0.65, -2.3, 1.52), "look": (0.0, -0.4, 1.38), "fov": 38.0, "cut": True},
        {"when": ("word", "His", "streak", -0.05), "on": "crease", "eye": (0.45, -2.0, 1.52), "look": (0.0, -0.4, 1.40), "fov": 38.0},
        {"when": ("word", "His", "streak"), "on": "crease", "eye": (0.9, -4.7, 1.45), "look": (0.0, -0.8, 0.70), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "streak"), "on": "crease", "eye": (0.3, -4.2, 1.25), "look": (0.0, -0.8, 0.68), "fov": 40.0},
        {"when": ("scene", "loop"), "on": "crease", "eye": (-1.5, -3.0, 1.3), "look": (0.0, 0.0, 1.15), "fov": 40.0, "cut": True},
        {"when": ("word", "It", "loop", -0.001), "on": "crease", "eye": (-1.0, -2.6, 1.35), "look": (0.0, 0.0, 1.20), "fov": 40.0},
        {"when": ("word", "It", "loop"), "on": "crease", "eye": (0.95, -3.1, 1.40), "look": (0.0, 0.0, 1.22), "fov": 39.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "crease", "eye": (0.75, -2.7, 1.45), "look": (0.0, 0.0, 1.28), "fov": 38.0},
    ],
    "away": (0.0, -75.0), "hide": (0.0, 0.0, -50.0),
}
UP, DOWN = (0.0, 1.0), (0.0, -1.0)


def _unit(a, b):
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def build(timing):
    hockey.rink()
    hockey.lights()
    hockey.goal(1)
    hockey.goal(-1)
    gl, puck_z = hockey.goal_line_y(), hockey.DIMENSIONS["puckM"][1] / 2
    S, H, L, R, W, N, T = (CFG[k] for k in ("shooter", "hurt", "deal", "return", "win", "streak", "trail"))
    GLIDE, CARRY, DEG = hockey.POSES["glide"], hockey.POSES["carry"], hockey.SHOT["carryDeg"]
    crease = (0.0, gl - CFG["aheadM"])
    goalie, modern = hockey.Goalie("goalie", CFG["goalieM"], LIGHT, bare=True), hockey.Goalie("modern", CFG["goalieM"] + 0.05, DARK)
    shooter = hockey.Skater("shooter", CFG["menM"], DARK, helmet=False)
    men = {side: [hockey.Skater(f"{side} {i}", CFG["menM"] + 0.02 * i, kit, helmet=False) for i in range(len(CFG["others"][side]))]
           for side, kit in (("light", LIGHT), ("dark", DARK))}
    coach = Figure("coach", L["coachM"], L["suit"])
    worn = gear.face_mask(goalie.fig, "practice mask", CFG["mask"], vinyl("mask", CFG["mask"]["color"]))
    shown = worn.copy()                                                    # the same mask, off his face, on top of the net
    mesh.link(shown)
    shown.parent = None
    shown.matrix_world.identity()
    skull = Vector(goalie.fig.skull()[0])
    puck = hockey.puck()
    row = [hockey.puck() for _ in range(N["pucks"])]

    def out(place):
        """A place given as (side, metres out from the goal line)."""
        return (place[0], gl - place[1])

    def shoot(tau):
        """The shooter skating in, then through his shot; returns where the puck lies on his blade."""
        a, b = out(S["from"]), out(S["at"])
        k = ease(progress(tau, -3.4, -S["windupS"]))
        at, way = lerp3((*a, 0), (*b, 0), k)[:2], _unit(b, (0.0, gl))
        pose, deg = hockey.wrist_shot(progress(tau, -S["windupS"], 0.0))
        if tau < -S["windupS"]:
            pose, way = hockey.stride(CARRY, tau, CFG["strideHz"], 0.8), _unit(a, b)
        return shooter.puck_spot(*shooter.set(at, way, pose, deg))

    released = shoot(0.0)
    face = (crease[0], crease[1] - 0.12, CFG["faceM"])
    flight = Flight(released, face, (0.0, 0.0, -CFG["gravityMs2"]), CFG["airS"])
    trail = draw.trail("shot", flight.at, flight.seconds, T["samples"], T["radiusM"], draw.glow("trail", T))

    def rest_of_them(tau, watch):
        for side, team in men.items():
            for man, (x, y, drift) in zip(team, CFG["others"][side]):
                here = out((x, y + drift * tau))
                man.set(here, _unit(here, watch), hockey.stride(GLIDE, tau + x, CFG["strideHz"], 0.35), DEG)

    def ready(tau, t):
        goalie.set(crease, DOWN)
        rest_of_them(tau, crease)
        shooter.set(CFG["away"], DOWN, GLIDE, DEG)
        return CFG["hide"]

    def shot(tau, t):
        goalie.set(crease, DOWN)
        rest_of_them(tau, crease)
        held = shoot(tau)
        return held if tau < 0 else flight.at(min(tau, flight.seconds))

    def hurt(tau, t):
        """Bent over with both hands to his face, his stick on the ice."""
        k, f = ease(progress(t, takes_at["hurt"], takes_at["hurt"] + H["bendS"])), goalie.fig
        rest_of_them(0.3, crease)
        shooter.set(out(S["at"]), _unit(out(S["at"]), crease), GLIDE, DEG)
        f.place((*crease, 0.0), facing_deg(DOWN))
        f.pose(poses.mix(hockey.POSES["ready"], H["pose"], k))
        f.plant(hockey.skate_height())
        head, turn = Vector(f.position("head")), f.root.matrix_basis.to_3x3()
        for side, off in H["handsM"].items():
            f.reach(side, head + turn @ Vector(off), turn @ Vector(H["poles"][side]))
        top, heel = (Vector((*crease, 0.0)) + Vector(H["stick"][e]) for e in ("top", "heel"))
        goalie.stick.hold(top, heel, _unit(top, heel))
        return (*out((-0.9, 2.2)), puck_z)

    def empty(tau, t):
        ready(0.4, t)
        goalie.set(CFG["away"], DOWN)
        return CFG["hide"]

    def deal(tau, t):
        """He on one side of the net, the coach on the other, the mask on top between them."""
        empty(tau, t)
        (gx, gy), way = L["goalie"]
        no = max(0.0, 1.0 - abs(t - takes_at["no"] - 0.7) / 0.9)
        shake = L["shakeDeg"] * math.sin(2 * math.pi * L["hz"] * (t - takes_at["no"])) * ease(no)
        f = goalie.fig
        f.place((gx, gl + gy, 0.0), facing_deg(way))
        f.pose({**L["stand"], "head": (0.0, 0.0, shake)})
        f.plant(hockey.skate_height())
        top = Vector(f.position("wrist_r"))
        goalie.stick.hold(top, goalie.stick.heel_toward(top, way), way)
        (cx, cy), way = L["coach"]
        coach.place((cx, gl + cy, 0.0), facing_deg(way))
        coach.pose({**poses.STAND, "neck": (6, 0, 0), "head": (0.0, 0.0, -0.35 * shake), "fingers_l": (40, 20, 0), "fingers_r": (40, 20, 0)})
        coach.plant()
        coach.hands_to(L["crossed"], L["elbows"])
        return CFG["hide"]

    def back(tau, t):
        ready(0.6, t)
        k = ease(progress(t, takes_at["return"], takes_at["return"] + R["s"]))
        a = out(R["from"])
        at = lerp3((*a, 0), (*crease, 0), k)[:2]
        if k < 1:
            way = Vector(_unit(a, crease)).lerp(Vector((0.0, -1.0)), ease(progress(k, 0.75, 1.0))).normalized()
            goalie.play(at, tuple(way), hockey.stride(CARRY, t, CFG["strideHz"], 0.8 * (1 - k)), DEG)
        else:
            goalie.set(crease, DOWN)
        return CFG["hide"]

    def win(tau, t):
        k, f = ease(progress(t, takes_at["win"], takes_at["win"] + W["s"])), goalie.fig
        empty(tau, t)
        f.place((*crease, 0.0), facing_deg(DOWN))
        f.pose(poses.mix(hockey.POSES["ready"], {**poses.CELEBRATE, "fingers_r": (70, 40, 0)}, k))
        f.plant(hockey.skate_height())
        top = Vector(f.position("wrist_r"))
        goalie.stick.hold(top, top + Vector(W["stick"]), (1.0, 0.0))
        for man, place in zip(men["light"], W["mates"]):
            here = out(place)
            man.set(here, _unit(here, crease), hockey.stride(GLIDE, t, CFG["strideHz"], 0.3), DEG)
        return CFG["hide"]

    def the_modern(tau, t):
        ready(0.0, t)
        goalie.set(CFG["away"], DOWN)
        modern.set(crease, DOWN)
        return CFG["hide"]

    pictures = {"ready": ready, "shot": shot, "hurt": hurt, "empty": empty, "deal": deal, "return": back, "win": win, "streak": ready, "modern": the_modern}
    masked = ("return", "win", "streak")
    takes = [(when(timing, k["when"]), k["play"]) for k in CFG["takes"]]
    takes_at = {**{p: s for s, p in reversed(takes)}, "no": when(timing, L["no"]), "pucks": when(timing, N["from"])}
    clock = Track(timing, CFG["clock"])
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "crease": lambda: (*crease, 0.0), "goalie": lambda: (*goalie.fig.root.location[:2], 0.0), "net": lambda: (0.0, gl, 0.0), "shooter": lambda: (*shooter.fig.root.location[:2], 0.0)})

    def update(t):
        play = [p for s, p in takes if t >= s][-1]
        tau = clock.at(t)
        coach.place((*CFG["away"], 0.0))
        modern.set((CFG["away"][0] + 3, CFG["away"][1]), DOWN)
        puck.location = pictures[play](tau, t)
        draw.reveal(trail, 0.0, progress(tau, 0.0, flight.seconds) if play == "shot" else 0.0)
        worn.hide_render = play not in masked
        spot = Vector((L["maskAt"][0], gl + L["maskAt"][1], L["maskAt"][2]))
        shown.location = spot - Vector((0.0, skull.y, skull.z)) if play == "deal" else CFG["hide"]
        for i, p in enumerate(row):
            a = takes_at["pucks"] + i / len(row) * N["overS"]
            k = progress(t, a, a + N["dropS"])
            p.location = ((i - (len(row) - 1) / 2) * N["stepM"], gl - N["outM"], puck_z + N["dropM"] * (1 - k ** 2)) if play == "streak" and k > 0 else CFG["hide"]
        cam.update(t)

    everyone = [goalie, modern, shooter, *men["light"], *men["dark"], coach]
    rig.bake(timing, update, [*[(p, ("location",)) for p in (puck, *row)], (worn, ("hide_render",)), (shown, ("location",)), *draw.reveal_targets(trail),
                              *cam.targets(), *[x for m in everyone for x in m.targets()]],
             cuts=[*cam.cuts(), *(s for s, _ in takes), *(k["t"] for k in clock.keys if k.get("cut"))])
