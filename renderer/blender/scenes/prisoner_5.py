"""prisoner_5 (prototype): the prisoner once more, for the end of the video: from his grin back to the whole tractor in the snow."""
from scenes import prisoner, prisoner_3
from scenes.prisoner import X, shot

SHOTS = prisoner.on_clock([
    shot("grin", 5.0, ((X - 0.95, -28.9, 1.46), (X - 4.6, -23.2, 1.30)), ((X, -31.40, 1.48), (X, -30.6, 1.15)), 20.0, ((X + 4.5, -40.0, 8.0), 21000.0), ((X - 4.6, -25.8, 3.0), 900.0), focus=(X, -31.2, 1.5)),
])


class Film(prisoner_3.Film):
    shots = SHOTS


def build(timing):
    prisoner.bake(Film(), timing)
