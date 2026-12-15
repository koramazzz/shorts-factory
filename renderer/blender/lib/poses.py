"""Poses for the generic figure: joint name -> (x, y, z) rotation in degrees from the rest pose
(standing straight, arms hanging, facing -Y). Pure Python, so pose blending is testable.
Joints: hips, waist, neck, head, and shoulder/elbow/wrist/hip/knee/ankle with _l or _r."""

REST = {}


def mix(a: dict, b: dict, k: float) -> dict:
    """The pose k of the way from a to b (k in 0..1); a joint missing from a pose is at rest."""
    k = min(1.0, max(0.0, k))
    zero = (0.0, 0.0, 0.0)
    return {j: tuple(x + (y - x) * k for x, y in zip(a.get(j, zero), b.get(j, zero))) for j in {*a, *b}}


def mirror(pose: dict) -> dict:
    """The same pose done with the other side of the body (left and right swapped)."""
    def other(j):
        return j[:-2] + {"_l": "_r", "_r": "_l"}[j[-2:]] if j[-2:] in ("_l", "_r") else j
    return {other(j): (x, -y, -z) for j, (x, y, z) in pose.items()}
