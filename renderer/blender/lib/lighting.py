"""Light rigs. Stadium evening: a physical dusk sky low behind the stands for the ambient and the
glow on the horizon, and the floodlights as a few soft, high, warm-white sun lamps from round the
field. Azimuth 0 puts a lamp on the -Y side of the scene (behind home plate in the baseball kit),
shining toward +Y; azimuths turn counter-clockwise seen from above."""
import math

import bpy
from mathutils import Vector

LOOK = {
    "sky": {"type": "MULTIPLE_SCATTERING", "sunRotationDeg": 200.0, "strength": 0.22},
    "floodAngleDeg": 6.0,
}

STADIUM_EVENING = {
    "floods": [
        {"azimuthDeg": -150, "elevationDeg": 42, "strength": 1.1},
        {"azimuthDeg": 150, "elevationDeg": 46, "strength": 0.8},
        {"azimuthDeg": -35, "elevationDeg": 38, "strength": 0.9},
        {"azimuthDeg": 40, "elevationDeg": 35, "strength": 0.6},
    ],
    "floodColor": (1.0, 0.94, 0.86),
    "sunElevationDeg": 1.5,
}


def world(sun_elevation_deg):
    S = LOOK["sky"]
    w = bpy.data.worlds.new("dusk")
    w.use_nodes = True
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = S["type"]
    sky.sun_elevation = math.radians(sun_elevation_deg)
    sky.sun_rotation = math.radians(S["sunRotationDeg"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = S["strength"]
    nt.links.new(sky.outputs[0], bg.inputs["Color"])
    bpy.context.scene.world = w


def floodlights(floods, color):
    for i, f in enumerate(floods):
        lamp = bpy.data.lights.new(f"flood {i}", "SUN")
        lamp.energy = f["strength"]
        lamp.color = color
        lamp.angle = math.radians(LOOK["floodAngleDeg"])
        obj = bpy.data.objects.new(lamp.name, lamp)
        a, e = math.radians(f["azimuthDeg"]), math.radians(f["elevationDeg"])
        towards_light = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        obj.rotation_euler = (-towards_light).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(obj)


def stadium_evening(rig=STADIUM_EVENING):
    """The look-test light: pass a modified copy of STADIUM_EVENING to move or dim the floods."""
    world(rig["sunElevationDeg"])
    floodlights(rig["floods"], rig["floodColor"])
