"""The test shot's motion, read from ../shot.json: the ball's path and spin, and the camera's eye,
aim point and field of view at any video second. Pure math, no Blender, so the same numbers drive
every frame."""
import json
import math
from pathlib import Path

SHOT_FILE = Path(__file__).resolve().parent.parent / "shot.json"


def load(path=SHOT_FILE):
    return json.loads(Path(path).read_text())


def lerp(a, b, k):
    return a + (b - a) * k


def lerp3(a, b, k):
    return [lerp(x, y, k) for x, y in zip(a, b)]


def ease(k):
    k = min(1.0, max(0.0, k))
    return 0.5 - 0.5 * math.cos(math.pi * k)


class Shot:
    def __init__(self, data):
        self.d = data
        p = data["pitch"]
        self.release = p["releaseM"]
        ax, ay = p["accelMs2"]
        self.accel = [ax, ay, 0.0]
        end = [p["plateArrivalM"][0], p["plateArrivalM"][1], 0.0]
        T = p["flightS"]
        # constant acceleration from release to the plate: v0 = (end - start - a T^2 / 2) / T
        self.v0 = [(e - s - 0.5 * a * T * T) / T for e, s, a in zip(end, self.release, self.accel)]
        n = math.sqrt(sum(c * c for c in p["spinAxis"]))
        self.spin_axis = [c / n for c in p["spinAxis"]]
        self.spin_rate = p["spinRpm"] / 60 * 2 * math.pi

    def real_time(self, t):
        """Seconds of real flight shown at video second t (the clip is a slow-motion replay)."""
        p = self.d["pitch"]
        k = (t - p["videoStartS"]) / (p["videoEndS"] - p["videoStartS"])
        return p["flightS"] * min(1.0, max(0.0, k))

    def ball(self, t):
        tau = self.real_time(t)
        return [s + v * tau + 0.5 * a * tau * tau for s, v, a in zip(self.release, self.v0, self.accel)]

    def spin_angle(self, t):
        return self.spin_rate * self.real_time(t)

    def camera(self, t):
        """(eye, aim point, vertical fov in degrees) at video second t."""
        c, k = self.d["camera"], ease(t / self.d["video"]["seconds"])
        ball = self.ball(t)
        # a tracking dolly: it starts behind and beside the mound, rides behind the ball beside its
        # line and closes in a little, zooming, so the ball grows as it reaches the plate
        x, y = lerp3(c["eyeStartXY"], c["eyeEndXY"], k)
        eye = [x, y, ball[2] - lerp(c["lagStartM"], c["lagEndM"], k)]
        offset = lerp3(c["aimOffsetStart"], c["aimOffsetEnd"], k)
        aim = [b + o for b, o in zip(ball, offset)]
        return eye, aim, lerp(c["fovStartDeg"], c["fovEndDeg"], k)
