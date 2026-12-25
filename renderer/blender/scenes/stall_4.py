"""stall_4 (prototype): pick-ups for the stall's story: the drive with the right score behind it, the giant from closer."""
from lib.film import bake, on_clock
from scenes import stall_2

PICK_UPS = ("straight", "silence")
SHOTS = on_clock([s for s in stall_2.STORY if s["id"] in PICK_UPS])


class Film(stall_2.Film):
    shots = SHOTS


def build(timing):
    bake(Film(), timing)
