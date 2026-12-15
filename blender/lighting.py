"""Stadium-evening light: a physical dusk sky low behind the stands for the ambient and the glow on
the horizon, and the floodlights as a few soft, high, warm-white sun lamps from round the field."""
import math

import bpy
from mathutils import Vector

LOOK = {
    "sky": {"type": "MULTIPLE_SCATTERING", "sunRotationDeg": 200.0, "strength": 0.22},
    "floodAngleDeg": 6.0,
}


def world(light):
    S = LOOK["sky"]
    w = bpy.data.worlds.new("dusk")
    w.use_nodes = True
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = S["type"]
    sky.sun_elevation = math.radians(light["sunElevationDeg"])
    sky.sun_rotation = math.radians(S["sunRotationDeg"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = S["strength"]
    nt.links.new(sky.outputs[0], bg.inputs["Color"])
    bpy.context.scene.world = w


def floodlights(light):
    """shot.json light.floods: azimuth 0 looks from the mound toward the plate (Blender's -Y)."""
    for i, f in enumerate(light["floods"]):
        az, el = f["azimuthDeg"], f["elevationDeg"]
        lamp = bpy.data.lights.new(f"flood {i}", "SUN")
        lamp.energy = f["strength"]
        lamp.color = light["floodColor"]
        lamp.angle = math.radians(LOOK["floodAngleDeg"])
        obj = bpy.data.objects.new(lamp.name, lamp)
        a, e = math.radians(az), math.radians(el)
        towards_light = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        obj.rotation_euler = (-towards_light).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(obj)


def build(light):
    world(light)
    floodlights(light)
