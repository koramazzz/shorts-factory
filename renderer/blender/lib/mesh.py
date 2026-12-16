"""Mesh builders every kit uses: an object from vertices and faces, round patches of ground, boxes,
flat strips (chalk lines), tapered capsules (limbs) and turned shapes (bats, arrows). Blender coordinates: metres, Z up."""
import math

import bmesh
import bpy
import numpy as np


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_object(name, verts, faces, mat, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = smooth
    mesh.materials.append(mat)
    return link(bpy.data.objects.new(name, mesh))


def disc(name, center, radius, height_at, segments, rings, mat):
    """A round patch of ground round (x, y) whose height comes from height_at(r), r in metres from
    its centre."""
    cx, cy = center
    verts = [(cx, cy, height_at(0.0))]
    for i in range(1, rings + 1):
        r = radius * i / rings
        for j in range(segments):
            a = 2 * math.pi * j / segments
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), height_at(r)))
    faces = [(0, 1 + j, 1 + (j + 1) % segments) for j in range(segments)]
    for i in range(rings - 1):
        o, n = 1 + i * segments, 1 + (i + 1) * segments
        faces += [(o + j, n + j, n + (j + 1) % segments, o + (j + 1) % segments) for j in range(segments)]
    return mesh_object(name, verts, faces, mat)


def box(name, center, size, mat):
    """An axis-aligned box with sharp edges."""
    (cx, cy, cz), (sx, sy, sz) = center, size
    verts = [(cx + dx * sx / 2, cy + dy * sy / 2, cz + dz * sz / 2) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return mesh_object(name, verts, faces, mat, smooth=False)


def strip(name, a, b, width, z, mat):
    """A flat strip (a chalk line) on the ground from point (x, y) a to b, at height z."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * width / 2
    pts = [a - n, b - n, b + n, a + n]
    return mesh_object(name, [(p[0], p[1], z) for p in pts], [(0, 1, 2, 3)], mat, smooth=False)


def prism(name, outline, thickness, mat):
    """A flat shape (outline: (x, y) points, counter-clockwise) raised to a slab of that thickness."""
    n = len(outline)
    verts = [(x, y, z) for z in (0.0, thickness) for x, y in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh_object(name, verts, faces, mat, smooth=False)


def capsule(name, length, r_top, r_bottom, mat, segments=24, cap_rings=6):
    """A tapered capsule hanging from its origin down -Z: round ends of r_top at the origin and
    r_bottom at -length (a limb from its joint)."""
    profile = []                                   # (radius, z) from the bottom tip up to the top tip
    for i in range(cap_rings + 1):
        a = -math.pi / 2 + math.pi / 2 * i / cap_rings
        profile.append((r_bottom * math.cos(a), -length + r_bottom * math.sin(a)))
    for i in range(cap_rings + 1):
        a = math.pi / 2 * i / cap_rings
        profile.append((r_top * math.cos(a), r_top * math.sin(a)))
    rings = [(r, z) for r, z in profile[1:-1]]
    verts = [(0.0, 0.0, profile[0][1])]
    for r, z in rings:
        verts += [(r * math.cos(2 * math.pi * j / segments), r * math.sin(2 * math.pi * j / segments), z)
                  for j in range(segments)]
    verts.append((0.0, 0.0, profile[-1][1]))
    top = len(verts) - 1
    faces = [(0, 1 + (j + 1) % segments, 1 + j) for j in range(segments)]
    for i in range(len(rings) - 1):
        o, n = 1 + i * segments, 1 + (i + 1) * segments
        faces += [(o + j, o + (j + 1) % segments, n + (j + 1) % segments, n + j) for j in range(segments)]
    last = 1 + (len(rings) - 1) * segments
    faces += [(last + j, last + (j + 1) % segments, top) for j in range(segments)]
    return mesh_object(name, verts, faces, mat)


def lathe(name, profile, segments, mat):
    """A shape turned round the Z axis: profile is [(z, radius)] from one end to the other (a radius
    of 0 closes that end)."""
    verts = [(r * math.cos(2 * math.pi * j / segments), r * math.sin(2 * math.pi * j / segments), z)
             for z, r in profile for j in range(segments)]
    faces = [(i * segments + j, i * segments + (j + 1) % segments, (i + 1) * segments + (j + 1) % segments,
              (i + 1) * segments + j) for i in range(len(profile) - 1) for j in range(segments)]
    return mesh_object(name, verts, faces, mat)


def arc(name, center, radius, a0_deg, a1_deg, width, z, mat, segments):
    """A flat painted arc (part of a court circle) round (x, y) from angle a0 to a1 (degrees,
    counter-clockwise from +X), radius to the middle of the line, at height z."""
    cx, cy = center
    verts = []
    for i in range(segments + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / segments)
        for r in (radius - width / 2, radius + width / 2):
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(segments)]
    return mesh_object(name, verts, faces, mat, smooth=False)


def weld(obj, dist=1e-6):
    """Merge coincident vertices (a turned shape's poles)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(obj.data)
    bm.free()
