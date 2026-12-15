"""Keys the ball and the camera on every frame from the Shot model; linear between frames so motion
blur follows the real path."""
import math

import bpy
from mathutils import Vector

from field import B


def _linear(obj):
    action = obj.animation_data.action if obj.animation_data else None
    if action is None:
        return
    for curves in _fcurves(action):
        for k in curves.keyframe_points:
            k.interpolation = "LINEAR"


def _fcurves(action):
    if hasattr(action, "fcurves") and len(action.fcurves):
        return action.fcurves
    # layered actions (Blender 4.4+): fcurves live in channelbags of each strip
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def animate(shot, ball, camera):
    v = shot.d["video"]
    fps, frames = v["fps"], int(round(v["seconds"] * v["fps"]))
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, frames - 1
    scene.render.fps = fps
    ball.rotation_mode = "AXIS_ANGLE"
    sensor = camera.data.sensor_height
    for f in range(frames):
        t = f / fps
        ball.location = B(*shot.ball(t))
        ax = B(*shot.spin_axis)
        ball.rotation_axis_angle = (shot.spin_angle(t), *ax)
        ball.keyframe_insert("location", frame=f)
        ball.keyframe_insert("rotation_axis_angle", frame=f)
        eye, aim, fov = shot.camera(t)
        camera.location = B(*eye)
        camera.rotation_euler = (Vector(B(*aim)) - Vector(B(*eye))).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = sensor / 2 / math.tan(math.radians(fov) / 2)
        camera.keyframe_insert("location", frame=f)
        camera.keyframe_insert("rotation_euler", frame=f)
        camera.data.keyframe_insert("lens", frame=f)
    for o in (ball, camera, camera.data):
        _linear(o)


def camera(shot, focus):
    data = bpy.data.cameras.new("camera")
    data.sensor_fit = "VERTICAL"
    data.sensor_height = 36.0          # a full-frame camera held upright: depth of field like a real one
    data.clip_start, data.clip_end = 0.02, 1000
    data.dof.use_dof = True
    data.dof.focus_object = focus
    data.dof.aperture_fstop = shot.d["camera"]["fStop"]
    cam = bpy.data.objects.new("camera", data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam
