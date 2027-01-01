"""A choice seen through a player's own eyes (the "You decide" videos): the takes that play each
answer on one clock, a camera at his eyes, and what shows only some of the time.

From a scene's CFG: "takes" {"when", "play"} names the answer being played, "clock" keys its seconds
(0: the moment of the choice), "outside" {"from", "to"} lists when the camera is not at his eyes (only
then has he a head), "spans" {"mark", "from", "to"} when each line of light shows ("marks" holds its
look and "growS"), and "camera" keys sit at his eyes unless they give an "eye"."""
import math

from . import draw
from .director import Camera
from .keys import Track, when
from .motion import ease, lerp3
from .poses import STRIDE_M
from .timing import progress


def parts(fig):
    """Every object a figure is made of."""
    return [fig.root, *fig.root.children_recursive]


def riding(fig, way, metres, spec, still=0.0):
    """Where the eyes of a running man are, metres into his run: gliding along with him (spec: "eyeM" high,
    "aheadM" in front, bobbing "bobM"), not shaking with his neck; still 1 puts them in his head."""
    x, y, _ = fig.root.location
    glide = (x + way[0] * spec["aheadM"], y + way[1] * spec["aheadM"], spec["eyeM"] + spec["bobM"] * math.sin(4 * math.pi * metres / STRIDE_M))
    return tuple(lerp3(glide, fig.eyes(), still))


class Pov:
    def __init__(self, timing, cfg, me, subjects, marks=None):
        self.takes = [(when(timing, k["when"]), k["play"]) for k in cfg["takes"]]
        self.clock = Track(timing, cfg["clock"])
        self.outside = [(when(timing, k["from"]), when(timing, k["to"])) for k in cfg["outside"]]
        self.marks, self.spans = marks or {}, [(s["mark"], when(timing, s["from"]), when(timing, s["to"])) for s in cfg.get("spans", ())]
        self.grow_s = cfg["marks"]["growS"] if self.marks else None
        self.head, self.casts = me.head_parts(), []
        keys = [k if "eye" in k else {"eyeOn": "eyes", "eye": (0, 0, 0), **k} for k in cfg["camera"]]
        self.cam = Camera(timing, keys, cfg["fStop"], {"eyes": me.eyes, **subjects})

    def only_in(self, plays, figs, things=()):
        """These figures (and things: objects) are there only while one of these plays is on."""
        self.casts.append((set(plays), [*(p for f in figs for p in parts(f)), *things]))

    def now(self, t):
        """The play on at video second t, and its clock."""
        return [play for start, play in self.takes if t >= start][-1], self.clock.at(t)

    def update(self, t):
        """Once everyone stands where they are at t: the camera, his head, the marks and who is there."""
        play, _ = self.now(t)
        for name, tube in self.marks.items():
            shown = [ease(progress(t, a, a + self.grow_s)) for n, a, b in self.spans if n == name and a <= t < b]
            draw.reveal(tube, 0.0, max(shown, default=0.0))
        for o in self.head:
            o.hide_render = False
        for plays, objs in self.casts:
            for o in objs:
                o.hide_render = play not in plays
        if not any(a <= t < b for a, b in self.outside):
            for o in self.head:
                o.hide_render = True
        self.cam.update(t)

    def targets(self):
        hidden = {o.name: o for o in (*self.head, *(o for _, objs in self.casts for o in objs))}.values()
        return [*self.cam.targets(), *((o, ("hide_render",)) for o in hidden), *(x for m in self.marks.values() for x in draw.reveal_targets(m))]

    def cuts(self):
        return [*self.cam.cuts(), *(s for s, _ in self.takes), *(b for _, _, b in self.spans), *(x for span in self.outside for x in span)]
