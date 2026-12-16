"""Pure parts of the Blender library (renderer/blender/lib): timing, motion and poses."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "renderer" / "blender"))

from lib import motion, poses  # noqa: E402
from lib.timing import Timing, progress  # noqa: E402

TIMELINE = {"total": 4.0, "scenes": [
    {"id": "hook", "start": 0.0, "duration": 2.0, "words": [
        {"w": "Watch", "t0": 0.25, "t1": 0.55}, {"w": "the", "t0": 0.55, "t1": 0.65}, {"w": "pitch.", "t0": 0.65, "t1": 1.15}]},
    {"id": "break", "start": 2.0, "duration": 2.0, "words": [
        {"w": "Watch", "t0": 0.1, "t1": 0.3}, {"w": "it", "t0": 0.3, "t1": 0.4}, {"w": "break!", "t0": 0.4, "t1": 0.9}]},
]}


@pytest.fixture
def timing():
    return Timing(TIMELINE, 30)


def test_frames_and_seconds(timing):
    assert timing.frames == 120 and timing.time(45) == 1.5 and timing.frame(1.51) == 45


@pytest.mark.parametrize("seconds, frame", [(1.5, 45), (1.51, 46), (1.499, 45), (1.4667, 45), (0.0, 0),
                                            (0.1, 3)])        # 0.1 s is 3.0000000000000004 frames
def test_first_frame_rounds_a_cut_up_to_the_frame_that_shows_it(timing, seconds, frame):
    assert timing.first_frame(seconds) == frame
    assert timing.time(timing.first_frame(seconds)) >= seconds - 1e-9


def test_at_finds_the_first_spoken_match_in_video_seconds(timing):
    assert timing.at("watch") == 0.25
    assert timing.at("Watch", "break") == 2.1                       # within one scene
    assert timing.at("it break") == 2.3                             # phrases, punctuation ignored
    assert timing.at("pitch", end=True) == 1.15                     # when the word ends


def test_at_unknown_phrase_or_scene(timing):
    with pytest.raises(KeyError, match="not spoken"):
        timing.at("curveball")
    with pytest.raises(KeyError, match="no scene"):
        timing.at("watch", "outro")


def test_scene_span(timing):
    assert timing.scene("break") == (2.0, 4.0)


@pytest.mark.parametrize("t, k", [(0.5, 0.0), (1.0, 0.0), (1.5, 0.5), (2.0, 1.0), (3.0, 1.0)])
def test_progress(t, k):
    assert progress(t, 1.0, 2.0) == k


def test_progress_of_an_instant():
    assert progress(0.9, 1.0, 1.0) == 0.0 and progress(1.0, 1.0, 1.0) == 1.0


def test_ease_and_lerp():
    assert motion.ease(-1) == 0.0 and motion.ease(0.5) == pytest.approx(0.5) and motion.ease(2) == 1.0
    assert motion.lerp3([0, 0, 0], [2, 4, 6], 0.5) == [1, 2, 3]


def test_flight_hits_both_ends_and_bends_with_the_acceleration():
    f = motion.Flight([0, 18, 2], [0, 0, 0.6], [-5, 0, -15], 0.5)
    assert f.at(0) == pytest.approx([0, 18, 2]) and f.at(0.5) == pytest.approx([0, 0, 0.6])
    assert f.at(0.25)[0] == pytest.approx(5 * 0.25 * 0.25 / 2)      # bends against -x until the end
    assert f.at(9) == f.at(0.5) and f.at(-1) == f.at(0)


def test_mix_poses_blends_and_fills_rest():
    a, b = {"knee_l": (90, 0, 0)}, {"elbow_r": (0, 0, -40)}
    assert poses.mix(a, b, 0.5) == {"knee_l": (45, 0, 0), "elbow_r": (0, 0, -20)}
    assert poses.mix(a, b, 2) == {"knee_l": (0, 0, 0), "elbow_r": (0, 0, -40)}


def test_mirror_swaps_sides():
    assert poses.mirror({"shoulder_r": (150, 10, -25), "waist": (0, 5, 30)}) == \
        {"shoulder_l": (150, -10, 25), "waist": (0, -5, -30)}


def test_bounce_lands_rises_lower_each_time_and_rests():
    b = motion.Bounce([0, 0, 3.05], [0.5, 0, 0], floor=0.12, restitution=0.6, grip=0.5)
    first = b.hops[1][0]                                         # free fall from 3.05 to 0.12
    assert first == pytest.approx((2 * (3.05 - 0.12) / 9.81) ** 0.5)
    assert b.at(first)[2] == pytest.approx(0.12) and b.at(first)[0] == pytest.approx(0.5 * first)
    peaks = [v[2] ** 2 / (2 * 9.81) for _, _, v in b.hops[1:]]
    assert all(a > c for a, c in zip(peaks, peaks[1:]))          # each bounce rises less
    assert b.at(b.rest_at + 5) == b.rest and b.rest[2] == 0.12
    assert b.at(-1) == [0, 0, 3.05]


def test_bounce_never_goes_below_the_floor():
    b = motion.Bounce([0, 0, 1.0], [0, 1.0, 2.0], floor=0.1, restitution=0.5, grip=0.8)
    assert min(b.at(k / 100)[2] for k in range(400)) >= 0.1 - 1e-9
