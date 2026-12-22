"""Animation by baking: a scene describes its motion as a function of the video second, and bake
calls it on every frame and keys what it moved. Keys are linear, so motion blur follows the real
path between frames.

A target is an object, data block or pose bone, optionally with the properties to key, e.g.
(ball, ["location", "rotation_euler"]); a bare object keys location, rotation and scale, and a
camera's data keys its lens. A pose bone's keys live in its armature object's action.
"""
import bpy

ROTATION = "rotation_euler"
OBJECT_PATHS = ("location", ROTATION, "scale")
CAMERA_PATHS = ("lens",)


def _shortest_turn(block, last):
    """Write the block's rotation as the angles nearest its last ones (179 then 181 degrees, not -179):
    otherwise it would spin all the way round between two frames, and motion blur shows it."""
    now = block.rotation_euler.copy()
    if last is not None:
        now.make_compatible(last)
        block.rotation_euler = now
    return now


def _paths(target):
    if isinstance(target, tuple):
        return target
    if isinstance(target, bpy.types.Camera):
        return target, CAMERA_PATHS
    return target, OBJECT_PATHS


def bake(timing, update, targets, cuts=()):
    """update(t) poses the scene for video second t; every frame of the video gets keyed.

    cuts: video seconds where the picture cuts to a new shot; the new shot starts on the first
    frame at or after the cut. Motion blur samples between frames, so across a cut it would smear
    the two shots together: the last frame before a cut holds its pose, and the new shot's pose is
    keyed half a frame later."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, timing.frames - 1
    keyed = [_paths(t) for t in targets]
    cut_frames = {timing.first_frame(c) for c in cuts if 0 < timing.first_frame(c) < timing.frames}

    turned = {}                                          # each block's last keyed rotation

    def key(frame, t):
        update(t)
        for i, (block, paths) in enumerate(keyed):
            for path in paths:
                if path == ROTATION:
                    turned[i] = _shortest_turn(block, turned.get(i))
                block.keyframe_insert(path, frame=frame)

    for f in range(timing.frames):
        key(f, timing.time(f))
        if f + 1 in cut_frames:
            key(f + 0.5, timing.time(f + 1))
    owners = {block.id_data.as_pointer(): block.id_data for block, _ in keyed}
    for owner in owners.values():
        linear(owner)
        hold(owner, [f - 1 for f in cut_frames])


def _fcurves(action):
    if hasattr(action, "fcurves") and len(action.fcurves):
        return action.fcurves
    # layered actions (Blender 4.4+): fcurves live in channelbags of each strip
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def _keys(block):
    action = block.animation_data.action if block.animation_data else None
    return [k for curves in _fcurves(action) for k in curves.keyframe_points] if action else []


def linear(block):
    for k in _keys(block):
        k.interpolation = "LINEAR"


def hold(block, frames):
    """Keys on these frames keep their value until the next key (no blend toward it)."""
    held = set(frames)
    for k in _keys(block):
        if k.co[0] in held:
            k.interpolation = "CONSTANT"
