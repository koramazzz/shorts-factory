"""eddie_4 (prototype): the batter once more, for the end of the video: his number, walking away into the light."""
from lib.film import bake, on_clock, shot
from scenes import eddie_2

SHOTS = on_clock([
    shot("number", 4.6, ((0.35, -1.45, 0.80), (0.60, -3.6, 0.55)), ((0.0, 0.0, 0.80), (0.0, 0.0, 0.72)), 22.0, ((-3.0, 14.0, 6.0), 30000.0), ((1.6, -2.6, 2.2), 560.0), on="eddie"),
])


class Film(eddie_2.Film):
    shots = SHOTS


def build(timing):
    bake(Film(), timing)
