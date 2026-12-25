"""eddie_3 (prototype): the last part of Eddie Gaedel's story, from the first pitch on: eddie_2's film from there."""
from lib.film import bake, on_clock
from scenes import eddie_2

SHOTS = on_clock(eddie_2.STORY[eddie_2.PITCHES:])


class Film(eddie_2.Film):
    shots = SHOTS


def build(timing):
    bake(Film(), timing)
