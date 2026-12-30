"""Directing the picture from a scene's CFG: a camera that follows keyed shots (moments: lib/keys.py)."""
import bpy

from . import camera, mesh
from .keys import around, resolve
from .motion import ease, lerp, lerp3


class Camera:
    """A camera that follows keyed shots {"when", "eye", "look", "fov"}, gliding (eased) from key to
    key or jumping to one with "cut". Eye and look are offsets from the key's subject ("on": a name
    in subjects, functions giving where that subject is now), or world points without one; "eyeOn" and
    "lookOn" name a subject for one of the two (a player's eyes watching the ball). "focus" names the
    subject the lens focuses on (default: the look point)."""

    def __init__(self, timing, keys, fstop, subjects=None):
        self.keys, self.subjects = resolve(timing, keys), subjects or {}
        self.focus = mesh.link(bpy.data.objects.new("focus", None))
        self.cam = camera.create(focus=self.focus, fstop=fstop)

    def _point(self, key, field):
        subject = key.get(f"{field}On", key.get("on"))
        base = self.subjects[subject]() if subject else (0.0, 0.0, 0.0)
        return [a + b for a, b in zip(base, key[field])]

    def update(self, t):
        a, b, k = around(self.keys, t)
        k = ease(k)
        look = lerp3(self._point(a, "look"), self._point(b, "look"), k)
        camera.aim(self.cam, lerp3(self._point(a, "eye"), self._point(b, "eye"), k), look, lerp(a["fov"], b["fov"], k))
        self.focus.location = self.subjects[a["focus"]]() if "focus" in a else look

    def targets(self):
        return [self.cam, self.cam.data, (self.focus, ("location",))]

    def cuts(self):
        """Video seconds where the picture cuts, so motion blur does not smear across them."""
        return [k["t"] for k in self.keys if k.get("cut")]
