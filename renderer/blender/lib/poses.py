"""Poses for the generic figure: joint name -> (x, y, z) rotation in degrees from the rest pose
(standing straight, arms hanging, facing -Y), see skeleton.py. Pure Python, so pose blending is
testable. Joints: hips, waist, neck, head, and shoulder/elbow/wrist/hip/knee/ankle with _l or _r;
fingers_l / fingers_r are (curl, thumb, 0). The sports kits hold their own sports' poses; these
are the ones every sport shares."""
from .motion import ease

REST = {}
STAND = {"shoulder_l": (5, -8, 0), "shoulder_r": (5, 8, 0), "elbow_l": (-15, 0, 0), "elbow_r": (-15, 0, 0)}
CELEBRATE = {"shoulder_l": (-165, 22, 0), "shoulder_r": (-165, -22, 0), "elbow_l": (-25, 0, 0), "elbow_r": (-25, 0, 0),
             "fingers_l": (70, 40, 0), "fingers_r": (70, 40, 0)}

# a sprint: the left foot landing, then the right knee driving past it; the other half of the stride is
# its mirror image, and one full stride (both feet) covers this many metres
LAND = {"hip_l": (-52, 0, 0), "knee_l": (28, 0, 0), "hip_r": (28, 0, 0), "knee_r": (48, 0, 0), "ankle_r": (25, 0, 0),
        "waist": (16, 0, -10), "neck": (-10, 0, 0), "shoulder_l": (45, -10, 0), "elbow_l": (-85, 0, 0),
        "shoulder_r": (-48, 10, 0), "elbow_r": (-95, 0, 0)}
DRIVE = {"hip_l": (4, 0, 0), "knee_l": (18, 0, 0), "hip_r": (-48, 0, 0), "knee_r": (108, 0, 0), "ankle_r": (15, 0, 0),
        "waist": (18, 0, 0), "neck": (-10, 0, 0), "shoulder_l": (0, -10, 0), "elbow_l": (-90, 0, 0),
        "shoulder_r": (0, 10, 0), "elbow_r": (-90, 0, 0)}
STRIDE_M = 4.4


def mix(a: dict, b: dict, k: float) -> dict:
    """The pose k of the way from a to b (k in 0..1); a joint missing from a pose is at rest."""
    k = min(1.0, max(0.0, k))
    zero = (0.0, 0.0, 0.0)
    return {j: tuple(x + (y - x) * k for x, y in zip(a.get(j, zero), b.get(j, zero))) for j in {*a, *b}}


def onto(base: dict, change: dict, k: float) -> dict:
    """The pose k of the way from base to base with the change's joints laid over it."""
    return mix(base, {**base, **change}, k)


def between(keys: list, x: float, field: str) -> tuple:
    """The keys either side of x (dicts in the order of their field) and the eased share between them."""
    if x <= keys[0][field]:
        return keys[0], keys[0], 0.0
    for a, b in zip(keys, keys[1:]):
        if x <= b[field]:
            return a, b, ease((x - a[field]) / (b[field] - a[field]))
    return keys[-1], keys[-1], 0.0


def cycle(keys: list, phase: float) -> dict:
    """The pose of a repeating motion at phase (one round per unit): keys are (phase in 0..1, pose),
    in order; the last runs back into the first."""
    x = phase % 1.0
    ring = [(keys[-1][0] - 1.0, keys[-1][1]), *keys, (keys[0][0] + 1.0, keys[0][1])]
    a, b = next(pair for pair in zip(ring, ring[1:]) if x <= pair[1][0])
    return mix(a[1], b[1], (x - a[0]) / (b[0] - a[0]))


def mirror(pose: dict) -> dict:
    """The same pose done with the other side of the body (left and right swapped)."""
    def other(j):
        return j[:-2] + {"_l": "_r", "_r": "_l"}[j[-2:]] if j[-2:] in ("_l", "_r") else j
    return {other(j): (x, -y, -z) for j, (x, y, z) in pose.items()}


def sprint(phase: float) -> dict:
    """The sprinting body at phase, one round per full stride, starting as the left foot lands."""
    return cycle([(0.0, LAND), (0.25, DRIVE), (0.5, mirror(LAND)), (0.75, mirror(DRIVE))], phase)
