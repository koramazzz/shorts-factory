"""A smooth route over the ground for anything that moves along a line: a skater, a runner, a
dribble. A centripetal Catmull-Rom curve through (x, y) points, sampled into a polyline so it can
be walked by distance. Pure Python (no bpy), so routes are testable outside Blender."""
import math

SAMPLES_PER_SPAN = 48


def _catmull_rom(p0, p1, p2, p3, k):
    """Centripetal Catmull-Rom between p1 and p2 (k in 0..1): no loops or cusps on uneven spacing."""
    def knot(t, a, b):
        return t + max(math.dist(a, b), 1e-9) ** 0.5

    t0 = 0.0
    t1 = knot(t0, p0, p1)
    t2 = knot(t1, p1, p2)
    t3 = knot(t2, p2, p3)
    t = t1 + (t2 - t1) * k

    def blend(a, b, ta, tb):
        wa, wb = (tb - t) / (tb - ta), (t - ta) / (tb - ta)
        return [wa * x + wb * y for x, y in zip(a, b)]

    a1, a2, a3 = blend(p0, p1, t0, t1), blend(p1, p2, t1, t2), blend(p2, p3, t2, t3)
    b1, b2 = blend(a1, a2, t0, t2), blend(a2, a3, t1, t3)
    return blend(b1, b2, t1, t2)


class Path:
    def __init__(self, points, samples_per_span=SAMPLES_PER_SPAN):
        """points: two or more (x, y); the route starts at the first and ends at the last."""
        if len(points) < 2:
            raise ValueError("a path needs at least two points")
        pts = [list(map(float, p)) for p in points]
        ends = [[2 * a - b for a, b in zip(pts[0], pts[1])]] + pts + [[2 * a - b for a, b in zip(pts[-1], pts[-2])]]
        self.points = [pts[0]]
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = ends[i:i + 4]
            self.points += [_catmull_rom(p0, p1, p2, p3, j / samples_per_span) for j in range(1, samples_per_span + 1)]
        self.cumulative = [0.0]
        for a, b in zip(self.points, self.points[1:]):
            self.cumulative.append(self.cumulative[-1] + math.dist(a, b))

    @property
    def length(self) -> float:
        return self.cumulative[-1]

    def _segment(self, s):
        s = min(self.length, max(0.0, s))
        lo, hi = 0, len(self.cumulative) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if self.cumulative[mid] <= s else (lo, mid)
        span = self.cumulative[hi] - self.cumulative[lo]
        return lo, hi, (s - self.cumulative[lo]) / span if span else 0.0

    def at(self, s) -> list:
        """The (x, y) point s metres along the route (held at its ends)."""
        lo, hi, k = self._segment(s)
        return [a + (b - a) * k for a, b in zip(self.points[lo], self.points[hi])]

    def heading(self, s) -> list:
        """Unit (x, y) direction of travel s metres along the route."""
        lo, hi, _ = self._segment(s)
        d = [b - a for a, b in zip(self.points[lo], self.points[hi])]
        n = math.hypot(*d) or 1.0
        return [c / n for c in d]
