"""Animation by baking: a scene describes its motion as a function of the video second, and bake
calls it on every frame and keys what it moved. Keys are linear, so motion blur follows the real
path between frames.

A target is an object or data block, optionally with the properties to key, e.g.
(ball, ["location", "rotation_euler"]); a bare object keys location, rotation and scale, and a
camera's data keys its lens.
"""
import bpy

OBJECT_PATHS = ("location", "rotation_euler", "scale")
CAMERA_PATHS = ("lens",)


def _paths(target):
    if isinstance(target, tuple):
        return target
    if isinstance(target, bpy.types.Camera):
        return target, CAMERA_PATHS
    return target, OBJECT_PATHS


def bake(timing, update, targets):
    """update(t) poses the scene for video second t; every frame of the video gets keyed."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, timing.frames - 1
    keyed = [_paths(t) for t in targets]
    for f in range(timing.frames):
        update(timing.time(f))
        for block, paths in keyed:
            for path in paths:
                block.keyframe_insert(path, frame=f)
    for block, _ in keyed:
        linear(block)


def _fcurves(action):
    if hasattr(action, "fcurves") and len(action.fcurves):
        return action.fcurves
    # layered actions (Blender 4.4+): fcurves live in channelbags of each strip
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def linear(block):
    action = block.animation_data.action if block.animation_data else None
    if action is None:
        return
    for curves in _fcurves(action):
        for k in curves.keyframe_points:
            k.interpolation = "LINEAR"
