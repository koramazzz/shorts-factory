"""A film of short shots on fixed seconds: each shot says where the camera is, what it looks at and its two lights (a cold one
from behind, a warm one from the front), and a scene's Film acts it out. Shared by the long videos' stories."""
import math

import bpy
from mathutils import Vector

from . import camera, mesh, rig
from .motion import ease, lerp3
from .timing import progress


def shot(id, seconds, eye, look, fov, back, warm, focus=None, on=None, face=None):
    """face: whose face the camera is on, and how far below his eyes the middle of the picture is (m)."""
    return {"id": id, "seconds": seconds, "eye": eye, "look": look, "fov": fov, "back": back, "warm": warm, "focus": focus, "on": on, "face": face}


def on_clock(shots):
    """Give each shot its start and end, one after the other."""
    at = 0.0
    for q in shots:
        q["t"] = (round(at, 3), round(at + q["seconds"], 3)); at += q["seconds"]
    return shots


def blink(s, *times):
    """How far the eyes are shut at second s, blinking at these times."""
    return max(max(0.0, 1.0 - abs(s - t) / 0.09) for t in times)


def spot(name, L):
    data = bpy.data.lights.new(name, "SPOT")
    data.color, data.shadow_soft_size, data.spot_size, data.spot_blend = L["color"], L["sizeM"], math.radians(L["spotDeg"]), 0.6
    return mesh.link(bpy.data.objects.new(name, data))


def aim(lamp, at, target):
    lamp.location = at
    lamp.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def haze(H):
    """A box of thin mist the lights show up in: density, anisotropy, colour, size (m)."""
    mat = bpy.data.materials.new("haze"); mat.use_nodes = True
    tree = mat.node_tree; tree.nodes.clear()
    out, vol = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Density"].default_value, vol.inputs["Anisotropy"].default_value, vol.inputs["Color"].default_value = H["density"], H["anisotropy"], (*H["color"], 1)
    tree.links.new(vol.outputs[0], out.inputs["Volume"])
    x, y, z = H["boxM"]
    mesh.box("haze", (0.0, 0.0, z / 2 + 0.02), (x, y, z), mat)


def dark_world(color, strength):
    w = bpy.data.worlds.new("sky"); w.use_nodes = True
    ground = w.node_tree.nodes["Background"].inputs
    ground["Color"].default_value, ground["Strength"].default_value = (*color, 1), strength
    bpy.context.scene.world = w


class Film:
    """The set, the cast and the camera. A story gives its shots and look (back, warm: colour, sizeM, spotDeg; fStop), builds its
    set, casts its men and plays each shot."""
    shots, look = [], {}

    def __init__(self):
        self.faces = {}                                  # name -> the figure a shot's "face" can be locked to
        self.back, self.warm = spot("back", self.look["back"]), spot("warm", self.look["warm"])
        self.set()
        self.acting = self.cast()
        self.focus = mesh.link(bpy.data.objects.new("focus", None))
        self.cam = camera.create(focus=self.focus, fstop=self.look["fStop"])

    def set(self):
        """Build everything that is not a man."""

    def cast(self):
        """The men who act; returns their figures."""
        return []

    def play(self, sid, s, k, t):
        """Everybody's part in shot sid, s seconds (k of the way) in; returns where the camera's own coordinates start."""
        return (0.0, 0.0, 0.0)

    def air(self, t, at):
        """Whatever floats in the air at second t, round the point at."""

    def update(self, t):
        shot = next(s for s in reversed(self.shots) if t >= s["t"][0])
        k, s = progress(t, *shot["t"]), t - shot["t"][0]
        on = self.play(shot["id"], s, k, t)
        eye, look = ([a + b for a, b in zip(lerp3(*shot[p], ease(k)), on)] for p in ("eye", "look"))
        if shot["face"]:
            who, below = shot["face"]
            focus = self.faces[who].face(); look = (focus[0], focus[1], focus[2] - below)
        else:
            focus = shot["focus"] or look
        camera.aim(self.cam, eye, look, shot["fov"])
        self.focus.location = focus
        self.air(t, lerp3(eye, look, min(1.0, 9.0 / math.dist(eye, look))))
        for lamp, key in ((self.back, "back"), (self.warm, "warm")):
            at, watts = shot[key]
            aim(lamp, [a + b for a, b in zip(at, on)], look); lamp.data.energy = watts

    def targets(self):
        return [(self.cam, ("location", "rotation_euler")), (self.cam.data, ("lens",)), (self.focus, ("location",)), *[(o, ("location", "rotation_euler")) for o in (self.back, self.warm)],
                *[(l.data, ("energy",)) for l in (self.back, self.warm)], *[x for man in self.acting for x in man.targets()]]


OFFSTAGE_CHECKS = (0.01, 0.25, 0.5, 0.75, 0.99)          # where in a shot (shares of it) a man is looked for


def bake(film, timing):
    rig.bake(timing, film.update, film.targets(), cuts=[s["t"][0] for s in film.shots[1:]])
    _send_off(film, timing)


def _send_off(film, timing):
    """Leave the men who wait at the look's "away" out of the shots they are not in: unseen, they would still cost each frame
    most of its time (their meshes are smoothed again for it)."""
    away = film.look["away"]
    for s in film.shots:
        frame = timing.first_frame(s["t"][0])
        if frame >= timing.frames:
            break
        off = {fig: True for fig in film.acting}
        for share in OFFSTAGE_CHECKS:
            film.update(s["t"][0] + share * s["seconds"])
            for fig in off:
                off[fig] &= math.dist(fig.root.location, away) < 1.0
        for fig, gone in off.items():
            for part in fig.root.children_recursive:
                part.hide_render = gone
                part.keyframe_insert("hide_render", frame=frame)
