"""stall_5 (prototype): the man who would not move once more, for the end of the video: from behind, before the whole hall."""
from lib.film import bake, on_clock, shot
from scenes import stall_2

SHOTS = on_clock([
    shot("still", 5.0, ((-0.75, -2.7, 1.55), (-1.5, -5.4, 1.35)), ((0.0, 0.0, 1.45), (0.0, 0.0, 1.20)), 30.0, ((3.0, 15.0, 9.5), 14000.0), ((-3.6, -4.0, 3.2), 340.0), focus=(0.0, 0.0, 1.4)),
])


class Film(stall_2.Film):
    shots = SHOTS


def build(timing):
    bake(Film(), timing)
