"""prisoner_3 (prototype): the snow game's pick-ups: the pictures of the cold open, the kick over the bar in slow motion, and
the faces again with lamps along the wall behind them. A shot named as in the first two halves takes that shot's place."""
import math
import random

from lib import draw
from lib.motion import ease, lerp
from lib.timing import progress
from scenes import prisoner, prisoner_2
from scenes.prisoner import CFG as SET, X, blink, shot
from sports import football

CFG = {
    # lamps along the padded wall, at a face's height: out of focus they are warm discs behind it
    "wall": {"gapM": 2.3, "jitterM": (0.7, 0.45), "zM": 1.75, "offM": 0.25, "radiusM": 0.055, "seed": 5,
             "glows": [((1.0, 0.62, 0.30), 34.0), ((1.0, 0.74, 0.46), 22.0), ((0.72, 0.85, 1.0), 20.0)]},
    "slow": (21.93, 22.34),                              # the part of the kick's own clock that the ball's flight over the bar shows, in seconds
}
REUSED = {q["id"]: q for q in (*prisoner.SHOTS, *prisoner_2.SHOTS)}
BALL = (-29.0, -9.0)                                    # where the ball lies in the snow in the cold open
FIRST = ("him", "says", "hears")                 # acted as in the first half; the rest as in the second


def again(id, **new):
    """A shot of the first two halves once more, with whatever is new about it."""
    return {**{k: v for k, v in REUSED[id].items() if k != "t"}, **new}


SHOTS = prisoner.on_clock([
    shot("lights", 1.6, ((X, -19.0, 1.2), (X, -19.0, 1.4)), ((-18.0, 65.0, 21.0), (-18.0, 65.0, 22.0)), 24.0, ((-18.0, 60.0, 24.0), 90000.0), ((X - 8.0, -33.0, 5.0), 100.0), focus=(-20.5, 0.0, 6.0)),
    shot("brush", 1.7, ((X - 2.7, -13.7, 0.34), (X - 2.6, -13.4, 0.34)), ((X - 0.15, -15.9, 0.36), (X - 0.15, -15.2, 0.36)), 24.0, ((X + 5.0, -30.0, 9.0), 42000.0), ((X - 6.0, -10.0, 3.0), 420.0)),
    shot("grin", 2.4, ((X - 0.78, -29.35, 1.42), (X - 0.64, -29.62, 1.44)), ((X, -31.40, 1.50), (X, -31.42, 1.51)), 9.5, ((X + 4.5, -40.0, 8.0), 21000.0), ((X - 2.6, -28.8, 2.2), 520.0), face=("henderson", 0.045)),
    shot("hero", 3.4, ((X - 1.15, -6.6, 0.42), (X - 0.95, -7.0, 0.46)), ((X, -16.0, 0.95), (X, -12.0, 0.90)), 27.0, ((X + 3.0, -42.0, 13.0), 60000.0), ((X - 7.0, -12.0, 4.0), 500.0)),
    shot("ball", 3.3, ((BALL[0] - 1.35, BALL[1] - 2.35, 0.20), (BALL[0] - 1.10, BALL[1] - 2.40, 0.22)), ((BALL[0] + 0.02, BALL[1], 0.17), (BALL[0] + 0.02, BALL[1], 0.17)), 10.5, ((BALL[0] + 4.0, BALL[1] + 11.0, 6.0), 13000.0), ((BALL[0] - 2.2, BALL[1] - 1.0, 1.4), 90.0), focus=(BALL[0], BALL[1], 0.13)),
    again("him"), again("says"), again("hears"), again("eyes"),
    again("flight", seconds=2.3, eye=((-57.7, 1.15, 2.75), (-57.6, 1.10, 2.75)), look=((-54.6, 0.15, 4.00), (-54.6, 0.15, 4.15)), fov=46.0, focus=(-54.9, 0.35, 4.2)),
    again("furious"), again("answer"),
])


class Film(prisoner_2.Film):
    shots, drive = SHOTS, {**prisoner_2.DRIVE, "hero": (-23.0, -10.8), "brush": (-19.4, -16.4)}

    def __init__(self):
        super().__init__()
        self._wall_lamps()

    def cast(self):
        second = super().cast()
        kicker = self.kicker
        first = prisoner.Film.cast(self)
        first[0].place(SET["away"], 0.0)                 # one kicker is enough
        self.kicker = self.faces["kicker"] = kicker
        return [*second, self.coach]

    @staticmethod
    def _wall_lamps():
        W, D, S = CFG["wall"], football.DIMENSIONS, football.LOOK["stadium"]
        rnd = random.Random(W["seed"])
        x1, y1 = D["halfLengthM"] + D["borderM"] + S["endClearM"] - W["offM"], D["halfWidthM"] + D["borderM"] + S["sideClearM"] - W["offM"]
        glows = [draw.glow(f"wall lamp {i}", {"color": c, "strength": g, "alpha": 1.0}) for i, (c, g) in enumerate(W["glows"])]
        for along, across, straight in ((0, 1, x1 - S["cornerM"]), (1, 0, y1 - S["cornerM"])):
            for side in (-1, 1):
                for i in range(int(-straight / W["gapM"]), int(straight / W["gapM"]) + 1):
                    a = i * W["gapM"] + rnd.uniform(-1, 1) * W["jitterM"][0]
                    lamp = draw.sphere(f"wall lamp {along} {side} {i}", W["radiusM"], rnd.choice(glows), 8, 12)
                    lamp.location = (a, side * y1, 0.0) if along == 0 else (side * x1, a, 0.0)
                    lamp.location.z = W["zM"] + rnd.uniform(-1, 1) * W["jitterM"][1]

    def play(self, sid, s, k, t):
        if sid in FIRST:
            on = prisoner.Film.play(self, sid, s, k, t)
            self.holder.root.location = SET["away"]
            self._ball_flies(sid, t); self._rival_acts(sid, s)
            return on
        self.coach.place(SET["away"], 0.0)
        return super().play(sid, s, k, lerp(*CFG["slow"], k) if sid == "flight" else t)      # the ball keeps the kick's own clock, slowed down

    def _ball_flies(self, sid, t):
        if sid == "ball":
            football.point_ball(self.ball, (*BALL, 0.105), (0.90, -0.42, 0.12), 0.6)
        else:
            super()._ball_flies(sid, t)

    def _driver_acts(self, sid, s):
        if sid != "grin":
            return super()._driver_acts(sid, s)
        man, smile = self.tractor.driver, ease(progress(s, 0.45, 1.15))
        man.pose({**prisoner.TRACTOR["driver"]["pose"], "neck": (6 - 9 * smile, 3 * smile, 9)})
        man.person.express(smile=0.85 * smile, blink=blink(s, 0.40, 1.9), **{"raise": 0.35 * smile})
        self.tractor.hold_wheel()


def build(timing):
    prisoner.bake(Film(), timing)
