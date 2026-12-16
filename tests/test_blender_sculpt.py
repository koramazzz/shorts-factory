"""Mesh sculpting on arrays (renderer/blender/lib/sculpt.py) and the figure asset's bake tool
(renderer/blender/tools/bake_figure.py): pure numpy, no Blender."""
import sys
from pathlib import Path

import numpy as np
import pytest

BLENDER = Path(__file__).resolve().parent.parent / "renderer" / "blender"
sys.path.insert(0, str(BLENDER))
sys.path.insert(0, str(BLENDER / "tools"))

import bake_figure  # noqa: E402
from lib import sculpt  # noqa: E402


def grid(n, bump=0.0):
    """An n x n grid of quads on the XY plane, metre spacing, its middle vertex raised by bump."""
    xs = np.arange(n + 1, dtype=float)
    verts = np.array([(x, y, 0.0) for y in xs for x in xs])
    verts[(n // 2) * (n + 1) + n // 2, 2] = bump
    faces = np.array([(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
                      for j in range(n) for i in range(n)])
    return verts, faces


def test_adjacency_lists_each_vertex_s_edge_neighbours():
    nbr, start = sculpt.adjacency(4, [(0, 1, 2, 3)])
    assert sorted(nbr[start[0]:start[1]]) == [1, 3] and sorted(nbr[start[2]:start[3]]) == [1, 3]


def test_vertex_normals_of_a_flat_grid_point_up():
    v, f = grid(3)
    assert sculpt.vertex_normals(v, f) == pytest.approx(np.tile([0.0, 0.0, 1.0], (len(v), 1)))


def test_boundary_finds_the_open_edges_round_a_patch():
    v, f = grid(2)
    edge = sculpt.boundary(f)
    assert sorted(edge) == [0, 1, 2, 3, 5, 6, 7, 8]                # all but the middle vertex
    assert sorted(edge[0]) == [1, 3]


def test_taubin_smooths_a_bump_without_moving_pinned_vertices():
    v, f = grid(6, bump=1.0)
    mid = 3 * 7 + 3
    smooth = sculpt.taubin(v, f, np.ones(len(v)), 10)
    assert smooth[mid, 2] < 0.5
    pinned = sculpt.taubin(v, f, np.zeros(len(v)), 10)
    assert pinned == pytest.approx(v)


def test_taubin_does_not_shrink_a_flat_patch():
    v, f = grid(4)
    assert sculpt.taubin(v, f, np.ones(len(v)), 20)[:, 2] == pytest.approx(0.0)


def test_drape_stands_off_the_body_and_bridges_hollows():
    v, f = grid(6, bump=-0.3)                                      # a dent in the middle
    n = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    chosen = np.ones(len(v), bool)
    out = sculpt.drape(v, n, f, chosen, 0.05, 30, 0.01)
    gap = out[:, 2] - v[:, 2]
    assert gap.min() >= 0.01 - 1e-9                                # never closer than min_gap
    mid = 3 * 7 + 3
    assert out[mid, 2] > v[mid, 2] + 0.2                           # the cloth spans the dent


def test_drape_takes_an_offset_per_vertex():
    v, f = grid(2)
    n = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    offset = np.linspace(0.01, 0.09, len(v))
    out = sculpt.drape(v, n, f, np.ones(len(v), bool), offset, 0, 0.0)
    assert out[:, 2] == pytest.approx(offset)


def test_inside_drops_the_rings_along_a_garments_edge():
    v, f = grid(6)
    chosen = np.ones(len(v), bool)
    hidden = sculpt.inside(chosen, f, 1)
    border = sculpt.boundary(f)
    assert not hidden[list(border)].any()
    assert hidden[3 * 7 + 3] and hidden.sum() == 3 * 3             # the middle 3 x 3 stay hidden


@pytest.mark.parametrize("value", [0.0, 0.3, 0.5, 0.8, 1.0])
def test_macro_targets_split_each_slider_like_makehuman(value, tmp_path):
    pairs = bake_figure.macro_targets(tmp_path, {"muscle": value, "weight": 0.5, "height": 0.5, "proportions": 1.0})
    universal = sum(k for p, k in pairs if p.name.startswith("universal"))
    races = sum(k for p, k in pairs if p.name.endswith("-male-young.target"))
    assert universal == pytest.approx(1.0) and races == pytest.approx(1.0)
    assert not [p for p, _ in pairs if p.parent.name == "height"]      # an average height adds none


def test_bones_fold_into_the_body_skeleton():
    assert bake_figure.kept("upperarm01.L") and bake_figure.kept("head") and bake_figure.kept("spine03")
    assert not bake_figure.kept("jaw") and not bake_figure.kept("toe1-1.L") and not bake_figure.kept("pelvis.L")
    assert bake_figure.region_of("lowerarm02.R") == "arm" and bake_figure.region_of("oris01") == "head"


def test_the_shipped_asset_is_a_whole_body():
    d = np.load(BLENDER / "assets" / "figure" / "body.npz")
    assert d["verts"][:, 2].min() == pytest.approx(0.0, abs=1e-3) and d["verts"][:, 2].max() == pytest.approx(1.0, abs=1e-3)
    assert d["faces"].max() < len(d["verts"]) and d["faces"].shape[1] == 4
    total = np.zeros(len(d["verts"]))
    np.add.at(total, d["weight_keys"][:, 0], d["weight_values"])
    assert total == pytest.approx(1.0, abs=0.1)     # every vertex weighted (MakeHuman sums near 1; Blender normalises)
    assert (d["bone_parent"] < len(d["bone_names"])).all() and (d["bone_parent"] == -1).sum() == 1
