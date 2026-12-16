"""The narration's clock for a Blender scene: when each scene and word is spoken, in video seconds,
and how seconds map to frames. Pure Python (no bpy), so scene timing is testable outside Blender.

The timeline is the one the pipeline exported with the job: scenes with a start, a duration and
their words ({"w", "t0", "t1"}, seconds from the scene's start), plus the total length.
"""
import math
import re


def normalize(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


class Timing:
    def __init__(self, timeline: dict, fps: int):
        self.timeline = timeline
        self.fps = fps
        self.total = timeline["total"]
        self.scenes = {s["id"]: s for s in timeline["scenes"]}

    @property
    def frames(self) -> int:
        """Frames in the whole video: frame f shows video second f / fps."""
        return round(self.total * self.fps)

    def time(self, frame: int) -> float:
        return frame / self.fps

    def frame(self, seconds: float) -> int:
        return round(seconds * self.fps)

    def first_frame(self, seconds: float) -> int:
        """The first frame showing a moment at or after seconds (a cut's first frame): rounded up,
        so the frame never shows what came before it."""
        return math.ceil(round(seconds * self.fps, 6))

    def scene(self, scene_id: str) -> tuple:
        """(start, end) of a scene in video seconds."""
        s = self._scene(scene_id)
        return s["start"], round(s["start"] + s["duration"], 3)

    def at(self, phrase: str, scene_id: str = None, end: bool = False) -> float:
        """Video second when phrase starts (or ends, with end=True) being spoken: the first match in
        the named scene, or in the whole script without one."""
        target = [normalize(w) for w in phrase.split()]
        for s in [self._scene(scene_id)] if scene_id else self.timeline["scenes"]:
            words = [normalize(w["w"]) for w in s["words"]]
            for i in range(len(words) - len(target) + 1):
                if words[i:i + len(target)] == target:
                    word = s["words"][i + len(target) - 1 if end else i]
                    return round(s["start"] + word["t1" if end else "t0"], 3)
        where = f"scene {scene_id!r}" if scene_id else "the script"
        raise KeyError(f"{phrase!r} is not spoken in {where}")

    def _scene(self, scene_id: str) -> dict:
        if scene_id not in self.scenes:
            raise KeyError(f"no scene {scene_id!r}; scenes are {list(self.scenes)}")
        return self.scenes[scene_id]


def progress(t: float, start: float, end: float) -> float:
    """0 before start, 1 after end, linear between: how far an action timed to [start, end] is."""
    if end <= start:
        return 1.0 if t >= end else 0.0
    return min(1.0, max(0.0, (t - start) / (end - start)))
