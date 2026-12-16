"""The figure's skeleton (renderer/blender/lib/skeleton.py) on the baked body asset: rest pose,
joint rotations, forward kinematics, the two-bone reach and the fingers. Pure numpy, no Blender."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

BLENDER = Path(__file__).resolve().parent.parent / "renderer" / "blender"
sys.path.insert(0, str(BLENDER))

from lib import skeleton  # noqa: E402
from lib.skeleton import Skeleton, axis_angle, euler, share, turn_onto  # noqa: E402

HEIGHT = 1.85


@pytest.fixture(scope="module")
def asset():
    return np.load(BLENDER / "assets" / "figure" / "body.npz")


@pytest.fixture
def sk(asset):
    return Skeleton(asset["bone_names"], asset["bone_head"] * HEIGHT, asset["bone_parent"])


def test_euler_matches_blenders_xyz_order():
    r = euler((90, 0, 90))                     # x first, then z: +Y -> +Z, +Z stays, +X -> +Y
    assert r @ [0, 1, 0] == pytest.approx([0, 0, 1], abs=1e-9)
    assert r @ [1, 0, 0] == pytest.approx([0, 1, 0], abs=1e-9)


def test_share_scales_the_angle_about_the_same_axis():
    r = axis_angle([0, 0, 1], math.radians(80))
    assert share(r, 0.25) == pytest.approx(axis_angle([0, 0, 1], math.radians(20)))
    assert share(r, 0.0) == pytest.approx(np.eye(3)) and share(r, 1.0) is r
    half_turn = axis_angle([1, 0, 0], math.pi)
    assert share(half_turn, 0.5) @ [0, 1, 0] == pytest.approx([0, 0, 1], abs=1e-9) or \
        share(half_turn, 0.5) @ [0, 1, 0] == pytest.approx([0, 0, -1], abs=1e-9)


@pytest.mark.parametrize("a, b", [([1, 0, 0], [0, 0, -1]), ([0, 1, 1], [0, 1, 1]), ([0, 0, 1], [0, 0, -1])])
def test_turn_onto_takes_one_direction_onto_another(a, b):
    r = turn_onto(a, b)
    assert r @ (np.array(a) / np.linalg.norm(a)) == pytest.approx(np.array(b) / np.linalg.norm(b), abs=1e-9)
    assert np.linalg.det(r) == pytest.approx(1.0)


def test_rest_pose_stands_straight_with_the_arms_hanging(sk):
    for side in ("_l", "_r"):
        s, e, w = (sk.position(f"{j}{side}") for j in ("shoulder", "elbow", "wrist"))
        assert e[:2] == pytest.approx(s[:2]) and w[:2] == pytest.approx(s[:2])     # straight down
        assert s[2] > e[2] > w[2]
        h, k, a = (sk.position(f"{j}{side}") for j in ("hip", "knee", "ankle"))
        assert k[:2] == pytest.approx(h[:2]) and a[:2] == pytest.approx(h[:2])
    assert sk.position("shoulder_l")[0] > 0 > sk.position("shoulder_r")[0]          # the left side is +X
    assert 0.0 < sk.position("ankle_l")[2] < 0.1 * HEIGHT < sk.position("head")[2]


def test_a_forearm_folds_forward_and_a_shin_back(sk):
    sk.pose({"elbow_r": (-90, 0, 0), "knee_l": (90, 0, 0)})
    fore = sk.position("wrist_r") - sk.position("elbow_r")
    shin = sk.position("ankle_l") - sk.position("knee_l")
    assert fore[1] < -0.9 * np.linalg.norm(fore)                # toward -Y, the way he faces
    assert shin[1] > 0.9 * np.linalg.norm(shin)


def test_turning_a_joint_moves_its_children_rigidly(sk):
    rest = {j: sk.position(j) for j in ("shoulder_l", "elbow_l", "wrist_l", "hip_l", "ankle_l")}
    sk.pose({"waist": (30, 0, 40)})
    assert sk.position("hip_l") == pytest.approx(rest["hip_l"])                     # below the waist stays
    assert sk.position("ankle_l") == pytest.approx(rest["ankle_l"])
    for a, b in (("shoulder_l", "elbow_l"), ("elbow_l", "wrist_l")):
        assert np.linalg.norm(sk.position(b) - sk.position(a)) == pytest.approx(np.linalg.norm(rest[b] - rest[a]))
    assert not np.allclose(sk.position("shoulder_l"), rest["shoulder_l"])


def test_the_waist_bends_the_whole_spine_a_share_at_a_time(sk):
    sk.pose({"waist": (40, 0, 0)})
    turns = [math.degrees(math.acos((np.trace(sk.relative(b)) - 1) / 2)) for b in ("spine05", "spine03", "spine01")]
    assert turns == pytest.approx([8.0, 8.0, 8.0], abs=1e-6)


def test_unknown_joints_are_refused(sk):
    with pytest.raises(KeyError, match="unknown joints"):
        sk.pose({"tail": (1, 2, 3)})


def test_rest_bones_turn_only_to_straighten_the_limbs(sk):
    straightened = {b.replace("{S}", S) for b in skeleton.RIG["straighten"] for S in skeleton.RIG["sides"].values()}
    spread = {b.replace("{S}", S) for b in skeleton.RIG["fingers"]["spread"] for S in skeleton.RIG["sides"].values()}
    for bone in sk.names:
        if bone in straightened or bone in spread:
            continue
        curl = bone in sk.curls
        assert curl or sk.relative(bone) == pytest.approx(np.eye(3)), bone


@pytest.mark.parametrize("side, limb, target, pole", [
    ("_r", "arm", (-0.35, -0.40, 1.30), (-1.0, 0.0, -1.0)),
    ("_l", "arm", (0.10, -0.45, 1.60), (1.0, 0.0, 0.0)),
    ("_l", "leg", (0.20, -0.30, 0.40), (0.0, -1.0, 0.0)),
])
def test_reach_lands_the_end_on_the_target_with_the_middle_toward_the_pole(sk, side, limb, target, pole):
    sk.pose({"waist": (10, 0, 20)} if limb == "arm" else {})
    sk.reach(side, target, pole, limb)
    top, mid, end, _ = skeleton.RIG["limbs"][limb]
    s, m, e = (sk.position(f"{j}{side}") for j in (top, mid, end))
    assert e == pytest.approx(target, abs=1e-6)
    line = (e - s) / np.linalg.norm(e - s)
    bend = (m - s) - np.dot(m - s, line) * line
    assert np.dot(bend, np.array(pole) - np.dot(pole, line) * line) > 0


def test_reach_out_of_range_points_the_limb_at_the_target(sk):
    s = sk.position("shoulder_r")
    target = s + np.array([0.0, -3.0, 0.0])
    sk.reach("_r", target, (0.0, 0.0, -1.0))
    arm = sk.position("wrist_r") - s
    assert arm / np.linalg.norm(arm) == pytest.approx([0.0, -1.0, 0.0], abs=0.05)


def test_reach_keeps_the_rest_of_the_pose(sk):
    sk.pose({"knee_l": (40, 0, 0), "shoulder_l": (-60, 0, 0)})
    ankle, left = sk.position("ankle_l"), sk.position("wrist_l")
    sk.reach("_r", (-0.3, -0.4, 1.2), (-1, 0, 0))
    assert sk.position("ankle_l") == pytest.approx(ankle) and sk.position("wrist_l") == pytest.approx(left)


def test_fingers_curl_toward_the_palm_and_relax_by_default(sk, asset):
    names = list(asset["bone_names"])

    def tip(bone):
        m, t = sk.transform(bone)
        return m @ (asset["bone_tail"][names.index(bone)] * HEIGHT) + t

    _, _, palm = sk.hand("_r")
    fix = sk.fix[sk.index["wrist.R"]]
    sk.pose({"fingers_r": (0, 0, 0)})
    flat = tip("finger3-3.R")
    sk.pose({"fingers_r": (30, 0, 0)})
    bent = tip("finger3-3.R")
    assert np.dot(bent - flat, fix @ palm) > 0.03                 # the fingertip moves to the palm's side
    sk.pose({"fingers_r": (90, 0, 0)})
    assert np.linalg.norm(tip("finger3-3.R") - sk.position("wrist_r")) < np.linalg.norm(flat - sk.position("wrist_r")) - 0.05
    sk.pose({})
    assert sk.curl["fingers_r"] == skeleton.RIG["relaxed"]
