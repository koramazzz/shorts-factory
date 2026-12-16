"""Mesh sculpting on plain arrays (numpy, no bpy): smoothing that does not shrink, vertex normals,
the open edges of a face set, and garments draped over a body. Meshes are vertices (n, 3) and
faces as rows of vertex indices (quads)."""
import numpy as np


def adjacency(n, faces):
    """Each vertex's neighbours along the faces' edges, as (neighbours, start): vertex i's
    neighbours are neighbours[start[i]:start[i + 1]]."""
    f = np.asarray(faces)
    a = f.reshape(-1)
    b = np.roll(f, -1, axis=1).reshape(-1)
    pairs = np.unique(np.concatenate([np.stack([a, b], 1), np.stack([b, a], 1)]), axis=0)
    start = np.searchsorted(pairs[:, 0], np.arange(n + 1))
    return pairs[:, 1], start


def _neighbour_mean(v, nbr, start):
    counts = np.diff(start)
    owner = np.repeat(np.arange(len(v)), counts)
    mean = np.zeros_like(v)
    np.add.at(mean, owner, v[nbr])
    return mean / np.maximum(counts, 1)[:, None]


def taubin(verts, faces, strength, iterations, lam=0.5, mu=-0.53):
    """Smooths a mesh without shrinking it (Taubin's lambda/mu steps); strength (per vertex, 0..1)
    scales how far each vertex moves: 0 stays put."""
    nbr, start = adjacency(len(verts), faces)
    v = np.array(verts, dtype=float)
    s = np.asarray(strength, dtype=float).reshape(-1, 1)
    for _ in range(iterations):
        for k in (lam, mu):
            v = v + k * s * (_neighbour_mean(v, nbr, start) - v)
    return v


def vertex_normals(verts, faces):
    """Area-weighted unit normals at the vertices of a mesh of quads."""
    v, f = np.asarray(verts, dtype=float), np.asarray(faces)
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) + np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 0])
    n = np.zeros_like(v)
    for corner in range(f.shape[1]):
        np.add.at(n, f[:, corner], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def boundary(faces):
    """The open edges of a face set: each border vertex and its neighbours along the border."""
    f = np.asarray(faces)
    edges = np.sort(np.stack([f.reshape(-1), np.roll(f, -1, axis=1).reshape(-1)], 1), axis=1)
    unique, count = np.unique(edges, axis=0, return_counts=True)
    nbrs = {}
    for a, b in unique[count == 1]:
        nbrs.setdefault(int(a), []).append(int(b))
        nbrs.setdefault(int(b), []).append(int(a))
    return nbrs


def drape(verts, normals, faces, chosen, offset, iterations, min_gap):
    """A garment over a body: the chosen vertices pushed out along their normals by offset (metres,
    or one per vertex), relaxed like cloth (smoothing along the normals only, so it bridges hollows
    without sliding over the body and the body's weights still fit), its hems relaxed along
    themselves into clean lines, and kept at least min_gap off the body. faces are the garment's."""
    off = np.asarray(offset, dtype=float).reshape(-1, 1) if np.ndim(offset) else offset
    v = np.asarray(verts, dtype=float) + normals * off
    nbr, start = adjacency(len(verts), faces)
    edge = boundary(faces)
    inner = chosen.copy()
    inner[list(edge)] = False
    hem = np.array(list(edge), dtype=int)
    hem_nbrs = [edge[i] for i in hem]
    for _ in range(iterations):
        step = _neighbour_mean(v, nbr, start)[inner] - v[inner]
        v[inner] += 0.5 * normals[inner] * np.einsum("ij,ij->i", step, normals[inner])[:, None]
        if len(hem):
            v[hem] += 0.5 * (np.array([v[n].mean(axis=0) for n in hem_nbrs]) - v[hem])
        gap = np.einsum("ij,ij->i", v - verts, normals)
        low = chosen & (gap < min_gap)
        v[low] += normals[low] * (min_gap - gap[low])[:, None]
    return v


def inside(chosen, faces, rings):
    """chosen less the vertices within rings edges of its border: what a garment over it hides
    for sure."""
    f = np.asarray(faces)
    covered = f[np.all(chosen[f], axis=1)]
    near = np.zeros(len(chosen), bool)
    near[list(boundary(covered))] = True
    for _ in range(rings):
        near[f[np.any(near[f], axis=1)].reshape(-1)] = True
    return chosen & ~near
