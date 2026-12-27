"""An overhand throw for any figure, whatever it throws."""
from mathutils import Vector

from . import poses
from .motion import facing_deg, lerp3

# a right-hander's throw, k 0 ready .. 1 the ball leaves his hand .. 1.5 the follow-through: the body
# and where his wrists are in his own frame (metres for a 1.88 m man, facing -Y)
THROW = {
    "keys": [
        {"k": 0.0, "body": {"knee_l": (12, 0, 0), "knee_r": (14, 0, 0), "hip_l": (-10, 0, 0), "hip_r": (-10, 0, 0), "waist": (4, 0, -20)},
         "hands": {"_r": (-0.10, -0.26, 1.38), "_l": (0.06, -0.28, 1.36)}},
        {"k": 0.6, "body": {"hip_l": (-28, 0, 0), "knee_l": (16, 0, 0), "hip_r": (12, 0, 0), "knee_r": (24, 0, 0), "waist": (-4, 0, -55)},
         "hands": {"_r": (-0.36, 0.16, 1.68), "_l": (0.34, -0.42, 1.52)}},
        {"k": 1.0, "body": {"hip_l": (-32, 0, 0), "knee_l": (28, 0, 0), "hip_r": (26, 0, 0), "knee_r": (28, 0, 0), "waist": (10, 0, 15)},
         "hands": {"_r": (-0.24, -0.42, 1.92), "_l": (0.36, 0.02, 1.25)}},
        {"k": 1.5, "body": {"hip_l": (-34, 0, 0), "knee_l": (30, 0, 0), "hip_r": (34, 0, 0), "knee_r": (40, 0, 0), "waist": (24, 0, 40)},
         "hands": {"_r": (0.12, -0.48, 1.12), "_l": (0.38, 0.12, 1.22)}},
    ],
    "poles": {"_r": (-1.0, 0.5, -0.2), "_l": (1.0, 0.2, -0.8)},
    "grip": (40, 30, 0), "heightM": 1.88,
}


def overhand(fig, xy, direction, k):
    """The figure's throw at k (THROW) from xy toward direction (x, y), both hands where its keys put them."""
    a, b, w = poses.between(THROW["keys"], k, "k")
    fig.place((*xy[:2], 0.0), facing_deg(direction))
    fig.pose({**poses.mix(a["body"], b["body"], w), "fingers_r": THROW["grip"]})
    fig.plant()
    frame, scale = fig.root.matrix_basis, fig.h / THROW["heightM"]
    for side, pole in THROW["poles"].items():
        hand = lerp3(a["hands"][side], b["hands"][side], w)
        fig.reach(side, frame @ (Vector(hand) * scale), frame.to_3x3() @ Vector(pole))
