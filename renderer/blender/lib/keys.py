"""Moments and keyed numbers for a scene's CFG. Pure Python (no bpy).

A moment ("when") is ("scene", scene id) for a scene's start, ("sceneEnd", scene id) for its end, or
("word" | "end", phrase, scene id) for when that phrase starts or ends being spoken there; a last
number shifts it by that many seconds."""
from .motion import lerp
from .timing import progress


def when(timing, key):
    """The video second of a moment."""
    *key, shift = key if isinstance(key[-1], (int, float)) else (*key, 0.0)
    if key[0] in ("scene", "sceneEnd"):
        return timing.scene(key[1])[key[0] == "sceneEnd"] + shift
    kind, phrase, scene_id = key
    return timing.at(phrase, scene_id, end=kind == "end") + shift


def resolve(timing, keys):
    """The keys with their video second "t"; a cut lands on the whole frame rig.bake treats as its first."""
    out = []
    for k in keys:
        t = when(timing, k["when"])
        out.append({**k, "t": timing.time(timing.first_frame(t)) if k.get("cut") else t})
    if any(a["t"] > b["t"] for a, b in zip(out, out[1:])):
        raise ValueError(f"keys out of order: {[(k['when'], round(k['t'], 2)) for k in out]}")
    return out


def around(keys, t):
    """The keys either side of t and the share between them; a cut holds the earlier key until it."""
    i = max([j for j, k in enumerate(keys) if k["t"] <= t] or [0])
    a, b = keys[i], keys[min(i + 1, len(keys) - 1)]
    return a, b, 0.0 if b is a or b.get("cut") else progress(t, a["t"], b["t"])


class Track:
    """A number that follows keys {"when", "v"}: a straight line between them, or a jump to a key
    with "cut"; held before the first and after the last. With "hold", a key's value stays until the next."""

    def __init__(self, timing, keys):
        self.keys = resolve(timing, keys)

    def at(self, t):
        a, b, k = around(self.keys, t)
        return a["v"] if a.get("hold") else lerp(a["v"], b["v"], k)
