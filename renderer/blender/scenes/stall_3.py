"""stall_3 (prototype): the last part of the stall's story, from the throw-in on: stall_2's film from there."""
from lib.film import bake, on_clock
from scenes import stall_2

SHOTS = on_clock(stall_2.STORY[stall_2.LAST_PLAY:])


class Film(stall_2.Film):
    shots = SHOTS


def build(timing):
    bake(Film(), timing)
