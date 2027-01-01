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


def facing_deg(direction):
    """How far a figure (built facing -Y) turns about Z to face a direction (x, y)."""
    return math.degrees(math.atan2(direction[0], -direction[1]))


def unit(a, b):
    """The direction (x, y), one long, from a toward b on the ground."""
    n = math.dist(a[:2], b[:2]) or 1.0
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def turn(a, b, k):
    """The direction (x, y) k of the way round from a to b, the short way."""
    p, q = math.atan2(a[1], a[0]), math.atan2(b[1], b[0])
    d = (q - p + math.pi) % (2 * math.pi) - math.pi
    return (math.cos(p + d * k), math.sin(p + d * k))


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


class Bounce:
    """A ball let go at start with a velocity, falling under gravity and bouncing on a flat floor
    (z = floor, the height of the ball's centre when it rests). Each bounce keeps `restitution` of
    the vertical speed and `grip` of the horizontal speed; once a bounce would rise less than
    `settle` metres the ball rolls to a stop at once."""

    def __init__(self, start, velocity, floor, restitution, grip, gravity=9.81, settle=0.01):
        self.g = gravity
        self.hops = []                                   # (t0, start, velocity) of each flight
        t, p, v = 0.0, list(start), list(velocity)
        for _ in range(64):
            self.hops.append((t, p, v))
            dz = p[2] - floor
            land = (v[2] + math.sqrt(v[2] ** 2 + 2 * gravity * max(dz, 0.0))) / gravity
            p = [p[0] + v[0] * land, p[1] + v[1] * land, floor]
            vz = restitution * (gravity * land - v[2])
            t += land
            v = [v[0] * grip, v[1] * grip, vz]
            if vz * vz / (2 * gravity) < settle:
                break
        self.rest_at, self.rest = t, p

    def at(self, tau):
        """Position tau seconds after the release (held at the start before it, at rest after)."""
        if tau >= self.rest_at:
            return list(self.rest)
        tau = max(0.0, tau)
        t0, p, v = [h for h in self.hops if h[0] <= tau][-1]
        s = tau - t0
        return [p[0] + v[0] * s, p[1] + v[1] * s, p[2] + v[2] * s - 0.5 * self.g * s * s]
