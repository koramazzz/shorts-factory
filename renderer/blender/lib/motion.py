"""Motion helpers for scene code: easing, interpolation and ballistic flight. Pure Python (no bpy)."""
import math


def lerp(a, b, k):
    return a + (b - a) * k


def lerp3(a, b, k):
    return [lerp(x, y, k) for x, y in zip(a, b)]


def ease(k):
    """Smooth start and stop (cosine), k clamped to 0..1."""
    k = min(1.0, max(0.0, k))
    return 0.5 - 0.5 * math.cos(math.pi * k)


class Flight:
    """A ball flying from start to end in `seconds` under a constant acceleration (gravity plus any
    steady sideways force, such as a curveball's spin): v0 = (end - start - a T^2 / 2) / T."""

    def __init__(self, start, end, accel, seconds):
        self.start, self.accel, self.seconds = list(start), list(accel), seconds
        self.v0 = [(e - s - 0.5 * a * seconds ** 2) / seconds for s, e, a in zip(start, end, accel)]

    def at(self, tau):
        """Position tau seconds after the start (held at the ends outside the flight)."""
        tau = min(self.seconds, max(0.0, tau))
        return [s + v * tau + 0.5 * a * tau * tau for s, v, a in zip(self.start, self.v0, self.accel)]
