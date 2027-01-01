"""Moments, keyed numbers and pose blending of the Blender library, the parts a scene's CFG leans on."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "renderer" / "blender"))

from lib import poses  # noqa: E402
from lib.motion import facing_deg, turn, unit  # noqa: E402
from lib.keys import Track, around, resolve, when  # noqa: E402
from lib.timing import Timing  # noqa: E402

TIMELINE = {"total": 4.0, "scenes": [
    {"id": "hook", "start": 0.0, "duration": 2.0, "words": [
        {"w": "Watch", "t0": 0.25, "t1": 0.55}, {"w": "this.", "t0": 0.65, "t1": 1.15}]},
    {"id": "run", "start": 2.0, "duration": 2.0, "words": [{"w": "Go!", "t0": 0.51, "t1": 0.9}]},
]}


@pytest.fixture
def timing():
    return Timing(TIMELINE, 30)


@pytest.mark.parametrize("key, second", [
    (("scene", "run"), 2.0), (("sceneEnd", "hook"), 2.0), (("word", "this", "hook"), 0.65),
    (("end", "this", "hook"), 1.15), (("word", "go", "run", -0.5), 2.01), (("scene", "run", 0.25), 2.25)])
def test_a_moment_is_found_from_the_narration(timing, key, second):
    assert when(timing, key) == pytest.approx(second)


def test_a_cut_lands_on_a_whole_frame(timing):
    key = resolve(timing, [{"when": ("word", "go", "run"), "cut": True}])[0]
    assert key["t"] == timing.time(timing.first_frame(2.51))


def test_keys_out_of_order_are_refused(timing):
    with pytest.raises(ValueError, match="out of order"):
        resolve(timing, [{"when": ("scene", "run")}, {"when": ("scene", "hook")}])


def test_a_cut_holds_the_earlier_key(timing):
    keys = resolve(timing, [{"when": ("scene", "hook")}, {"when": ("scene", "run"), "cut": True}])
    assert around(keys, 1.99)[2] == 0.0 and around(keys, 2.0)[0] is keys[1]


def test_a_track_glides_holds_and_jumps(timing):
    track = Track(timing, [{"when": ("scene", "hook"), "v": 0.0}, {"when": ("scene", "hook", 1.0), "v": 10.0, "hold": True},
                           {"when": ("scene", "run"), "v": 50.0}])
    assert [track.at(t) for t in (-1.0, 0.5, 1.5, 2.0, 9.0)] == [0.0, 5.0, 10.0, 50.0, 50.0]


def test_onto_changes_only_the_named_joints():
    assert poses.onto({"head": (10, 0, 0), "waist": (4, 0, 0)}, {"waist": (8, 0, 0)}, 0.5) == \
        {"head": (10, 0, 0), "waist": (6, 0, 0)}


def test_a_cycle_runs_its_keys_and_back_into_the_first():
    keys = [(0.0, {"knee": (0, 0, 0)}), (0.5, {"knee": (10, 0, 0)})]
    assert [poses.cycle(keys, x)["knee"][0] for x in (0.0, 0.25, 0.5, 0.75, 1.0, 1.25)] == [0, 5, 10, 5, 0, 5]


def test_between_eases_from_key_to_key():
    keys = [{"k": 0.0}, {"k": 1.0}, {"k": 3.0}]
    assert poses.between(keys, -1, "k") == (keys[0], keys[0], 0.0)
    a, b, share = poses.between(keys, 2.0, "k")
    assert (a, b) == (keys[1], keys[2]) and share == pytest.approx(0.5)
    assert poses.between(keys, 9, "k") == (keys[2], keys[2], 0.0)


@pytest.mark.parametrize("direction, turn", [((0, -1), 0), ((1, 0), 90), ((-1, 0), -90), ((1, -1), 45)])
def test_a_figure_turns_to_face_a_direction(direction, turn):
    assert facing_deg(direction) == pytest.approx(turn)


@pytest.mark.parametrize("a, b, way", [((1, 1), (1, 5), (0, 1)), ((0, 0, 9), (-3, 0, 2), (-1, 0)), ((2, 2), (2, 2), (0, 0))])
def test_unit_points_from_one_place_to_another_on_the_ground(a, b, way):
    assert unit(a, b) == pytest.approx(way)


@pytest.mark.parametrize("a, b, k, way", [
    ((1, 0), (0, 1), 0.0, (1, 0)), ((1, 0), (0, 1), 1.0, (0, 1)), ((1, 0), (0, 1), 0.5, (0.7071, 0.7071)),
    ((-0.7071, 0.7071), (-0.7071, -0.7071), 0.5, (-1, 0))])
def test_turn_goes_the_short_way_round(a, b, k, way):
    assert turn(a, b, k) == pytest.approx(way, abs=1e-3)
