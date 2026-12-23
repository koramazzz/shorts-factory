"""Light rigs. Stadium day: a clear physical sky with the sun as one warm lamp. Stadium evening: a physical dusk sky low behind the stands for the ambient and the
glow on the horizon, and the floodlights as a few soft, high, warm-white sun lamps from round the
field. Overcast: a grey winter sky. Indoor arena: a dark hall lit by a grid of soft rectangular lamps hung over the floor.
Azimuth 0 puts a lamp on the -Y side of the scene (behind home plate in the baseball kit),
shining toward +Y; azimuths turn counter-clockwise seen from above."""
import math

import bpy
from mathutils import Vector

LOOK = {
    "sky": {"type": "MULTIPLE_SCATTERING", "sunRotationDeg": 200.0},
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
    "sunElevationDeg": 1.5, "skyStrength": 0.22, "sunDisc": True,
}
STADIUM_DAY = {
    "floods": [{"azimuthDeg": 105, "elevationDeg": 46, "strength": 4.4}],       # the sun
    "floodColor": (1.0, 0.95, 0.87),
    "sunElevationDeg": 48.0, "skyStrength": 0.09, "sunDisc": False,
}


def world(sun_elevation_deg, strength, sun_disc):
    S = LOOK["sky"]
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = S["type"]
    sky.sun_elevation = math.radians(sun_elevation_deg)
    sky.sun_disc = sun_disc
    sky.sun_rotation = math.radians(S["sunRotationDeg"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(sky.outputs[0], bg.inputs["Color"])
    bpy.context.scene.world = w


def floodlights(floods, color):
    """Sun lamps from round the field; returns them."""
    lamps = []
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
        lamps.append(obj)
    return lamps


def stadium_evening(rig=STADIUM_EVENING):
    """The look-test light: pass a modified copy of STADIUM_EVENING to move or dim the floods.
    Returns the lamps."""
    world(rig["sunElevationDeg"], rig["skyStrength"], rig["sunDisc"])
    return floodlights(rig["floods"], rig["floodColor"])


def stadium_day(rig=STADIUM_DAY):
    """A clear afternoon over an open stadium."""
    return stadium_evening(rig)


OVERCAST = {
    "sky": (0.50, 0.54, 0.60), "skyStrength": 1.15, "floodColor": (0.92, 0.96, 1.0), "floodAngleDeg": 70.0,
    "floods": [{"azimuthDeg": 40, "elevationDeg": 62, "strength": 1.7}],
}


def _plain_world(name, color, strength):
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*color, 1.0), strength
    bpy.context.scene.world = w


def overcast(rig=OVERCAST):
    """A grey winter day: an even cloudy sky, and one very soft lamp for the shadows' direction."""
    _plain_world("clouds", rig["sky"], rig["skyStrength"])
    lamps = floodlights(rig["floods"], rig["floodColor"])
    for lamp in lamps:
        lamp.data.angle = math.radians(rig["floodAngleDeg"])
    return lamps


INDOOR_ARENA = {
    "world": (0.004, 0.004, 0.005), "worldStrength": 1.0,
    "lamps": {"grid": (3, 4), "spacingM": (7.0, 8.0), "heightM": 13.0, "sizeM": (3.0, 1.6), "watts": 1100.0},
    "color": (1.0, 0.93, 0.82),
}


def indoor_arena(rig=INDOOR_ARENA):
    """Overhead lamps in a grid centred over the origin, shining straight down; pass a modified copy
    of INDOOR_ARENA to change the grid, height or power."""
    _plain_world("hall", rig["world"], rig["worldStrength"])
    L = rig["lamps"]
    (nx, ny), (sx, sy) = L["grid"], L["spacingM"]
    lamps = []
    for i in range(nx):
        for j in range(ny):
            lamp = bpy.data.lights.new(f"arena lamp {i} {j}", "AREA")
            lamp.shape = "RECTANGLE"
            lamp.size, lamp.size_y = L["sizeM"]
            lamp.energy = L["watts"]
            lamp.color = rig["color"]
            obj = bpy.data.objects.new(lamp.name, lamp)
            obj.location = ((i - (nx - 1) / 2) * sx, (j - (ny - 1) / 2) * sy, L["heightM"])
            bpy.context.scene.collection.objects.link(obj)
            lamps.append(obj)
    return lamps
