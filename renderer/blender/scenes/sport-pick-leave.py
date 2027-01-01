"""sport-pick-leave: the referee's arm is up and a penalty is coming on the other team, seen through the
goalie's own eyes: stay in the net, or leave it empty?

"Me" guards the -Y net and is the camera; his team attacks the +Y one. Takes, each on the clock in seconds: "stay"
(from the first pass: 5 against 5, and the shot is saved), "whistle" (from when the other team controls the puck),
"go" (from when he leaves: to the bench, where a sixth attacker jumps on), "six" (from the first pass: the extra
man is open and scores) and "own" (from a pass back that nobody meets). Places at the far end are (to the side, metres
out from that goal line)."""
import math

from lib import draw, gear, poses, rig
from lib.figure import Figure
from lib.keys import when
from lib.motion import ease, facing_deg, lerp, lerp3, turn, unit
from lib.pov import Pov, riding
from lib.timing import progress
from sports import hockey

BLUE, DARK, GREY = (0.05, 0.17, 0.36), (0.05, 0.055, 0.07), (0.20, 0.21, 0.23)
P, UP_ICE = hockey.POSES, (0.0, 1.0)
CFG = {
    "menM": 1.86, "goalieM": 1.90,
    "crease": 1.05, "hands": {"_l": (-0.12, -0.60, 0.50), "_r": (0.14, -0.58, 0.42)},                  # he holds them up, into his view
                                                            # how far out of his net he stands
    "leave": {"bench": (11.2, -5.0), "startS": 0.1, "s": 4.1, "turnS": (0.0, 0.5), "eyeM": 1.56, "aheadM": 0.66, "bobM": 0.02, "stepM": 2.2},
    "sixth": {"from": (11.6, -2.6), "via": (8.6, 2.0), "to": (6.0, 17.0), "s": (2.5, 5.6), "hopM": 0.45, "hopS": (2.3, 2.9)},
    "bench": {"y": -4.0, "men": [-5.0, -3.9]},
    # the attack, at the far end: five of ours, five of theirs, and where the sixth man waits
    "ours": [(-7.2, 9.5), (6.6, 10.5), (-0.5, 17.5), (-8.6, 3.8), (3.0, 2.6)], "theirs": [(-5.6, 7.9), (4.9, 8.3), (0.2, 13.8), (-5.4, 3.4), (2.3, 1.9)], "open": (7.4, 4.2),
    "drift": {"m": 0.35, "hz": 0.32},
    "pass": {"from": 0, "by": {"stay": 2, "six": 5}, "s": {"stay": (0.0, 0.62), "six": (0.0, 0.62)}, "shotS": {"stay": 1.45, "six": 1.15}, "puckS": {"stay": 0.72, "six": 0.26},
             "at": {"stay": (-0.62, 0.95, 0.62), "six": (0.62, -0.45, 0.50)}},
    "keeper": {"outM": 1.0, "stay": {"s": (1.75, 2.1), "reach": {"_l": (0.14, -0.05, -0.02)}, "sideM": -0.25}, "six": {"s": (1.15, 1.6), "reach": {"_r": (-0.22, 0.0, -0.12)}, "sideM": 0.30}},
    "lampS": 1.42, "lampW": 250.0,
    "ref": {"heightM": 1.84, "at": (-1.5, -19.4), "upS": 0.35, "farAt": (-10.2, 9.0), "glideM": 1.5},
    "band": {"lengthM": 0.24, "radii": (0.058, 0.050), "backM": 0.27, "color": (1.0, 0.20, 0.01), "rough": 0.6},        # the orange armbands a referee wears
    # the whistle: one of theirs picks the puck up beside the referee
    "taker": {"at": (1.1, -17.4), "from": (3.1, -14.2), "way": (-0.55, -0.85), "puckFrom": (-2.2, -12.8), "downS": (0.25, 0.6)},
    # what the penalty is for: one of ours on the ice, and the man who tripped him over him
    "foul": {"down": (1.5, -18.4), "way": (0.5, -0.85), "by": (2.8, -17.3), "liftM": 0.10,
             "pose": {"hips": (80, 0, 0), "neck": (-30, 0, 0), "shoulder_l": (-120, -14, 0), "shoulder_r": (-120, 14, 0), "elbow_l": (-60, 0, 0), "elbow_r": (-60, 0, 0), "knee_l": (10, 0, 0), "knee_r": (36, 0, 0)}},
    "trail": {"color": (1.0, 0.60, 0.10), "strength": 2.4, "alpha": 0.6, "radiusM": 0.022},
    # the own goal: a pass back from the far blue line, past the man it was meant for, and into the empty net
    "own": {"passer": (-3.0, 3.5), "meant": (3.4, -6.0), "s": 2.6, "into": (0.35, 0.55), "passS": (-0.45, 0.0)},
    "arm": [{"from": ("word", "the referee's", "hook", -0.3), "to": ("word", "moment", "why", 1.3)}],
    "takes": [{"when": ("scene", "hook"), "play": "wait"}, {"when": ("word", "Your team", "wrong"), "play": "stay"}, {"when": ("scene", "why"), "play": "whistle"}, {"when": ("scene", "again"), "play": "go"},
              {"when": ("scene", "win"), "play": "six"}, {"when": ("scene", "twist"), "play": "own"}, {"when": ("scene", "loop"), "play": "wait"}],
    "clock": [
        {"when": ("scene", "hook"), "v": -6.0}, {"when": ("sceneEnd", "hook"), "v": -2.5}, {"when": ("word", "Your team", "wrong", -0.01), "v": 0.0},
        {"when": ("word", "Your team", "wrong"), "v": -0.3, "cut": True}, {"when": ("word", "and the chance", "wrong"), "v": 1.5}, {"when": ("sceneEnd", "wrong"), "v": 3.2},
        {"when": ("scene", "why"), "v": -2.6, "cut": True}, {"when": ("word", "control", "why"), "v": 0.0}, {"when": ("sceneEnd", "why"), "v": 3.0},
        {"when": ("scene", "again"), "v": -0.9, "cut": True}, {"when": ("word", "leave", "again"), "v": 0.1}, {"when": ("word", "sixth", "again"), "v": 2.7}, {"when": ("sceneEnd", "again"), "v": 4.3},
        {"when": ("scene", "win"), "v": -0.9, "cut": True}, {"when": ("word", "open", "win"), "v": 0.65}, {"when": ("word", "scores", "win"), "v": 1.35}, {"when": ("sceneEnd", "win"), "v": 3.0},
        {"when": ("scene", "twist"), "v": -1.6, "cut": True}, {"when": ("word", "sends", "twist"), "v": 0.0}, {"when": ("word", "net", "twist", 0.3), "v": 2.6}, {"when": ("sceneEnd", "twist"), "v": 4.5},
        {"when": ("scene", "loop"), "v": -6.0, "cut": True}, {"when": ("sceneEnd", "loop"), "v": -2.5},
    ],
    "outside": [{"from": ("word", "Your team", "wrong"), "to": ("scene", "again")}, {"from": ("scene", "win"), "to": ("scene", "loop")}],
    "fStop": 9.0,
    "camera": [
        {"when": ("scene", "hook"), "lookOn": "foul", "look": (-0.9, 0, 0.5), "fov": 80.0},
        {"when": ("word", "the referee's", "hook"), "lookOn": "ref", "look": (0.9, 0, 1.0), "fov": 60.0},
        {"when": ("word", "arm", "hook", 0.3), "lookOn": "ref", "look": (0.1, 0, 1.6), "fov": 34.0},
        {"when": ("word", "Pick", "hook", 0.3), "lookOn": "ref", "look": (1.2, 0, 0.7), "fov": 72.0},
        {"when": ("sceneEnd", "count"), "lookOn": "ref", "look": (1.2, 0, 0.6), "fov": 76.0},
        {"when": ("word", "Your team", "wrong", -0.001), "lookOn": "ref", "look": (1.5, 0, 0.9), "fov": 72.0},
        {"when": ("word", "Your team", "wrong"), "on": "far", "eye": (4.2, -19.5, 4.6), "look": (-0.4, -6.0, 0.2), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "wrong"), "on": "far", "eye": (-2.0, -9.5, 2.1), "look": (0.0, -0.9, 0.7), "fov": 44.0},
        {"when": ("scene", "why"), "on": "ref", "eye": (1.7, 3.2, 1.5), "look": (0.0, 0.0, 1.5), "fov": 48.0, "cut": True},
        {"when": ("word", "The moment", "why"), "on": "ref", "eye": (2.6, 7.2, 2.2), "look": (1.5, 1.2, 0.9), "fov": 52.0},
        {"when": ("sceneEnd", "why"), "on": "ref", "eye": (2.3, 6.6, 2.0), "look": (1.3, 1.0, 1.0), "fov": 50.0},
        {"when": ("scene", "again"), "lookOn": "ref", "look": (1.2, 0, 0.6), "fov": 78.0, "cut": True},
        {"when": ("word", "leave", "again", 0.3), "lookOn": "ahead", "look": (0, 0, -3.0), "fov": 82.0},
        {"when": ("word", "race", "again", 0.4), "lookOn": "ahead", "look": (0, 0, -2.4), "fov": 84.0},
        {"when": ("word", "sixth", "again"), "lookOn": "sixth", "look": (0, 0, 0.9), "fov": 72.0},
        {"when": ("sceneEnd", "again"), "lookOn": "sixth", "look": (0, 0, 1.0), "fov": 46.0},
        {"when": ("scene", "win"), "on": "far", "eye": (-1.5, -20.5, 5.0), "look": (0.9, -6.0, 0.2), "fov": 52.0, "cut": True},
        {"when": ("word", "open", "win", -0.001), "on": "far", "eye": (0.5, -16.5, 4.0), "look": (2.4, -3.5, 0.5), "fov": 48.0},
        {"when": ("word", "open", "win"), "on": "far", "eye": (11.0, -8.6, 1.9), "look": (4.2, -2.4, 0.8), "fov": 54.0, "cut": True},
        {"when": ("sceneEnd", "win"), "on": "far", "eye": (10.4, -8.4, 1.8), "look": (5.0, -3.0, 1.0), "fov": 52.0},
        {"when": ("scene", "twist"), "on": "passer", "eye": (1.9, -4.2, 1.5), "look": (0.2, 0.2, 0.9), "fov": 50.0, "cut": True},
        {"when": ("word", "team sends", "twist", 0.25), "on": "passer", "eye": (1.5, -3.8, 1.4), "look": (0.2, 0.2, 0.8), "fov": 50.0},
        {"when": ("word", "the puck", "twist"), "on": "puck", "eye": (-0.7, 3.4, 1.7), "look": (0.15, -4.5, 0.0), "fov": 62.0, "cut": True},
        {"when": ("word", "net", "twist", 0.3), "on": "puck", "eye": (-0.5, 3.3, 1.2), "look": (0.1, -1.0, 0.3), "fov": 54.0},
        {"when": ("sceneEnd", "twist"), "on": "puck", "eye": (-0.4, 2.8, 1.0), "look": (0.0, -0.5, 0.35), "fov": 52.0},
        {"when": ("scene", "loop"), "lookOn": "ref", "look": (1.2, 0, 0.6), "fov": 80.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "lookOn": "ref", "look": (0.9, 0, 0.9), "fov": 62.0},
    ],
    "aheadM": 10.0,
}


def build(timing):
    hockey.rink()
    hockey.lights()
    hockey.goal(1)
    hockey.goal(-1)
    lit, unlit, lamp = hockey.goal_lamp(1)
    gl, glide, carry, hz = hockey.goal_line_y(), P["glide"], hockey.SHOT["carryDeg"], hockey.RUSH["strideHz"]
    L, X, A, R, T, O, K = (CFG[k] for k in ("leave", "sixth", "pass", "ref", "taker", "own", "keeper"))
    me, keeper = hockey.Goalie("me", CFG["goalieM"], BLUE), hockey.Goalie("keeper", CFG["goalieM"], DARK)
    ours = [hockey.Skater(f"ours {i}", CFG["menM"] - 0.01 * i, BLUE) for i in range(len(CFG["ours"]))]
    theirs = [hockey.Skater(f"theirs {i}", CFG["menM"] + 0.01 * i, DARK) for i in range(len(CFG["theirs"]))]
    sixth, taker = hockey.Skater("sixth", CFG["menM"], BLUE), hockey.Skater("taker", CFG["menM"] + 0.02, DARK)
    passer, meant = hockey.Skater("passer", CFG["menM"], BLUE), hockey.Skater("meant", CFG["menM"] + 0.01, BLUE)
    ref = Figure("referee", R["heightM"], GREY, outfit=hockey.LOOK["outfit"])
    hockey.dress(ref, gloves=False)
    for side in ("_l", "_r"):
        gear.hand_pad(ref, side, "armband", CFG["band"], hockey.plain("armband", CFG["band"]["color"], CFG["band"]["rough"]))
    bench = hockey.PenaltyBox(CFG["bench"]["y"])
    for y in CFG["bench"]["men"]:
        man = hockey.Skater(f"bench {y}", CFG["menM"], BLUE)
        bench.seat(man)
        man.fig.root.location.y += y - CFG["bench"]["y"]
    puck, high, state = hockey.puck(), hockey.DIMENSIONS["puckM"][1] / 2, {}
    home, gate, goal = (0.0, -gl + CFG["crease"]), L["bench"], (0.0, gl)
    raised = [(when(timing, a["from"]), when(timing, a["to"])) for a in CFG["arm"]]

    def far(p):
        """A place at the far end (to the side, metres out from that goal line) on the ice."""
        return (p[0], gl - p[1])

    def drifting(i, tau, at):
        """A man holding his place on the move: a slow glide to and fro."""
        D = CFG["drift"]
        a = 2 * math.pi * D["hz"] * tau + 1.7 * i
        return (at[0] + D["m"] * math.sin(a), at[1] + D["m"] * math.cos(0.8 * a))

    def shooting(man, at, tau, shot_s, target):
        """A man who takes the pass and lets a wrist shot go at shot_s; returns where the puck lies on his blade."""
        k = progress(tau, shot_s - hockey.RUSH["windupS"], shot_s)
        back = ease(progress(tau, shot_s + 0.5, shot_s + 1.0))
        pose, deg = hockey.wrist_shot(k)
        pose, deg = poses.mix(pose, glide, back), lerp(deg, carry, back)
        return man.puck_spot(*man.set(at, turn(unit(at, goal), unit(at, far(CFG["ours"][A["from"]])), 0.5 * (1 - k)), pose, deg))

    def attack(play, tau):
        """Both teams at the far end: a pass, a shot, and the save or the goal; returns the puck."""
        by = A["by"].get(play)
        shooter = sixth if by == len(ours) else ours[by] if by is not None else None
        here = far(CFG["open"]) if shooter is sixth else drifting(by, 0.0, far(CFG["ours"][by])) if shooter else None
        for i, man in enumerate(ours):
            if man is shooter:
                continue
            at = drifting(i, tau, far(CFG["ours"][i]))
            blade = man.set(at, unit(at, here or goal), glide, carry)
            if i == A["from"]:
                start = man.puck_spot(*blade)
        for i, man in enumerate(theirs):
            at = drifting(i + 5, tau, far(CFG["theirs"][i]))
            man.set(at, unit(at, far(CFG["ours"][i])), glide, carry)
        if shooter is None:
            keeper.set((0.0, gl - K["outM"]), (0.0, -1.0))
            return start
        shot_s, target = A["shotS"][play], (A["at"][play][0], gl - A["at"][play][1], A["at"][play][2])
        blade = shooting(shooter, here, tau, shot_s, target)
        spec = K[play]
        k = ease(progress(tau, *spec["s"]))
        keeper.set((spec["sideM"] * k, gl - K["outM"]), unit((0.0, gl - K["outM"]), lerp3((*start[:2], 0), (*here, 0), ease(progress(tau, *A["s"][play])))[:2]), {h: tuple(k * c for c in v) for h, v in spec["reach"].items()})
        let_go = state.setdefault(f"shot {play}", None)
        if tau <= A["s"][play][0]:
            return start
        if tau < A["s"][play][1]:
            return lerp3(state.get(f"from {play}", start), blade, progress(tau, *A["s"][play]))
        if tau < shot_s or let_go is None:
            return blade
        flown = progress(tau, shot_s, shot_s + A["puckS"][play])
        if flown < 1:
            return lerp3(let_go, target, flown)
        if play == "stay":
            return keeper.fig.fingertip("_l")
        return lerp3(target, (target[0] * 0.8, gl + hockey.RUSH["restM"], high), ease(progress(tau, shot_s + A["puckS"][play], shot_s + A["puckS"][play] + 0.5)))

    def leaving(tau):
        """Me: in my crease, and from there to the bench as fast as the pads allow."""
        t = progress(tau, L["startS"], L["startS"] + L["s"])
        k = t * t * (3 - 2 * t) * 0.5 + t * 0.5
        way = unit(home, gate)
        at = (lerp(home[0], gate[0], k), lerp(home[1], gate[1], k))
        facing = turn(UP_ICE, way, ease(progress(tau, *L["turnS"])))
        state.update(way=facing, metres=math.dist(home, at) * poses.STRIDE_M / (2 * L["stepM"]), still=1 - ease(progress(t, 0.0, 0.08)))
        if t <= 0:
            me.set(home, facing, CFG["hands"])
        else:
            me.play(at, facing, hockey.stride(glide, tau, hz, 1 - ease(progress(t, 0.9, 1.0))), carry)

    def joining(tau):
        """The sixth man over the boards and away up the ice."""
        t = progress(tau, *X["s"])
        a, b, c = X["from"], X["via"], X["to"]
        at, ahead = ([(1 - u) ** 2 * p + 2 * (1 - u) * u * q + u * u * r for p, q, r in zip(a, b, c)] for u in (t, min(1.0, t + 0.03)))
        sixth.set(at, unit(at, ahead) if t < 0.97 else UP_ICE, hockey.stride(glide, tau, hz, min(1.0, 6 * t)), carry)
        lift = X["hopM"] * math.sin(math.pi * progress(tau, *X["hopS"]))
        sixth.fig.root.location.z += lift
        sixth.stick.shaft.location.z += lift
        sixth.stick.blade.location.z += lift

    def whistling(tau):
        """One of theirs gets the puck on his blade beside the referee."""
        k = ease(progress(tau, -1.6, 1.4))
        at = (lerp(T["from"][0], T["at"][0], k), lerp(T["from"][1], T["at"][1], k))
        blade = taker.puck_spot(*taker.set(at, unit((0, 0), T["way"]), hockey.stride(glide, tau, hz, 0.6 * (1 - k)), carry))
        return lerp3((*T["puckFrom"], high), blade, progress(tau, -1.4, 0.0))

    def own_goal(tau):
        """A pass back that slides past the man it was for and into the net he left."""
        k = progress(tau, *O["passS"])
        pose, deg = hockey.wrist_shot(k)
        target = (O["into"][0], -gl - O["into"][1])
        blade = passer.puck_spot(*passer.set(O["passer"], unit(O["passer"], target), poses.mix(pose, glide, ease(progress(tau, 0.5, 1.0))), deg))
        chase = ease(progress(tau, 0.5, 3.4))
        at = (lerp(O["meant"][0], 1.9, chase), lerp(O["meant"][1], -gl + 5.5, chase))
        meant.set(at, unit((0, 0), (-0.25, -1.0)) if chase > 0 else unit(at, O["passer"]), hockey.stride(glide, tau, hz, min(1.0, 4 * chase) * (1 - ease(progress(chase, 0.8, 1.0)))), carry)
        if tau <= 0:
            return blade
        gone = progress(tau, 0.0, O["s"])
        return lerp3(state.get("sent", blade), (*target, high), 1 - (1 - gone) ** 1.25)

    def fouled():
        """The man who was tripped, flat on the ice, and the one who did it standing over him."""
        F = CFG["foul"]
        meant.set(F["down"], F["way"], F["pose"], carry)
        meant.fig.root.location.z += F["liftM"]
        taker.set(F["by"], unit(F["by"], F["down"]), glide, carry)

    def sliding(play, tau):
        """How much of its line the puck has covered: what its trail shows."""
        if play == "own":
            return 1 - (1 - progress(tau, 0.0, O["s"])) ** 1.25
        return progress(tau, A["shotS"][play], A["shotS"][play] + A["puckS"][play])

    def referee(t, play, tau):
        """In the middle of the ice with his arm up (CFG["arm"]), or up with the attack."""
        up = max((ease(progress(t, a, a + R["upS"])) for a, b in raised if a <= t < b), default=0.0)
        if play in ("stay", "six", "go", "own"):
            up = 1.0
        elif play == "whistle":
            up = 1.0 - ease(progress(tau, *T["downS"]))
        at = far(R["farAt"]) if play in ("stay", "six") else R["at"]
        ref.place((*at, 0.0), facing_deg(unit(at, puck.location) if play != "wait" else unit(at, (0.0, 0.0))))
        ref.pose(poses.onto(P["upright"], P["armUp"], up))
        ref.plant(hockey.skate_height())

    def eyes():
        return riding(me.fig, state["way"], state["metres"], L, state["still"])

    def ahead():
        x, y, z = eyes()
        return (x + state["way"][0] * CFG["aheadM"], y + state["way"][1] * CFG["aheadM"], z)

    def the_puck(play, tau):
        if play in ("wait", "go"):
            return attack("wait", tau)
        return attack(play, tau) if play in ("stay", "six") else whistling(tau) if play == "whistle" else own_goal(tau)

    for play in ("stay", "six"):                                    # where the pass starts from and where the shot leaves the blade
        state[f"from {play}"] = attack(play, A["s"][play][0])
        state[f"shot {play}"] = attack(play, A["shotS"][play])
    state["sent"] = own_goal(0.0)
    glow = draw.glow("trail", {k: CFG["trail"][k] for k in ("color", "strength", "alpha")})
    ends = {**{p: (A["at"][p][0], gl - A["at"][p][1], A["at"][p][2]) for p in ("stay", "six")}, "own": (O["into"][0], -gl - O["into"][1], high)}
    starts = {"stay": state["shot stay"], "six": state["shot six"], "own": state["sent"]}
    trails = {p: draw.tube(f"trail {p}", [tuple(starts[p]), ends[p]], CFG["trail"]["radiusM"], glow) for p in ends}
    pov = Pov(timing, CFG, me.fig, {"eyes": eyes, "ahead": ahead, "foul": lambda: (*CFG["foul"]["down"], 0.0), "passer": lambda: (*O["passer"], 0.0), "puck": lambda: (*puck.location[:2], 0.0), "far": lambda: (*goal, 0.0), "ref": lambda: (*ref.root.location[:2], 0.0),
                                    "sixth": lambda: (*sixth.fig.root.location[:2], 0.0)})
    for plays, men in ((("wait", "stay", "go", "six"), (*ours, *theirs, keeper)), (("wait", "stay", "go"), (me,)), (("go", "six"), (sixth,)), (("wait", "go", "whistle"), (taker,)), (("own",), (passer,)), (("wait", "go", "own"), (meant,))):
        pov.only_in(plays, [m.fig for m in men], [part for m in men for part in (m.stick.shaft, m.stick.blade)])

    def update(t):
        play, tau = pov.now(t)
        leaving(tau if play == "go" else -1.0)
        puck.location = the_puck(play, tau)
        if play == "go":
            joining(tau)
        if play in ("wait", "go"):
            fouled()
        for name, trail in trails.items():
            draw.reveal(trail, 0.0, sliding(name, tau) if name == play else 0.0)
        referee(t, play, tau)
        on = play == "six" and tau > CFG["lampS"]
        lit.hide_render, unlit.hide_render, lamp.energy = not on, on, CFG["lampW"] if on else 0.0
        pov.update(t)

    everyone = (me, keeper, *ours, *theirs, sixth, taker, passer, meant)
    rig.bake(timing, update, [(puck, ("location",)), (lit, ("hide_render",)), (unlit, ("hide_render",)), (lamp, ("energy",)), *[x for c in trails.values() for x in draw.reveal_targets(c)], *pov.targets(), *ref.targets(), *[x for m in everyone for x in m.targets()]], cuts=pov.cuts())
