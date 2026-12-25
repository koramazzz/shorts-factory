"""The generic, faceless figure for recreating sports moments without anyone's likeness: look B
("Stilize"), a body sculpted in satin vinyl with a smooth egg for a head (no face), in a kit of the
same vinyl (its tint set per figure: never team colours, numbers or logos) and gear in one glossy
accent colour. The body is the baked MakeHuman asset (assets/figure, CC0) on a real armature, so it
bends like a body; poses are joint rotations (see skeleton.py and poses.py), keyed on the
armature's pose bones every frame by rig.bake.

The figure stands on its origin facing -Y (facing_deg turns it counter-clockwise). Its outfit
(jersey and pants) is a pair of garment shells draped over the body; sports kits pick an outfit
and add their gear with gear.py."""
import json
import math
from functools import lru_cache
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

from . import mesh, sculpt
from .nodes import material
from .person import Person
from .skeleton import RIG, Skeleton

ASSET = Path(__file__).resolve().parent.parent / "assets" / "figure" / "body.npz"

LOOK = {   # lengths are fractions of standing height; colours linear RGB
    "vinyl": {"color": (0.62, 0.61, 0.58), "rough": 0.36, "coat": 0.25, "sss": 0.05},
    "accent": {"color": (0.035, 0.04, 0.05), "rough": 0.22, "coat": 1.0},
    "subsurf": 1,
    "egg": {"radii": (0.0443, 0.0541, 0.0638), "chin": 1.3, "lift": 0.0032, "rings": 22, "segments": 48},
    "shoe": {"grow": 1.07, "voxel": 0.0027, "smooth": 12},
    "ownNeck": {"fromZ": 0.80, "halfX": 0.085},   # with a person's face, the body here is his own skin
    "hide": 2,                  # body faces this many edges inside a garment's edge are left out
    # the default outfit: a short-sleeved jersey and pants to just below the knee
    "outfit": {
        "jersey": {"from": 0.532, "sleeve": 0.42, "collarDrop": 0.016, "offset": 0.0162, "smooth": 160,
                   "gap": 0.0038, "folds": (0.0024, 16.7), "solid": 0.0016},
        "pants": {"top": 0.573, "hem": 0.225, "offset": 0.0141, "smooth": 50, "gap": 0.0054,
                  "folds": (0.0032, 14.8), "solid": 0.0016},
    },
}


def vinyl(name, color=None, key="vinyl"):
    L = {**LOOK[key], **({"color": tuple(color)} if color is not None else {})}
    return material(name, lambda g: g.principled(Base_Color=tuple(L["color"]) + (1,), Roughness=L["rough"],
                                                 Coat_Weight=L.get("coat", 0.0), Subsurface_Weight=L.get("sss", 0.0)))


@lru_cache(maxsize=1)
def body():
    """The baked body (unit height) and what every figure derives from it once."""
    d = dict(np.load(ASSET))
    names = [str(n) for n in d["region_names"]]
    d["regions"] = {n: d["region"] == i for i, n in enumerate(names)}
    d["normals"] = sculpt.vertex_normals(d["verts"], d["faces"])
    d["bone_names"] = [str(n) for n in d["bone_names"]]
    return d


def arm_share(d):
    """For each vertex, how far along its arm it is (shoulder 0 .. wrist 1)."""
    v, t = d["verts"], np.zeros(len(d["verts"]))
    head = dict(zip(d["bone_names"], d["bone_head"]))
    for S in RIG["sides"].values():
        s, w = head[f"upperarm01{S}"], head[f"wrist{S}"]
        on = np.sign(v[:, 0]) == np.sign(s[0])
        t[on] = ((v[on] - s) @ (w - s)) / np.dot(w - s, w - s)
    return t


def garment_masks(outfit):
    """Which body vertices each garment of an outfit covers."""
    d = body()
    R, z = d["regions"], d["verts"][:, 2]
    head = dict(zip(d["bone_names"], d["bone_head"]))
    out = {}
    if "jersey" in outfit:
        J, t = outfit["jersey"], arm_share(d)
        collar = head["neck01"][2] - J["collarDrop"]
        torso = R["torso"] & (z > J["from"])
        if "armhole" in J:
            torso &= np.abs(d["verts"][:, 0]) < J["armhole"]
        out["jersey"] = torso | (R["arm"] & (t < J["sleeve"])) | (R["neck"] & (z < collar))
    if "pants" in outfit:
        P = outfit["pants"]
        out["pants"] = (R["torso"] | R["leg"]) & (z < P["top"]) & (z > P["hem"])
    return out


def _offset(garment, verts):
    """How far a garment stands off the body: its offset, plus "pads" (if any) growing from their
    "from" height to their "to" height (shoulder pads under a jersey) and above it from nothing at
    the neck outwards ("neckX": from, to), plus "loose" (if any) shrinking from its "from" height to
    its "to" height (a jersey that hangs from the chest instead of hugging the waist)."""
    z, out = verts[:, 2], np.full(len(verts), garment["offset"])
    if "pads" in garment:
        P = garment["pads"]
        share = np.clip((z - P["from"]) / (P["to"] - P["from"]), 0.0, 1.0)
        if "neckX" in P:
            a, b = P["neckX"]
            share = np.where(z > P["to"], share * np.clip((np.abs(verts[:, 0]) - a) / (b - a), 0.0, 1.0), share)
        out += P["extra"] * share
    if "loose" in garment:
        L = garment["loose"]
        out += L["extra"] * (1.0 - np.clip((z - L["from"]) / (L["to"] - L["from"]), 0.0, 1.0))
    return out


@lru_cache(maxsize=None)
def _outfit(key):
    """(garment name -> (vertex mask, draped unit-height vertices)), and the body faces left showing."""
    outfit = json.loads(key)
    d = body()
    faces, masks = d["faces"], garment_masks(outfit)
    shells = {}
    for name, chosen in masks.items():
        G = outfit[name]
        gfaces = faces[np.all(chosen[faces], axis=1)]
        v = sculpt.drape(d["verts"], d["normals"], gfaces, chosen, _offset(G, d["verts"]), G["smooth"], G["gap"])
        amp, scale = G["folds"]
        for i in np.flatnonzero(chosen):
            v[i] += d["normals"][i] * amp * noise.noise(Vector(v[i] * scale * np.array((1.0, 1.0, 0.35))))
        shells[name] = (chosen, v, gfaces)
    hidden = d["regions"]["head"] | d["regions"]["foot"]
    for chosen in masks.values():
        hidden |= sculpt.inside(chosen, faces, LOOK["hide"])
    showing = faces[~np.all(hidden[faces], axis=1)]
    return shells, showing


class Figure:
    def __init__(self, name="figure", height=1.85, kit=None, location=(0.0, 0.0, 0.0), facing_deg=0.0,
                 outfit=None, accent=None, person=None, tints=None):
        """kit: the garments' vinyl tint (default: the body's own vinyl); accent: the gear's colour; person: whose
        real face (and clothes, if they have any) he wears instead of the plain head (see person.py)."""
        self.name, self.h = name, height
        d = body()
        self.mats = {"vinyl": vinyl(f"{name} vinyl"), "kit": vinyl(f"{name} kit", kit),
                     "accent": vinyl(f"{name} accent", accent, "accent")}
        self.skeleton = Skeleton(d["bone_names"], d["bone_head"] * height, d["bone_parent"])
        self.root = self._armature()
        self.keyed = [b for b in d["bone_names"] if b in self.skeleton.drive or b in self.skeleton.curls]
        self._last = {}
        self.person = Person(self, person, tints) if person else None
        if person and self.person.dressed:
            self.head = self.person.parts["skin"]
            self.place(location, facing_deg)
            self.pose({})
            return
        shells, showing = _outfit(json.dumps(outfit or LOOK["outfit"], sort_keys=True))
        if person:                                       # his own neck shows, not the plain one
            own = (d["verts"][:, 2] > LOOK["ownNeck"]["fromZ"]) & (np.abs(d["verts"][:, 0]) < LOOK["ownNeck"]["halfX"])
            showing = showing[~np.all(own[showing], axis=1)]
        if not (person and self.person.bare):            # else his own arms and legs show
            self._skin(f"{name} body", d["verts"], showing, self.mats["vinyl"])
        for garment, (chosen, verts, gfaces) in shells.items():
            self._garment(garment, verts, gfaces, outfit or LOOK["outfit"])
        for side in RIG["sides"].values():
            self._shoe(side)
        if person:
            self.head = self.person.parts["skin"]
        else:
            self._egg()
        self.place(location, facing_deg)
        self.pose({})

    # ---- construction ----
    def _armature(self):
        d, h = body(), self.h
        data = bpy.data.armatures.new(self.name)
        arm = mesh.link(bpy.data.objects.new(self.name, data))
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        for name, head, tail, roll in zip(d["bone_names"], d["bone_head"], d["bone_tail"], d["bone_roll"]):
            eb = data.edit_bones.new(name)
            eb.head, eb.tail = Vector(head * h), Vector(tail * h)
            if (eb.tail - eb.head).length < 1e-5:
                eb.tail = eb.head + Vector((0.0, 0.0, 0.01))
            if np.any(roll):
                eb.align_roll(Vector(roll))
        for name, p in zip(d["bone_names"], d["bone_parent"]):
            if p >= 0:
                data.edit_bones[name].parent = data.edit_bones[d["bone_names"][p]]
        bpy.ops.object.mode_set(mode="OBJECT")
        arm.rotation_mode = "XYZ"
        self.bone_frames = {b.name: b.matrix_local.to_3x3() for b in data.bones}
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        return arm

    def _skin(self, name, verts, faces, mat):
        """A mesh on the armature from unit-height body vertices (all of them, in the body's order)
        and the faces to show; the body's weights follow the vertices."""
        d = body()
        used = np.unique(faces)
        new = np.full(len(verts), -1)
        new[used] = np.arange(len(used))
        obj = mesh.mesh_object(name, verts[used] * self.h, new[faces].tolist(), mat)
        j, b = d["weight_keys"][:, 0], d["weight_keys"][:, 1]
        keep = new[j] >= 0
        for bone in np.unique(b[keep]):
            group = obj.vertex_groups.new(name=d["bone_names"][bone])
            sel = keep & (b == bone)
            w = np.round(d["weight_values"][sel], 3)
            for value in np.unique(w):
                group.add(new[j[sel][w == value]].tolist(), float(value), "REPLACE")
        mod = obj.modifiers.new("skeleton", "ARMATURE")
        mod.object = self.root
        obj.parent = self.root
        self._subsurf(obj, LOOK["subsurf"])
        return obj

    def _garment(self, name, verts, faces, outfit):
        obj = self._skin(f"{self.name} {name}", verts, faces, self.mats["kit"])
        s = obj.modifiers.new("thickness", "SOLIDIFY")
        s.thickness, s.offset = outfit[name]["solid"] * self.h, -1.0
        obj.modifiers.move(obj.modifiers.find("thickness"), 1)
        return obj

    @staticmethod
    def _subsurf(obj, levels):
        if not levels:
            return
        sub = obj.modifiers.new("smooth", "SUBSURF")
        sub.levels = sub.render_levels = levels

    def _shoe(self, side):
        """A shoe over one foot: the foot's hull grown a little, remeshed smooth, carried by the foot."""
        C, d = LOOK["shoe"], body()
        foot = d["verts"][d["regions"]["foot"] & (np.sign(d["verts"][:, 0]) == (1 if side == ".L" else -1))] * self.h
        centre = foot.mean(axis=0)
        bm = bmesh.new()
        for p in foot:
            bm.verts.new(centre + (p - centre) * C["grow"])
        bmesh.ops.convex_hull(bm, input=bm.verts)
        me = bpy.data.meshes.new(f"{self.name} shoe{side}")
        bm.to_mesh(me)
        bm.free()
        obj = mesh.link(bpy.data.objects.new(me.name, me))
        me.materials.append(self.mats["accent"])
        rm = obj.modifiers.new("remesh", "REMESH")
        rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", C["voxel"] * self.h, True
        sm = obj.modifiers.new("smooth", "SMOOTH")
        sm.factor, sm.iterations = 1.0, C["smooth"]
        self._apply_modifiers(obj)
        self.hang(obj, f"foot{side}")

    def _egg(self):
        """A smooth egg for a head: no face, no ears; its lower half is longer (chin), down over the
        top of the neck."""
        C, d = LOOK["egg"], body()
        n = C["rings"]
        profile = [(-C["chin"], 0.0)] + [(-math.cos(a) * (C["chin"] if a < math.pi / 2 else 1.0), math.sin(a))
                                          for a in np.linspace(0.1, math.pi - 0.1, n)] + [(1.0, 0.0)]
        egg = mesh.lathe(f"{self.name} head", profile, C["segments"], self.mats["vinyl"])
        mesh.weld(egg)
        egg.scale = [r * self.h for r in C["radii"]]
        egg.location = Vector(d["skull_centre"] * self.h) + Vector((0.0, 0.0, C["lift"] * self.h))
        self._subsurf(egg, 1)
        self.head = self.hang(egg, "head")

    @staticmethod
    def _apply_modifiers(obj):
        deps = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
        obj.modifiers.clear()
        obj.data = me

    def hang(self, obj, bone):
        """Carry obj rigidly on a bone, keeping where it is now (built round the rest pose)."""
        b = self.root.data.bones[bone]
        world = obj.matrix_basis.copy()
        obj.parent, obj.parent_type, obj.parent_bone = self.root, "BONE", bone
        obj.matrix_parent_inverse = (self.root.matrix_world @ b.matrix_local @
                                     Matrix.Translation((0.0, b.length, 0.0))).inverted()
        obj.matrix_basis = world
        return obj

    # ---- what gear is built round (rest pose, the figure's own frame) ----
    def skull(self):
        """Centre (at eye height) and half-size of the cranium, metres."""
        if self.person:
            centre, half = self.person.skull
            return centre * self.h, half * self.h
        d = body()
        return d["skull_centre"] * self.h, d["skull_half"] * self.h

    def hand(self, side):
        """A hand at rest: (wrist, along: toward the knuckles, palm: the way it faces)."""
        return self.skeleton.hand(side)

    def rest(self, joint):
        """Where a joint is in the rest pose, in the figure's own frame."""
        return self.skeleton.heads[self.skeleton.index[self.skeleton.pivot[joint]]].copy()

    def shell(self, name, chosen, spec, mat):
        """A pad over the body where chosen (a mask of body vertices, see body()): the body pushed
        out by spec offset (fraction of height), smoothed, solid by spec solid; it bends with the body."""
        d = body()
        faces = d["faces"][np.all(chosen[d["faces"]], axis=1)]
        v = sculpt.drape(d["verts"], d["normals"], faces, chosen, spec["offset"], spec["smooth"], spec["gap"])
        obj = self._skin(f"{self.name} {name}", v, faces, mat)
        s = obj.modifiers.new("thickness", "SOLIDIFY")
        s.thickness, s.offset = spec["solid"] * self.h, -1.0
        obj.modifiers.move(obj.modifiers.find("thickness"), 1)
        return obj

    # ---- posing ----
    def pose(self, angles: dict):
        """Set every joint: angles maps joint names to (x, y, z) degrees; unlisted joints rest."""
        self.skeleton.pose(angles)
        self._apply()

    def place(self, location, facing_deg=None):
        self.root.location = location
        if facing_deg is not None:
            self.root.rotation_euler = (0.0, 0.0, math.radians(facing_deg))

    def fingertip(self, side, finger=2):
        """World position of a fingertip as posed now (finger 1 is the thumb, 2 the index)."""
        d, S = body(), RIG["sides"][side]
        bone = f"finger{finger}-3{S}"
        m, t = self.skeleton.transform(bone)
        tail = d["bone_tail"][d["bone_names"].index(bone)] * self.h
        return list(self.root.matrix_basis @ Vector(m @ tail + t))

    def plant(self, ground=0.0):
        """Raise or lower the figure so its lower ankle is as high above ground as when standing
        (bent knees sink the body instead of lifting the feet). Pose it first."""
        low = min(self.position(a)[2] for a in ("ankle_l", "ankle_r"))
        self.root.location.z += ground + self.rest("ankle_l")[2] - low

    def face(self):
        """World position of the middle of his face (between the eyes) as posed now."""
        centre, half = self.skull()
        m, t = self.skeleton.transform("head")
        return list(self.root.matrix_basis @ Vector(m @ (centre - np.array([0.0, half[1], 0.0])) + t))

    def position(self, joint: str) -> list:
        """World position of a joint as posed now."""
        return list(self.root.matrix_basis @ Vector(self.skeleton.position(joint)))

    def reach(self, side: str, target, pole, limb="arm"):
        """Bend one arm (or leg) so its wrist (ankle) lands on target (a world point), with the
        elbow (knee) toward pole (a world direction). Pose the body first."""
        m = self.root.matrix_basis
        local = m.inverted() @ Vector(target)
        self.skeleton.reach(side, list(local), list(m.to_3x3().inverted() @ Vector(pole)), limb)
        self._apply()

    def hands_to(self, spots: dict, elbows: dict):
        """Put his wrists at spots ({side: (x, y, z)} in his own frame, fractions of his height: hands
        on hips, arms crossed), each elbow toward its direction there. Pose and place him first."""
        frame = self.root.matrix_basis.copy()
        for side, spot in spots.items():
            self.reach(side, frame @ (Vector(spot) * self.h), frame.to_3x3() @ Vector(elbows[side]))

    def _apply(self):
        """Turn the armature's pose bones to the skeleton's pose (quaternions kept on one side
        of the sphere from frame to frame, so the keyed motion never takes the long way round)."""
        for bone in self.keyed:
            r = Matrix(self.skeleton.relative(bone).tolist())
            rest = self.bone_frames[bone]
            q = (rest.transposed() @ r @ rest).to_quaternion()
            last = self._last.get(bone)
            if last is not None and last.dot(q) < 0:
                q.negate()
            self._last[bone] = q
            self.root.pose.bones[bone].rotation_quaternion = q

    def targets(self):
        """What rig.bake keys for this figure: where it stands and every moving bone."""
        return [(self.root, ("location", "rotation_euler", "scale"))] + \
               [(self.root.pose.bones[b], ("rotation_quaternion",)) for b in self.keyed] + \
               (self.person.targets() if self.person else [])

