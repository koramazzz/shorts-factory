"""The Blender library's ground routes (renderer/blender/lib/path.py)."""
import math
import sys
from pathlib import Path as FsPath

import pytest

sys.path.insert(0, str(FsPath(__file__).resolve().parent.parent / "renderer" / "blender"))

from lib.path import Path  # noqa: E402


def test_a_straight_route_is_walked_by_distance():
    p = Path([(0, 0), (10, 0)])
    assert p.length == pytest.approx(10.0)
    assert p.at(2.5) == pytest.approx([2.5, 0.0])
    assert p.heading(5) == pytest.approx([1.0, 0.0])


def test_the_route_passes_through_every_point():
    pts = [(0, 0), (5, 2), (8, 9), (3, 12)]
    p = Path(pts)
    for q in pts:
        assert min(math.dist(q, s) for s in p.points) < 1e-9


def test_positions_are_held_at_the_ends():
    p = Path([(0, 0), (4, 3)])
    assert p.at(-1) == pytest.approx([0.0, 0.0])
    assert p.at(99) == pytest.approx([4.0, 3.0])


def test_a_curve_is_longer_than_its_chord_and_heads_along_it():
    p = Path([(0, 0), (10, 0), (10, 10)])
    assert p.length > math.dist((0, 0), (10, 10))
    assert p.heading(0.01) == pytest.approx([1.0, 0.0], abs=0.05)
    assert p.heading(p.length - 0.01) == pytest.approx([0.0, 1.0], abs=0.05)


def test_needs_two_points():
    with pytest.raises(ValueError):
        Path([(0, 0)])
