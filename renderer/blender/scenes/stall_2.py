"""stall_2 (prototype): the stall itself: the counts, the boos, the referee with nothing to call, the scores, and the last minute, when the
champions hold the ball too. On stall.py's set. stall_3 is the rest of STORY."""
import math

from lib import poses
from lib.film import bake, blink, on_clock, shot
from lib.motion import Flight, ease, facing_deg, lerp
from lib.person import fabric
from lib.timing import progress
from lib import draw, mesh
from lib.figure import Figure
from scenes import stall
from scenes.stall import CFG as SET, MAN
from sports import basketball
from sports.basketball import POSES, basket_center, stand

CFG = {
    "floorside": (7.62, 3.4),                            # where the bad pass crosses the sideline
    "foust": {"from": (1.7, 6.2), "to": (0.62, 10.9), "giant": (0.10, 11.75)},       # his way to the basket, and where the giant waits
    "gravity": (0.0, 0.0, -9.81), "slow": 0.42,          # the last shot, slower than life
    "desk": {"at": (-140.0, 140.0), "size": (1.7, 0.85, 0.05), "highM": 0.76, "wood": (0.16, 0.085, 0.045), "paper": (0.80, 0.77, 0.68)},
    "pins": {"count": 7, "gapM": 0.34, "behindM": 2.3, "shelfM": 1.12, "profile": [(0.0, 0.026), (0.02, 0.029), (0.115, 0.0605), (0.18, 0.045), (0.25, 0.0225), (0.29, 0.0235), (0.345, 0.032), (0.375, 0.022), (0.381, 0.0)], "color": (0.78, 0.75, 0.68), "ring": (0.40, 0.04, 0.03)},
    "timer": {"at": (0.0, 13.25, 4.50), "size": (0.95, 0.2, 0.72), "highM": 0.44, "color": (0.010, 0.010, 0.012), "bulb": {"color": (1.0, 0.045, 0.02), "strength": 1.5, "alpha": 1.0}},
}
WAIT = (((-4.6, -5.6, 1.15), (-4.5, -5.4, 1.15)), ((0.4, 3.6, 1.15), (0.4, 3.6, 1.15)), 27.0)      # the same picture, three times over
WAIT_LIGHT = (((5.0, 15.0, 10.0), 14000.0), ((-5.0, -3.0, 3.4), 420.0))
TIMER, (DX, DY) = CFG["timer"]["at"], CFG["desk"]["at"]
STORY = [
    shot("waits", 1.95, *WAIT, *WAIT_LIGHT, focus=(0.0, 0.0, 1.2)), shot("one minute", 1.3, *WAIT, *WAIT_LIGHT, focus=(0.0, 0.0, 1.2)),
    shot("two minutes", 1.4, *WAIT, *WAIT_LIGHT, focus=(0.0, 0.0, 1.2)), shot("three", 1.0, *WAIT, *WAIT_LIGHT, focus=(0.0, 0.0, 1.2)),
    shot("boo", 2.75, ((-1.9, -0.95, 1.42), (-1.75, -1.05, 1.42)), ((11.8, 2.2, 3.0), (11.8, 2.0, 3.0)), 25.0, ((22.0, 4.0, 13.0), 16000.0), ((2.0, -6.0, 6.0), 900.0), focus=(12.5, 2.0, 2.8)),
    shot("stomp", 1.85, ((0.95, 2.4, 0.16), (0.85, 2.2, 0.17)), ((-0.1, 0.0, 0.42), (-0.1, 0.0, 0.44)), 30.0, ((-2.0, -9.0, 6.0), 6500.0), ((2.6, 3.2, 1.8), 300.0), focus=(0.0, 0.0, 0.2)),
    shot("yells", 2.4, ((-1.75, 0.15, 1.52), (-1.65, 0.0, 1.54)), ((-2.6, -1.75, 1.6), (-2.6, -1.75, 1.6)), 15.0, ((-6.0, -8.0, 6.0), 6500.0), ((-0.4, 0.4, 2.6), 240.0), face=("referee", 0.07)),
    shot("nothing", 4.55, ((2.3, 3.4, 1.30), (1.9, 3.0, 1.35)), ((-0.70, -0.6, 1.42), (-0.60, -0.6, 1.46)), 25.0, ((-4.5, -8.0, 8.0), 9000.0), ((4.0, 3.0, 3.0), 330.0), focus=(-0.4, -0.4, 1.7)),
    shot("8-7", 3.4, ((-2.6, -12.0, 4.6), (-2.2, -12.4, 4.7)), ((0.1, -17.6, 6.4), (0.1, -17.6, 6.4)), 29.0, ((7.0, -12.0, 11.0), 1200.0), ((-4.0, -11.0, 6.0), 380.0)),
    shot("13-11", 3.0, ((1.0, -12.6, 6.2), (0.8, -13.2, 6.3)), ((0.0, -17.6, 6.35), (-0.1, -17.6, 6.35)), 32.0, ((-7.0, -12.0, 11.0), 1200.0), ((4.0, -11.0, 7.0), 380.0)),
    shot("scores", 2.7, ((1.5, 10.6, 1.25), (1.35, 10.75, 1.35)), ((0.0, 12.2, 2.75), (0.0, 12.4, 2.65)), 35.0, ((-3.0, 17.5, 7.5), 7000.0), ((3.4, 9.5, 3.4), 420.0), focus=(0.0, 12.5, 2.8)),
    shot("last minute", 4.4, ((0.5, -9.4, 4.3), (0.3, -10.4, 4.6)), ((0.0, -17.6, 6.1), (0.0, -17.6, 6.3)), 34.0, ((6.0, -13.0, 12.0), 2400.0), ((-3.0, -9.0, 5.0), 480.0), focus=(0.0, -17.4, 6.4)),
    shot("they hold", 3.4, ((-1.25, 5.6, 0.62), (-0.95, 4.7, 0.66)), ((0.0, 0.0, 1.02), (0.0, 0.0, 1.05)), 27.0, ((3.0, -9.0, 9.0), 9100.0), ((-3.6, 5.0, 3.2), 420.0), focus=(0.0, 0.0, 1.2)),
    shot("nine", 1.9, ((0.35, -14.0, 7.0), (0.25, -14.5, 7.03)), ((0.0, -17.6, 7.06), (0.0, -17.6, 7.06)), 19.0, ((-7.0, -12.0, 11.0), 900.0), ((4.0, -11.0, 7.0), 380.0)),
    shot("pass", 1.75, ((2.3, 1.1, 0.95), (2.6, 1.3, 0.95)), ((0.2, 3.9, 1.20), (2.4, 4.0, 1.10)), 43.0, ((-3.0, 13.0, 8.0), 9000.0), ((4.0, -1.0, 3.2), 520.0), focus=(1.2, 3.8, 1.2)),
    shot("out", 1.5, ((8.9, 1.9, 0.13), (9.05, 2.0, 0.13)), ((7.4, 3.6, 0.28), (7.9, 3.6, 0.30)), 36.0, ((2.0, 12.0, 7.0), 9000.0), ((10.5, 0.5, 2.0), 260.0), focus=(7.62, 3.5, 0.15)),
    # ---- stall_3 from here ----
    shot("throw in", 2.4, ((9.7, 4.5, 1.75), (9.5, 4.7, 1.75)), ((5.0, 5.9, 1.42), (4.4, 6.0, 1.40)), 32.0, ((-2.0, 13.0, 8.0), 9000.0), ((10.0, 4.0, 3.2), 420.0), focus=(4.5, 6.0, 1.5)),
    shot("straight", 2.35, ((0.15, 13.6, 1.35), (0.15, 13.9, 1.25)), ((1.0, 7.5, 1.45), (0.4, 10.0, 1.6)), 31.0, ((3.0, -1.0, 8.0), 9000.0), ((-2.6, 13.0, 3.0), 420.0), focus=(0.8, 9.0, 1.5)),
    shot("hook", 3.4, ((3.1, 9.0, 0.45), (2.95, 9.2, 0.55)), ((0.25, 11.6, 2.25), (0.15, 11.9, 2.55)), 38.0, ((-3.5, 16.5, 8.5), 9000.0), ((4.6, 8.2, 3.2), 560.0), focus=(0.3, 11.4, 2.4)),
    shot("drops", 1.8, ((0.55, 11.2, 2.45), (0.50, 11.3, 2.50)), ((0.0, 12.75, 3.05), (0.0, 12.75, 2.95)), 32.0, ((-2.0, 18.0, 7.5), 6500.0), ((2.2, 9.8, 4.2), 260.0), focus=(0.0, 12.7, 3.05)),
    shot("19-18", 2.9, ((0.2, -11.0, 4.2), (0.1, -11.9, 4.6)), ((0.0, -17.6, 6.35), (0.0, -17.6, 6.38)), 27.0, ((-7.0, -12.0, 11.0), 1200.0), ((4.0, -11.0, 7.0), 380.0)),
    shot("silence", 2.7, ((1.0, 8.4, 1.62), (0.85, 8.8, 1.64)), ((0.0, 11.6, 1.75), (0.0, 11.6, 1.75)), 11.0, ((-2.5, 16.5, 6.5), 5000.0), ((3.0, 9.0, 2.8), 200.0), face=("giant", 0.02)),
    shot("loser", 5.0, ((-7.25, 0.9, 1.55), (-7.45, 0.6, 1.55)), ((-8.9, -1.6, 1.6), (-8.9, -1.6, 1.6)), 13.5, ((-13.0, -6.0, 5.5), 3400.0), ((-6.4, -0.2, 2.6), 170.0), face=("loser", 0.04)),
    shot("counts", 5.2, ((DX + 0.85, DY + 2.05, 1.42), (DX + 0.62, DY + 1.75, 1.38)), ((DX, DY - 0.1, 1.12), (DX, DY - 0.1, 1.13)), 24.0, ((DX - 2.6, DY - 3.4, 2.9), 1100.0), ((DX + 0.95, DY + 1.05, 1.35), 330.0), focus=(DX, DY - 0.12, 1.22)),
    shot("twenty-four", 3.6, ((0.55, 10.2, 4.30), (0.40, 10.7, 4.40)), (TIMER, TIMER), 27.0, ((-3.0, 17.0, 8.5), 2600.0), ((3.0, 9.7, 5.6), 160.0)),
    shot("buzzer", 3.9, ((1.9, 8.2, 1.5), (1.7, 8.6, 1.6)), ((0.0, 14.4, 4.0), (0.0, 14.4, 4.05)), 30.0, ((-5.0, 19.0, 9.0), 9000.0), ((4.0, 7.0, 3.0), 420.0), focus=(0.0, 13.5, 3.8)),
    shot("still", 5.2, ((1.05, 5.0, 0.66), (1.9, 8.6, 1.05)), ((0.0, 0.0, 1.06), (0.0, 0.0, 1.10)), 27.0, ((-3.0, -9.0, 9.0), 9100.0), ((3.6, 5.0, 3.2), 340.0), focus=(0.0, 0.0, 1.2)),
]
LAST_PLAY = 16                                           # the throw-in: from here on it is stall_3's
SHOTS = on_clock(STORY[:LAST_PLAY])
HOOK = {"shoulder_r": (-168, 24, 0), "elbow_r": (-14, 0, 0), "wrist_r": (28, 0, 0), "shoulder_l": (-58, -46, 0), "elbow_l": (-62, 0, 0), "hip_r": (-62, 0, 0), "knee_r": (92, 0, 0), "ankle_r": (22, 0, 0), "ankle_l": (34, 0, 0), "waist": (-4, 0, -10), "neck": (-22, 0, 0)}
WALL = {"shoulder_l": (-172, -10, 0), "shoulder_r": (-172, 10, 0), "elbow_l": (-8, 0, 0), "elbow_r": (-8, 0, 0), "ankle_l": (28, 0, 0), "ankle_r": (28, 0, 0), "neck": (-26, 0, 0)}
SCORES = {"waits": ("5", "4", "7:42"), "one minute": ("5", "4", "7:42"), "8-7": ("8", "7", "0:00"), "13-11": ("11", "13", "0:00"), "nine": ("17", "18", "0:09"), "straight": ("17", "18", "0:08"), "19-18": ("19", "18", "0:00"), "still": ("5", "4", "7:40")}


class Timer:
    """The shot clock: a dark box with red numerals."""
    COUNT = ("24", "23", "3", "2", "1", "0")

    def __init__(self):
        T = CFG["timer"]
        self.case = mesh.box("timer", (0.0, 0.0, 0.0), T["size"], fabric("timer case", T["color"], 0.0))
        red = draw.glow("timer bulb", T["bulb"]); self.lit = {}
        for n in self.COUNT:
            obj = draw.text(f"timer {n}", n, T["highM"], (0.0, -T["size"][1] / 2 - 0.012, 0.0), red); obj.parent = self.case; self.lit[n] = obj

    def show(self, n):
        """Light the count n; None: it is not there yet (the hall is of 1950)."""
        self.case.location = CFG["timer"]["at"] if n else SET["away"]
        for k, obj in self.lit.items():
            obj.scale = [1.0 if k == n else 0.0001] * 3

    def targets(self):
        return [(self.case, ("location",)), *[(o, ("scale",)) for o in self.lit.values()]]


class Film(stall.Film):
    shots = SHOTS

    def cast(self):
        cast = super().cast()
        self.timer = Timer()
        self.owner = self._office()
        return [*cast, self.owner]

    def _office(self):
        """The bowling alley's owner at his desk, pins on the shelf behind him."""
        D, P = CFG["desk"], CFG["pins"]; (w, d, th) = D["size"]
        wood = fabric("desk wood", D["wood"], 0.001)
        mesh.box("desk", (DX, DY + 0.35, D["highM"]), D["size"], wood); mesh.box("desk front", (DX, DY + 0.35 + d / 2 - 0.03, D["highM"] / 2), (w - 0.1, 0.03, D["highM"]), wood)
        page = fabric("page", D["paper"], 0.0); ink = fabric("page ink", (0.07, 0.07, 0.08))
        for i, (px, py, a) in enumerate(((0.02, 0.30, 4.0), (0.42, 0.42, -14.0), (-0.40, 0.40, 11.0))):
            sheet = mesh.box(f"page {i}", (0.0, 0.0, 0.0), (0.216, 0.28, 0.001), page)
            sheet.location, sheet.rotation_euler = (DX + px, DY + py, D["highM"] + th / 2 + 0.001 + 0.001 * i), (0.0, 0.0, math.radians(a))
            for j in range(12):
                row = mesh.box(f"row {i} {j}", ((-0.02 if j % 3 else 0.0), 0.115 - 0.02 * j, 0.0012), (0.13 if j % 3 else 0.17, 0.0035, 0.0004), ink); row.parent = sheet
        mesh.box("shelf", (DX, DY - P["behindM"], P["shelfM"] - 0.02), (3.4, 0.3, 0.04), wood); mesh.box("back wall", (DX, DY - P["behindM"] - 0.3, 1.6), (9.0, 0.05, 3.4), fabric("wall", (0.055, 0.075, 0.068), 0.004))
        white, red = fabric("pin", P["color"], 0.0), fabric("pin ring", P["ring"], 0.0)
        for i in range(P["count"]):
            x = DX + (i - (P["count"] - 1) / 2) * P["gapM"]
            pin = mesh.lathe(f"pin {i}", P["profile"], 32, white); pin.location = (x, DY - P["behindM"], P["shelfM"])
            for z in (0.262, 0.278):
                ring = mesh.lathe(f"pin ring {i} {z}", [(0.0, 0.0245), (0.007, 0.0245)], 32, red); ring.location = (x, DY - P["behindM"], P["shelfM"] + z)
        self.pencil = mesh.lathe("pencil", [(0.0, 0.0), (0.02, 0.0037), (0.17, 0.0037), (0.17, 0.0)], 8, fabric("pencil", (0.62, 0.34, 0.04), 0.0))
        return Figure("alley", SET["heights"]["alley"], person="alley", tints={"clothes": (1.7, 1.4, 1.05, 0.25), "hat": (0.75, 0.6, 0.45), "hair": (2.4, 2.4, 2.4)})

    def play(self, sid, s, k, t):
        self.pencil.location = SET["away"]; self.timer.show(None)
        on = super().play(sid, s, k, t)
        if sid in SCORES:
            self.board.show(*SCORES[sid])
        return on

    def __getattr__(self, name):
        """Shots named by a score or a count have methods named in words."""
        words = {"do_8-7": "do_board", "do_13-11": "do_board", "do_19-18": "do_board", "do_nine": "do_board", "do_twenty-four": "do_twenty_four"}
        if name in words:
            return getattr(self, words[name])
        raise AttributeError(name)

    def do_board(self, s, k):
        """Only the scoreboard."""

    # ---- the stall ----
    def wait(self, s, hows, shift, turned):
        self.hip(self.center, MAN, (0.0, 1.0), s); self.tableau(s, hows, shift, turned); self.referee_waits(s, (-3.0, 1.6))
        for fig in (self.road[0], self.road[1]):         # they would stand in front of the camera
            fig.place(SET["away"], 0.0)

    def do_waits(self, s, k):
        self.wait(s, stall.Film.HOWS, lambda i: (0.0, 0.0), lambda i: 0.0)

    def do_one_minute(self, s, k):
        self.wait(s, ("akimbo", "ready", "loose", "ready", "loose", "loose", "loose", "loose", "loose"), lambda i: (0.5 * math.sin(5.0 * i), 0.4 * math.cos(3.0 * i)), lambda i: 0.0)

    def do_two_minutes(self, s, k):
        self.wait(s, ("akimbo", "loose", "arms", "akimbo", "loose", "loose", "loose", "arms", "loose"), lambda i: (0.9 * math.cos(4.0 * i), 0.7 * math.sin(2.0 * i + 1)), lambda i: 60 * math.sin(7.0 * i))

    def do_three(self, s, k):
        self.wait(s, ("arms", "akimbo", "akimbo", "loose", "arms", "loose", "loose", "akimbo", "arms"), lambda i: (1.3 * math.sin(3.0 * i + 2), 0.9 * math.cos(5.0 * i)), lambda i: 150 * math.sin(4.0 * i + 1))

    def do_boo(self, s, k):
        self.hip(self.center, MAN, (0.0, 1.0), s)
        for i, crowd in enumerate(self.crowds):
            crowd.location.z = 0.06 * abs(math.sin(8.4 * s + i))

    def do_stomp(self, s, k):
        self.hip(self.center, MAN, (0.0, 1.0), s)
        self.center.root.location.z += 0.0035 * abs(math.sin(4.2 * math.pi * s)) * math.sin(60 * s)      # the floor shakes

    def do_yells(self, s, k):
        ref = self.referee
        loud = sum(math.sin(math.pi * progress(s, a, b)) for a, b in ((0.25, 0.55), (0.60, 0.95), (1.30, 1.62), (1.66, 2.15)))
        ref.place((-2.6, -1.75, 0.0), facing_deg((0.62, 1.0)))
        ref.pose({**poses.STAND, "waist": (10 + 5 * loud, 0, 0), "neck": (-8 + 5 * loud, 0, 0), "shoulder_r": (-70 - 8 * loud, 18, 0), "elbow_r": (-28 - 14 * loud, 0, 0), "fingers_r": (62, 36, 0)}); ref.plant()
        ref.person.express(talk=min(1.0, loud), frown=0.95, blink=blink(s, 1.1), **{"raise": 0.3 * loud})

    def do_nothing(self, s, k):
        """He looks at the man, opens his arms, and lets them fall."""
        self.hip(self.center, MAN, (0.35, 1.0), s, head=-14 + 10 * math.sin(0.7 * s)); self.center.person.express(blink=blink(s, 0.9, 2.8), smile=0.35 * ease(progress(s, 2.9, 3.6)))
        ref, up = self.referee, ease(progress(s, 0.6, 1.1)) - ease(progress(s, 2.2, 2.6))
        ref.place((-1.30, -0.35, 0.0), facing_deg((0.95, 0.75)))
        ref.pose(poses.onto({**poses.STAND, "neck": (-12, 0, 10 * math.sin(1.6 * s))}, {"shoulder_l": (-28, -34, 0), "shoulder_r": (-28, 34, 0), "elbow_l": (-62, 0, 0), "elbow_r": (-62, 0, 0), "neck": (-6, 0, 0)}, up)); ref.plant()
        ref.person.express(frown=0.7 - 0.4 * up, press=0.5, blink=blink(s, 0.5, 2.1, 3.6), **{"raise": 0.6 * up})

    def do_scores(self, s, k):
        """One of the giant's twelve: he lays it in over a man."""
        g, foe = self.giant, self.road[1]; tau = 0.8 * (s - 1.0)
        up = ease(progress(tau, -0.5, -0.05))
        stand(g, (0.42, 11.55), (-0.25, 1.0), poses.mix(POSES["load"], HOOK, up), 0.42 * math.sin(math.pi * progress(tau, -0.35, 0.5)))
        stand(foe, (-0.55, 11.9), (0.6, -1.0), poses.mix(POSES["guard"], POSES["contest"], ease(progress(tau, -0.3, 0.1))), 0.26 * math.sin(math.pi * progress(tau, -0.2, 0.5)))
        self.shot_from(g, (0.42, 11.55), (-0.25, 1.0), tau, 0.42 * math.sin(math.pi * progress(0.0, -0.35, 0.5)), 0.42)

    def shot_from(self, fig, at, way, tau, lift, seconds):
        """The ball in a hooking right hand until tau 0, then in the air for so many seconds, then through the net."""
        now = self._palm(fig)
        if tau >= 0:
            pose, root, turn = dict(fig._last), fig.root.location.copy(), fig.root.rotation_euler.copy()
            stand(fig, at, way, HOOK, lift); start = self._palm(fig)
            for bone, q in pose.items():                 # back to how he is now
                fig.root.pose.bones[bone].rotation_quaternion = q
            fig._last, fig.root.location, fig.root.rotation_euler = pose, root, turn
            now = Flight(start, basket_center(1), CFG["gravity"], seconds).at(tau) if tau < seconds else basketball.through_net(1, tau - seconds)
            basketball.swing(self.nets[1], tau - seconds if tau > seconds else None)
        self.ball.location = now; self.ball.rotation_euler = (-7 * tau, 2 * tau, 0.4)

    @staticmethod
    def _palm(fig):
        wrist, elbow = fig.position("wrist_r"), fig.position("elbow_r"); n = math.dist(wrist, elbow)
        return [w + 0.20 * (w - e) / n for w, e in zip(wrist, elbow)]

    # ---- the last minute ----
    def do_last_minute(self, s, k):
        self.board.show("17", "18", ("0:31", "0:30", "0:29", "0:29")[min(3, int(s * 0.95))])
        h = self.home[1]; self.hip(h, (0.0, -10.9), (0.1, -1.0), s)

    def do_they_hold(self, s, k):
        self.hip(self.home[1], MAN, (-0.05, 1.0), s, head=-8 * math.sin(0.8 * s)); self.home[1].person.express(blink=blink(s, 1.0, 2.6), press=0.4, frown=0.4)
        self.referee_waits(s, (3.2, -3.4)); self.board.show("17", "18", "0:29")

    def do_pass(self, s, k):
        h, foe = self.home[1], self.road[0]; go = 0.42
        out = ease(progress(s, 0.18, go))
        h.place((-0.9, 3.6, 0.0), facing_deg((1.0, 0.05))); h.pose(poses.mix({**POSES["hold"], "waist": (6, 0, 0)}, {**POSES["hold"], "shoulder_l": (-86, 0, 0), "shoulder_r": (-86, 0, 0), "elbow_l": (-6, 0, 0), "elbow_r": (-6, 0, 0), "waist": (14, 0, 0)}, out)); h.plant()
        h.person.express(frown=0.6, **{"raise": 0.9 * ease(progress(s, 0.8, 1.1)), "talk": 0.6 * ease(progress(s, 0.8, 1.1))})
        reach = ease(progress(s, 0.35, 0.75))
        foe.place((2.0 + 0.35 * reach, 4.75 - 0.45 * reach, 0.0), facing_deg((-0.7, -0.7))); foe.pose(poses.mix(POSES["guard"], {**POSES["guard"], "shoulder_r": (-92, -6, 0), "elbow_r": (-8, 0, 0), "waist": (24, 0, 0)}, reach)); foe.plant()
        held = basketball.in_hands(h)
        if s > go:
            u = s - go; self.ball.location = (held[0] + 5.2 * u, held[1] + 0.25 * u, held[2] + 0.9 * u - 4.9 * u * u * 0.55)
        else:
            self.ball.location = held
        self.ball.rotation_euler = (6 * s, 11 * s, 0.0)
        self.idle(self.home[2], (4.9, 5.4), (-1.0, -0.4), s, "ready", 2)

    def do_out(self, s, k):
        """It bounces over the line, just past a hand."""
        x0, y0 = CFG["floorside"]; r = basketball.DIMENSIONS["ballDiameterM"] / 2; u = s - 0.55
        hop = 0.62 * abs(math.sin(math.pi * (u / 0.62))) * math.exp(-0.7 * abs(u))
        self.ball.location = (x0 + 1.75 * u, y0 + 0.12 * u, r + hop); self.ball.rotation_euler = (0.0, 8.5 * u, 0.3)
        h = self.home[2]; run = 2.6 * min(s, 0.9)
        h.place((3.9 + run, 4.1, 0.0), facing_deg((1.0, -0.12))); h.pose(poses.onto(poses.mix(poses.STAND, poses.sprint(run / 2.2), 0.8), {"shoulder_r": (-88, 0, 0), "elbow_r": (-6, 0, 0), "waist": (34, 0, 0)}, ease(progress(s, 0.2, 0.8)))); h.plant()

    # ---- the last shot ----
    def do_throw_in(self, s, k):
        a, c = self.road[0], self.center; go = 0.75; out = ease(progress(s, 0.45, go))
        a.place((8.05, 5.9, 0.0), facing_deg((-1.0, 0.05))); a.pose(poses.mix({**POSES["hold"], "waist": (4, 0, 0)}, {**POSES["hold"], "shoulder_l": (-88, 0, 0), "shoulder_r": (-88, 0, 0), "elbow_l": (-8, 0, 0), "elbow_r": (-8, 0, 0), "waist": (14, 0, 0)}, out)); a.plant()
        gone = 1.6 * s; caught = ease(progress(s, 1.05, 1.35))
        c.place((3.9 - 0.45 * gone, 5.6 + 0.35 * gone, 0.0), facing_deg((1.0 - 1.9 * caught, 0.1 + 0.9 * caught)))
        c.pose(poses.onto(poses.mix(poses.STAND, poses.sprint(gone / 2.4), 0.45), {**{j: v for j, v in POSES["hold"].items() if j.split("_")[0] in ("shoulder", "elbow", "fingers")}, "shoulder_l": (-66, 0, 0), "shoulder_r": (-66, 0, 0), "elbow_l": (-40, 0, 0), "elbow_r": (-40, 0, 0)}, 1.0)); c.plant()
        c.person.express(frown=0.7, press=0.4)
        held, got = basketball.in_hands(a), basketball.in_hands(c)
        u = progress(s, go, 1.15)
        self.ball.location = [lerp(p, q, u) + (0.16 * math.sin(math.pi * u) if i == 2 else 0.0) for i, (p, q) in enumerate(zip(held, got))]; self.ball.rotation_euler = (5 * s, 7 * s, 0.0)
        self.idle(self.home[1], (6.6, 7.4), (0.8, -0.8), s, "ready", 1); self.idle(self.home[2], (3.0, 7.4), (0.6, -1.0), s, "ready", 2)

    def do_straight(self, s, k):
        c, F = self.center, CFG["foust"]; go = ease(progress(s, 0.0, 2.35)) * 0.5 + 0.5 * progress(s, 0.0, 2.35)
        x, y = (lerp(a, b, go) for a, b in zip(F["from"], (0.75, 9.9))); run = math.dist(F["from"], (x, y))
        c.place((x, y, 0.0), facing_deg((-0.22, 1.0)))
        bounce = abs(math.sin(math.pi * 1.55 * s + 0.4))
        c.pose(poses.onto(poses.mix(POSES["dribble"], poses.sprint(run / 2.4), 0.55), {"shoulder_r": (-26 - 8 * bounce, 14, 0), "elbow_r": (-58 + 26 * bounce, 0, 0), "waist": (20, 0, 0), "neck": (-18, 0, 0)}, 1.0)); c.plant()
        c.person.express(frown=0.85, press=0.5)
        w = c.position("wrist_r"); r = basketball.DIMENSIONS["ballDiameterM"] / 2
        self.ball.location = (w[0] - 0.02, w[1] + 0.12, lerp(r, w[2] - 0.16, 1 - bounce ** 1.6) if bounce < 1 else r); self.ball.rotation_euler = (-9 * s, 0.0, 0.0)
        g = self.giant; g.place((-0.30, 11.75, 0.0), facing_deg((0.35, -1.0))); g.pose({**POSES["guard"], "waist": (10, 0, 0)}); g.plant()
        for fig, at, i in ((self.home[1], (-2.7, 9.6), 1), (self.home[3], (3.1, 10.2), 3), (self.road[2], (-4.6, 6.8), 2)):
            self.idle(fig, at, (x - at[0], y - at[1]), s, "ready", i)

    def do_hook(self, s, k):
        """A running hook over the giant's arms; his fingers graze it."""
        F = CFG["foust"]; tau = CFG["slow"] * (s - 1.35)
        c, g, at, way = self.center, self.giant, F["to"], (-0.35, 1.0)
        stand(c, at, way, poses.mix(POSES["load"], HOOK, ease(progress(tau, -0.46, -0.06))), 0.50 * math.sin(math.pi * progress(tau, -0.34, 0.50)))
        c.person.express(frown=0.6, talk=0.3)
        stand(g, F["giant"], (0.42, -1.0), poses.mix(POSES["guard"], WALL, ease(progress(tau, -0.40, -0.02))), 0.46 * math.sin(math.pi * progress(tau, -0.26, 0.58)))
        g.person.express(frown=0.9, talk=0.5)
        self.shot_from(c, at, way, tau, 0.50 * math.sin(math.pi * progress(0.0, -0.34, 0.50)), 0.78)
        for fig, spot, i in ((self.home[3], (-3.2, 12.4), 3), (self.road[3], (-4.2, 10.4), 2)):
            self.idle(fig, spot, (1.0, -0.2), s, "ready", i)

    def do_drops(self, s, k):
        """On the ring, over it, and in."""
        x, y, z = basket_center(1); r = basketball.DIMENSIONS["ballDiameterM"] / 2; since = s - 1.05
        if since < 0:
            a = math.radians(-70 + 250 * ease(progress(s, 0.0, 1.0))); out = 0.20 * (1 - ease(progress(s, 0.55, 1.05)))
            self.ball.location = (x + out * math.cos(a), y + out * math.sin(a), z + r * 0.82 + 0.13 * abs(math.sin(math.pi * progress(s, 0.0, 0.5))) - 0.10 * ease(progress(s, 0.8, 1.05)))
        else:
            self.ball.location = basketball.through_net(1, 0.75 * since)
        self.ball.rotation_euler = (3.5 * s, 2.0 * s, 0.0)
        basketball.swing(self.nets[1], 0.75 * since if since > 0 else None)

    def do_silence(self, s, k):
        g = self.giant; g.place((0.0, 11.6, 0.0), facing_deg((0.3, -1.0)))
        down = ease(progress(s, 0.8, 1.6))
        g.pose({**poses.STAND, "neck": (-8 + 30 * down, 0, -10 + 6 * down), "waist": (3 + 5 * down, 0, 0)}); g.plant()
        g.person.express(blink=blink(s, 0.6, 1.9), press=0.6 * down, talk=0.25 * (1 - down), **{"raise": 0.6 * (1 - down)})

    def do_loser(self, s, k):
        m = self.loser; shake = math.sin(2 * math.pi * 0.62 * (s - 0.5)) * math.sin(math.pi * progress(s, 0.5, 2.6))
        m.place((-8.9, -1.6, 0.0), facing_deg((1.0, 0.75))); m.pose({**poses.STAND, "neck": (5 + 10 * ease(progress(s, 3.6, 4.4)), 0, 15 * shake)}); m.plant()
        words = 0.55 * abs(math.sin(9.1 * s)) * (0.55 + 0.45 * math.sin(3.3 * s + 1)) * (1.0 if 1.5 < s < 4.3 else 0.0)
        m.person.express(frown=0.85, press=0.5 * (words == 0), talk=words, blink=blink(s, 0.4, 2.2, 3.9))

    # ---- four years later ----
    def do_counts(self, s, k):
        m, D = self.owner, CFG["desk"]; look = ease(progress(s, 3.2, 3.7))
        m.place((DX, DY - 0.32, 0.0), facing_deg((0.0, 1.0)))
        m.pose({**poses.STAND, "hip_l": (-86, -8, 0), "hip_r": (-86, 8, 0), "knee_l": (88, 0, 0), "knee_r": (88, 0, 0), "waist": (17, 0, 0), "neck": (24 - 21 * look, 0, -4 + 8 * look), "fingers_r": (48, 34, 0), "fingers_l": (14, 10, 0)})
        m.plant(0.02); top = D["highM"] + D["size"][2] / 2
        writes = 1 - look; dx, dy = 0.045 * math.sin(2.1 * s) + 0.006 * math.sin(23 * s) * writes, 0.007 * math.sin(29 * s) * writes
        m.reach("_r", (DX + 0.10 + dx, DY + 0.18 + dy, top + 0.052), (1.0, -0.3, 0.1)); m.reach("_l", (DX - 0.22, DY + 0.20, top + 0.034), (-1.0, -0.3, 0.1))
        tip = m.fingertip("_r"); self.pencil.location = (tip[0] + 0.004, tip[1] + 0.012, top + 0.003); self.pencil.rotation_euler = (math.radians(38), math.radians(-24), 0.0)
        m.person.express(frown=0.35 * writes, press=0.3 * writes, blink=blink(s, 1.0, 3.1, 4.6), smile=0.6 * ease(progress(s, 3.8, 4.6)), gaze=0.0, **{"raise": 0.55 * look})

    def do_twenty_four(self, s, k):
        self.timer.show("24" if s < 3.0 else "23")

    def do_buzzer(self, s, k):
        """A shot in the air as it runs out."""
        self.timer.show(("3", "2", "1", "0")[min(3, int(s / 0.85))])
        u = s - 1.35; x, y, z = basket_center(1)
        shooter = self.road[1]
        held = basketball.jump_shot(shooter, (0.9, 9.4), (-0.25, 1.0), u, 0.42); start = held
        if u > 0:
            start = basketball.jump_shot(shooter, (0.9, 9.4), (-0.25, 1.0), 0.0, 0.42); basketball.jump_shot(shooter, (0.9, 9.4), (-0.25, 1.0), u, 0.42)
        self.ball.location = start if u <= 0 else Flight(start, (x, y, z), CFG["gravity"], 1.15).at(u) if u < 1.15 else basketball.through_net(1, u - 1.15)
        self.ball.rotation_euler = (-8 * s, 0.0, 0.0); basketball.swing(self.nets[1], u - 1.15 if u > 1.15 else None)

    def do_still(self, s, k):
        """The hall goes dark, lamp by lamp, until only his is left."""
        self.hip(self.center, MAN, (0.05, 1.0), s, head=5 * math.sin(0.6 * s)); self.center.person.express(blink=blink(s, 1.3, 3.4))
        for i, lamp in enumerate(self.lamps):
            lamp.data.energy *= 1 - ease(progress(s, 1.0 + 0.42 * i, 1.12 + 0.42 * i)) * (1.0 if i not in (2, 3) else 0.55)

    def targets(self):
        return [*super().targets(), *self.timer.targets(), (self.pencil, ("location", "rotation_euler"))]


def build(timing):
    bake(Film(), timing)
