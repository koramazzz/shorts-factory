"""A physical camera held upright (a full-frame sensor on its side, so depth of field looks like a
real lens) and a helper to point it: eye position, aim point and vertical field of view."""
import math

import bpy
from mathutils import Vector

LOOK = {"sensorHeightMm": 36.0, "clipM": (0.02, 1000.0)}


def create(focus=None, fstop=None):
    """The scene's camera. With a focus object and an f-stop it has depth of field."""
    data = bpy.data.cameras.new("camera")
    data.sensor_fit = "VERTICAL"
    data.sensor_height = LOOK["sensorHeightMm"]
    data.clip_start, data.clip_end = LOOK["clipM"]
    if focus is not None and fstop is not None:
        data.dof.use_dof = True
        data.dof.focus_object = focus
        data.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new("camera", data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def aim(cam, eye, target, fov_deg):
    """Put the camera at eye, looking at target, with this vertical field of view."""
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = cam.data.sensor_height / 2 / math.tan(math.radians(fov_deg) / 2)
