"""prisoner_2 (prototype): the second half of the 1982 snow game's night: the straight line, the swerve, the kick, the coach
who lost, and the prisoner's answer. Built on prisoner.py's film set; its seconds are the narration's, but for the pictures
the edit cuts in from elsewhere."""
import math

from lib import poses
from lib.figure import Figure
from lib.motion import Flight, ease, facing_deg, lerp
from lib.timing import progress
from scenes import prisoner
from scenes.prisoner import CFG as SET, X, blink, shot
from sports import football

SPOT = (-24.70, 0.0)                                     # where the ball goes down: 33 yards from the posts
LINE = SPOT[0] - 7 * football.DIMENSIONS["yardM"]        # where it is snapped
RIVAL = (-24.0, 27.0)                                    # the other coach's place on the far sideline
CFG = {
    "veer": {"from": -9.5, "at": -2.4, "until": 2.4, "back": 10.0},     # along the field (m): leaves the line, is on the spot, goes back to the line
    # the kick, in seconds of the film's clock
    "snap": (19.72, 20.18), "putDownS": 0.22, "hit": 20.95, "flightS": 1.30, "beyondS": 0.5, "overBarM": 1.15, "gravityMs2": 9.81, "spinRadS": 21.0,
    "hop": {"m": 0.17, "hz": 1.7},
    # the narrator's words for the man's answer, in seconds of its shot, and how wide each opens his mouth
    "answer": [(1.10, 1.30, 0.42), (1.30, 1.55, 0.25), (1.55, 1.85, 0.48), (2.40, 2.62, 0.50), (2.62, 2.80, 0.30), (2.80, 2.95, 0.20), (2.95, 3.35, 0.46)],
}
SHOTS = prisoner.on_clock([
    shot("along", 3.5, ((X + 1.2, 2.0, 7.6), (X + 0.6, 0.6, 6.8)), ((X, -15.0, 0.3), (X, -13.0, 0.3)), 25.0, ((X + 5.0, -46.0, 14.0), 52000.0), ((X - 9.0, -12.0, 5.0), 500.0)),
    shot("eyes", 3.3, ((X - 1.15, 1.95, 1.50), (X - 1.05, 1.85, 1.50)), ((X, 0.0, 1.5), (X, 0.0, 1.5)), 12.0, ((X + 4.5, -9.0, 7.0), 17000.0), ((X - 2.6, 2.6, 2.3), 520.0), on="tractor", face=("henderson", 0.05)),
    shot("turn", 3.8, ((X - 2.4, 6.0, 12.0), (X - 2.2, 5.4, 11.4)), ((X - 0.9, -5.2, 0.0), (X - 0.9, -4.0, 0.0)), 33.0, ((X + 7.0, -34.0, 15.0), 52000.0), ((X - 9.0, 0.0, 6.0), 800.0)),
    shot("patch", 4.4, ((-27.9, 2.6, 0.50), (-26.6, 1.9, 1.05)), ((SPOT[0], -0.5, 0.55), (SPOT[0], -0.1, 0.05)), 30.0, ((-17.0, -13.0, 9.0), 42000.0), ((-30.0, 3.0, 4.0), 420.0)),
    shot("scream", 3.3, ((RIVAL[0] - 1.5, 22.1, 1.45), (RIVAL[0] - 1.2, 22.9, 1.50)), ((*RIVAL, 1.55), (*RIVAL, 1.55)), 16.0, ((RIVAL[0] + 6.0, 40.0, 11.0), 34000.0), ((RIVAL[0] - 3.0, 23.0, 2.6), 620.0), focus=(RIVAL[0], RIVAL[1] - 0.1, 1.6)),
    shot("ready", 1.3, ((SPOT[0] + 2.1, -1.55, 1.62), (SPOT[0] + 2.2, -1.45, 1.63)), ((SPOT[0] + 5.2, 0.0, 1.7), (SPOT[0] + 5.2, 0.0, 1.7)), 9.0, ((SPOT[0] + 12.0, 7.0, 8.0), 21000.0), ((SPOT[0] + 1.0, -2.6, 2.4), 420.0), face=("kicker", 0.03)),
    shot("kick", 1.9, ((SPOT[0] + 2.7, -4.7, 0.42), (SPOT[0] + 2.4, -4.5, 0.42)), ((SPOT[0] - 0.4, 0.2, 0.80), (SPOT[0] - 0.9, 0.2, 0.95)), 27.0, ((-37.0, 12.0, 11.0), 52000.0), ((-20.0, -8.0, 5.0), 900.0), focus=(SPOT[0], 0.0, 0.6)),
    shot("flight", 1.9, ((-58.4, 1.1, 1.55), (-58.3, 1.0, 1.55)), ((-54.9, 0.1, 3.7), (-54.9, 0.1, 4.0)), 54.0, ((-14.0, -9.0, 17.0), 90000.0), ((-64.0, 9.0, 4.0), 900.0), focus=(-54.9, 0.0, 4.0)),
    shot("joy", 3.8, ((SPOT[0] - 4.6, -1.7, 1.00), (SPOT[0] - 4.1, -1.5, 1.10)), ((SPOT[0] + 0.3, 0.1, 1.45), (SPOT[0] + 0.3, 0.1, 1.45)), 24.0, ((SPOT[0] + 13.0, 6.0, 11.0), 46000.0), ((SPOT[0] - 4.0, 4.0, 3.5), 2200.0), focus=(SPOT[0] + 0.2, 0.0, 1.6)),
    shot("furious", 4.0, ((RIVAL[0] + 1.25, 24.2, 1.60), (RIVAL[0] + 1.05, 24.7, 1.62)), ((*RIVAL, 1.6), (*RIVAL, 1.6)), 11.0, ((RIVAL[0] - 6.0, 39.0, 9.0), 26000.0), ((RIVAL[0] + 2.8, 24.4, 2.4), 560.0), face=("rival", 0.07)),
    shot("rule", 1.9, ((X - 0.9, -20.2, 0.40), (X - 0.7, -20.6, 0.42)), ((X, -29.0, 1.00), (X, -29.0, 1.02)), 24.0, ((X + 0.8, -43.0, 9.0), 60000.0), ((X - 8.0, -33.0, 5.0), 200.0)),
    shot("asked", 3.0, ((X - 3.0, -27.4, 1.15), (X - 2.7, -27.7, 1.20)), ((X, -31.2, 1.25), (X, -31.2, 1.28)), 21.0, ((X + 5.0, -39.0, 8.0), 24000.0), ((X - 3.4, -28.4, 2.6), 620.0), focus=(X, -31.42, 1.5)),
    shot("answer", 5.6, ((X - 0.62, -29.30, 1.46), (X - 0.52, -29.70, 1.47)), ((X, -31.40, 1.50), (X, -31.42, 1.51)), 9.5, ((X + 4.0, -41.0, 8.0), 21000.0), ((X - 2.4, -29.0, 2.2), 500.0), face=("henderson", 0.045)),
])
BLOCKERS, RUSHERS, SIDELINE, CHEERERS = range(4)
CROWD = [
    ("light", "block", [(LINE + 0.75, y) for y in (-6.4, -4.5, -3.0, -1.5, 0.0, 1.5, 3.0, 4.5)], (-1.0, 0.0)),
    ("dark", "block", [(LINE - 0.75, y) for y in (-5.3, -3.7, -2.2, -0.8, 0.8, 2.2, 3.7, 5.4)], (1.0, 0.0)),
    ("dark", None, [(RIVAL[0] + dx, 29.6 + dy) for dx, dy in ((-7.6, 0.2), (-5.5, -0.2), (-3.4, 0.1), (-1.5, 0.3), (1.2, -0.1), (3.1, 0.3), (5.2, 0.0), (7.4, 0.2))], (0.0, -1.0)),
    ("light", "cheer", [(SPOT[0] + x, y) for x, y in ((2.6, -1.9), (3.0, 1.7), (2.2, 3.4), (5.2, 0.1), (2.0, -3.9))], (-1.0, 0.0)),
]
ON_SET = {BLOCKERS: ("ready", "kick", "flight"), RUSHERS: ("ready", "kick", "flight"), SIDELINE: ("scream", "furious"), CHEERERS: ("joy",)}
DRIVE = {"along": (-19.0, -12.0), "eyes": (-12.5, -9.0), "turn": (-10.5, -2.6), "patch": (-6.2, 5.6)}      # the tractor along the field, from and to
AFTER = ("rule", "asked", "answer")                      # the tractor stands in untouched snow again
TINTS = {"clothes": (3.0, 2.35, 1.6, 0.0), "hair": (5.0, 5.0, 5.2), "brows": (1.6, 1.6, 1.6)}


def _wave(hz, s):
    return math.sin(2 * math.pi * hz * s)


class Film(prisoner.Film):
    shots, crowd, lane_to, drive = SHOTS, CROWD, 14.0, DRIVE

    @staticmethod
    def lane(y):
        V = CFG["veer"]
        return lerp(X, SPOT[0], ease(progress(y, V["from"], V["at"])) * (1.0 - ease(progress(y, V["until"], V["back"]))))

    def cast(self):
        half, bar = football.DIMENSIONS["ballLengthM"] / 2, football.crossbar_top(-1)
        man = prisoner.player("kicker", 1.83, "light", "player2")
        self.kicker, self.foot = man.fig, football.Kicker(None, SPOT, CFG["hit"], man=man)
        self.holder = prisoner.dress(football.holder(None, 1.88, SPOT, (*SPOT, 2 * half), (-1.0, 0.0), person="player3", outfit=football.WINTER), "light")
        self.held_at = self.holder.root.location.copy()
        self.ball = football.ball()
        self.flight = Flight((*SPOT, half), (bar[0], 0.35, bar[2] + CFG["overBarM"]), (0.0, 0.0, -CFG["gravityMs2"]), CFG["flightS"])
        self.rival = Figure("rival", 1.80, person="rival", tints=TINTS)
        self.faces.update(rival=self.rival, kicker=self.kicker)
        return [self.kicker, self.rival]

    def play(self, sid, s, k, t):
        if sid in self.drive:
            self.tractor_at(lerp(*self.drive[sid], k), t, True)
        else:
            self.tractor_at(-29.0 if sid == "rule" else -31.5, t, False, lit=sid == "rule", clean=-30.0 if sid in AFTER else self.lane_to)
        self.stand(t, lambda g: sid in ON_SET[g])
        self._driver_acts(sid, s)
        self._kicker_acts(sid, s, t)
        self._ball_flies(sid, t)
        self._rival_acts(sid, s)
        at = self.tractor.root.location
        return (at.x - X, at.y, 0.0) if sid == "eyes" else (0.0, 0.0, 0.0)

    def _driver_acts(self, sid, s):
        man, base = self.tractor.driver, prisoner.TRACTOR["driver"]["pose"]
        if sid == "eyes":                                # a look aside, and he makes up his mind
            aside = ease(progress(s, 0.7, 1.0)) * (1 - ease(progress(s, 1.75, 2.0)))
            man.pose({**base, "neck": (2, 0, 10 + 7 * aside)})
            man.person.express(gaze=0.9 * aside, frown=0.25 * (1 - aside), smile=0.75 * ease(progress(s, 2.05, 2.6)), blink=blink(s, 0.62, 1.95))
        elif sid == "asked":
            up = ease(progress(s, 1.35, 1.9))
            man.pose({**base, "neck": (16 - 20 * up, 0, 14 * up)})
            man.person.express(press=0.3, blink=blink(s, 1.45))
        elif sid == "answer":
            mouth = max(wide * math.sin(math.pi * progress(s, a, b)) for a, b, wide in CFG["answer"])
            shrug, smile = math.sin(math.pi * progress(s, 1.0, 2.1)), ease(progress(s, 3.45, 4.1))
            man.pose({**base, "neck": (-3 - 3 * shrug + 3 * smile, 5 * shrug, 9)})
            man.person.express(talk=mouth, smile=max(0.18, 0.95 * smile), blink=blink(s, 0.55, 2.2, 4.4), **{"raise": 0.55 * shrug})
        else:
            man.pose({**base, "neck": (4, 0, 0)})
            man.person.express(frown=0.2)
        self.tractor.hold_wheel()

    def _kicker_acts(self, sid, s, t):
        """He gathers himself, kicks on the film's clock, and jumps for joy."""
        kicking = sid in ("kick", "flight")
        self.holder.root.location = self.held_at if kicking or sid == "ready" else SET["away"]
        if kicking:
            self.foot.update(t)
            self.kicker.person.express(frown=0.6)
        elif sid == "ready":
            K, down = football.KICK, 1 - ease(progress(s, 0.45, 0.75))
            self.kicker.place((SPOT[0] + K["behindM"] + K["runUpM"], -K["sideM"], 0.0), facing_deg((-1.0, 0.0)))
            self.kicker.pose({**football.POSES["stance"], "neck": (2 + 12 * down, 0, 0)})
            self.kicker.plant()
            self.kicker.person.express(frown=0.7, press=0.5, blink=blink(s, 0.42))
        elif sid == "joy":
            H, up = CFG["hop"], ease(progress(s, 0.0, 0.3))
            hop = lambda late: abs(math.sin(math.pi * (H["hz"] * s + late)))
            bend = 1 - hop(0.0)
            self.kicker.place((SPOT[0] + 0.3, 0.0, 0.0), facing_deg((-1.0, -0.25)))
            self.kicker.pose(poses.mix(football.POSES["stance"], {**poses.CELEBRATE, "neck": (-8, 0, 0), **{f"knee_{q}": (22 * bend, 0, 0) for q in "lr"}, **{f"hip_{q}": (-14 * bend, 0, 0) for q in "lr"}}, up))
            self.kicker.plant(H["m"] * hop(0.0))
            self.kicker.person.express(smile=0.9, talk=0.45 + 0.2 * _wave(1.75, s), **{"raise": 0.6})
            for g, i, obj, *_ in self.men:
                if g == CHEERERS:
                    obj.location.z = H["m"] * hop(0.29 * (i + 1))
        else:
            self.kicker.place(SET["away"], 0.0)

    def _ball_flies(self, sid, t):
        """The snap, the hold on its end, then end over end over the bar."""
        (a, b), rest, hands = CFG["snap"], self.flight.start, (SPOT[0] - 0.05, 0.0, 0.42)
        tau = min(t - CFG["hit"], CFG["flightS"] + CFG["beyondS"])
        spin = 0.0
        if sid not in ("ready", "kick", "flight"):
            at, axis = SET["away"], (0.0, 0.0, 1.0)
        elif t < a:
            at, axis = (LINE, 0.0, 0.14), (1.0, 0.0, 0.0)
        elif t < b:
            q = progress(t, a, b)
            at, axis, spin = [lerp(p, r, q) for p, r in zip((LINE, 0.0, 0.35), hands)], (1.0, 0.0, 0.1), 30.0 * q
        elif tau < 0:
            q = ease(progress(t, b, b + CFG["putDownS"]))
            at, axis = [lerp(p, r, q) for p, r in zip(hands, rest)], (1.0 - q, 0.0, 0.1 + q)
        else:
            f, turned = self.flight, CFG["spinRadS"] * tau
            at = [p + v * tau + 0.5 * pull * tau * tau for p, v, pull in zip(f.start, f.v0, f.accel)]
            axis = (math.sin(turned), 0.0, math.cos(turned))
        football.point_ball(self.ball, at, axis, spin)

    def _rival_acts(self, sid, s):
        if sid not in ("scream", "furious"):
            self.rival.place(SET["away"], 0.0)
            return
        jab = _wave(1.35, s)
        if sid == "scream":                              # both arms thrown at the field
            shout, way = 0.55 + 0.45 * jab, (-0.15, -1.0)
            pose = {"shoulder_l": (-58 - 12 * jab, -34, 0), "shoulder_r": (-58 - 12 * jab, 34, 0), "elbow_l": (-32 + 14 * jab, 0, 0), "elbow_r": (-32 + 14 * jab, 0, 0),
                    "waist": (12 + 3 * jab, 0, 0), "neck": (-12 - 3 * jab, 0, 5 * _wave(0.35, s))}
        else:                                            # talking at somebody, a finger up, then shaking his head
            shout, way = 0.38 + 0.42 * _wave(2.3, s) + 0.2 * _wave(4.1, s), (0.30, -1.0)
            shake = 9 * _wave(1.6, s) * ease(progress(s, 1.7, 2.1)) * (1 - ease(progress(s, 3.0, 3.5)))
            pose = {"waist": (8, 0, 0), "neck": (-4 + 3 * jab, 0, -4 + shake), "shoulder_r": (-62 - 9 * jab, 16, 0), "elbow_r": (-46, 0, 0), "fingers_r": (55, 30, 0)}
        self.rival.place((*RIVAL, 0.0), facing_deg(way))
        self.rival.pose({**poses.STAND, **pose})
        self.rival.plant()
        self.rival.person.express(frown=1.0, talk=min(1.0, max(0.0, shout)), blink=blink(s, 1.2, 2.9))

    def targets(self):
        return [*super().targets(), (self.ball, ("location", "rotation_euler")), (self.holder.root, ("location",))]


def build(timing):
    prisoner.bake(Film(), timing)
