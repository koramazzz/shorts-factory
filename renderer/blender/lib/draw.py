"""What a scene draws over its set: glowing lines, trails, arrows, lettering and see-through markers."""
import math

import bpy

from . import mesh
from .nodes import material

TEXT = {"sizePerCap": 1.38, "bold": 0.012, "extrudeM": 0.01}      # the built-in font: its size for a cap height of 1, its weight


def glow(name, look):
    """A see-through glowing material from a look {"color", "strength", "alpha"}."""
    def build(g):
        emit = g.node("ShaderNodeEmission", {"Color": tuple(look["color"]) + (1,), "Strength": look["strength"]})
        clear = g.node("ShaderNodeBsdfTransparent")
        mix = g.node("ShaderNodeMixShader", {"Factor": look["alpha"]})
        g.tree.links.new(clear.outputs[0], mix.inputs[1])
        g.tree.links.new(emit.outputs[0], mix.inputs[2])
        return mix

    return material(name, build)


def tube(name, points, radius, mat):
    """A tube along points; reveal() draws it from one share of its length to another."""
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 3
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, q in zip(spline.points, points):
        p.co = (*q, 1.0)
    data.materials.append(mat)
    return mesh.link(bpy.data.objects.new(name, data))


def trail(name, at, seconds, samples, radius, mat):
    """The tube a moving thing leaves behind it: at(s) is where it is after s of its seconds."""
    return tube(name, [at(seconds * i / (samples - 1)) for i in range(samples)], radius, mat)


def reveal(obj, start, end):
    """Show a tube from start to end (shares of its length, 0..1); nothing when they meet."""
    obj.data.bevel_factor_start, obj.data.bevel_factor_end = start, max(end, start)
    obj.scale = (1, 1, 1) if end > start else (0, 0, 0)


def reveal_targets(obj):
    """What reveal() moves, for rig.bake."""
    return [(obj.data, ("bevel_factor_start", "bevel_factor_end")), (obj, ("scale",))]


def sphere(name, radius, mat, rings=24, segments=32):
    profile = [(-radius * math.cos(math.pi * i / rings), radius * math.sin(math.pi * i / rings)) for i in range(rings + 1)]
    return mesh.lathe(name, profile, segments, mat)


def text(name, body, height, at, mat):
    """Upright lettering of cap height `height`, facing -Y, centred on at (x, y, z)."""
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.size, data.align_x, data.align_y = body, height * TEXT["sizePerCap"], "CENTER", "CENTER"
    data.offset, data.extrude = TEXT["bold"] * height, TEXT["extrudeM"]
    data.materials.append(mat)
    obj = mesh.link(bpy.data.objects.new(name, data))
    obj.location, obj.rotation_euler = at, (math.pi / 2, 0.0, 0.0)
    return obj


def arrow(name, length, shaft, head, mat, segments=24):
    """An arrow along +Z from its tail (the origin): a shaft and a cone head (length, radius)."""
    h_len, h_r = head
    body = length - h_len
    return mesh.lathe(name, [(0, 0), (0, shaft), (body, shaft), (body, h_r), (length, 0)], segments, mat)
