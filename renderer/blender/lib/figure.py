"""A generic, faceless figure for recreating sports moments without anyone's likeness: a smooth
mannequin in a plain, neutral kit with no number, name or logo. Built at true human proportions
from a height and posed joint by joint (see poses.py). The figure stands on its origin and faces -Y.

Segment lengths are fractions of standing height after Drillis & Contini (1966), the standard
anthropometric table (Winter, Biomechanics and Motor Control of Human Movement, fig. 4.1)."""
import math

import bpy
from mathutils import Matrix, Vector

from . import mesh
from .nodes import material

PROPORTIONS = {
    "hip": 0.530, "waist": 0.600, "shoulder": 0.818, "chin": 0.870,
    "upperArm": 0.186, "forearm": 0.146, "hand": 0.108, "thigh": 0.245, "shin": 0.246, "ankle": 0.039,
    "foot": 0.152, "shoulderWidth": 0.259, "hipJointSpacing": 0.100,
}

LOOK = {   # radii and offsets as fractions of height; colours linear RGB
    "pelvisR": 0.085, "chestR": 0.095, "waistR": 0.080, "torsoDepth": 0.62, "neckR": 0.026,
    "headR": 0.058, "headLen": 0.035, "upperArmR": (0.031, 0.025), "forearmR": (0.025, 0.018),
    "handR": (0.020, 0.016), "handDepth": 0.55, "thighR": (0.050, 0.034), "shinR": (0.034, 0.022),
    "footR": (0.020, 0.024), "heel": 0.035,
    "kit": {"color": (0.045, 0.05, 0.065), "rough": 0.85, "sheen": 0.4, "weaveScale": 900.0, "bump": 0.15},
    "skin": {"color": (0.40, 0.40, 0.40), "rough": 0.55},
    "shoes": {"color": (0.025, 0.025, 0.03), "rough": 0.45},
}

SIDES = {"_l": 1, "_r": -1}       # facing -Y, the figure's left is +X


def kit_material(name, color):
    L = LOOK["kit"]

    def build(g):
        weave = g.noise(g.coords(), L["weaveScale"], 2, 0.5)
        bump = g.bump((weave, "Factor"), L["bump"], 0.0005)
        return g.principled(Base_Color=tuple(color) + (1,), Roughness=L["rough"], Sheen_Weight=L["sheen"],
                            Normal=(bump, "Normal"))

    return material(name, build)


def plain_material(name, key):
    L = LOOK[key]
    return material(name, lambda g: g.principled(Base_Color=L["color"] + (1,), Roughness=L["rough"]))


class Figure:
    def __init__(self, name="figure", height=1.85, kit=None, location=(0.0, 0.0, 0.0), facing_deg=0.0):
        """facing_deg turns the figure counter-clockwise from facing -Y."""
        self.name, self.h = name, height
        self.mats = {"kit": kit_material(f"{name} kit", kit or LOOK["kit"]["color"]),
                     "skin": plain_material(f"{name} skin", "skin"), "shoes": plain_material(f"{name} shoes", "shoes")}
        self.root = self._empty(name, None, location)
        self.root.rotation_euler = (0.0, 0.0, math.radians(facing_deg))
        self.joints = {}
        self._build()

    # ---- construction ----
    def _empty(self, name, parent, offset):
        e = bpy.data.objects.new(name, None)
        e.empty_display_size = 0.05
        e.parent = parent
        e.location = offset
        e.rotation_mode = "XYZ"
        return mesh.link(e)

    def _joint(self, name, parent, offset):
        self.joints[name] = self._empty(f"{self.name} {name}", parent, [c * self.h for c in offset])
        return self.joints[name]

    def _limb(self, joint, length, radii, mat, up=False, depth=1.0, turn=None):
        h = self.h
        part = mesh.capsule(f"{joint.name} mesh", length * h, radii[0] * h, radii[1] * h, self.mats[mat])
        part.parent = joint
        part.scale = (1.0, depth, 1.0)
        if up:
            part.rotation_euler = (math.pi, 0.0, 0.0)
        if turn:
            part.rotation_euler = turn
        return part

    def _build(self):
        P, L = PROPORTIONS, LOOK
        hips = self._joint("hips", self.root, (0, 0, P["hip"]))
        self._limb(hips, P["waist"] - P["hip"], (L["pelvisR"], L["waistR"]), "kit", up=True, depth=L["torsoDepth"])
        waist = self._joint("waist", hips, (0, 0, P["waist"] - P["hip"]))
        self._limb(waist, P["shoulder"] - P["waist"] - L["chestR"] * 0.5, (L["waistR"], L["chestR"]), "kit",
                   up=True, depth=L["torsoDepth"])
        neck = self._joint("neck", waist, (0, 0, P["shoulder"] - P["waist"]))
        self._limb(neck, P["chin"] - P["shoulder"], (L["neckR"], L["neckR"]), "skin", up=True)
        head = self._joint("head", neck, (0, 0, P["chin"] - P["shoulder"]))
        self._limb(head, L["headLen"], (L["headR"] * 0.9, L["headR"]), "skin", up=True)
        for side, s in SIDES.items():
            shoulder = self._joint(f"shoulder{side}", waist,
                                   (s * P["shoulderWidth"] / 2, 0, P["shoulder"] - P["waist"] - L["upperArmR"][0]))
            self._limb(shoulder, P["upperArm"], L["upperArmR"], "kit")
            elbow = self._joint(f"elbow{side}", shoulder, (0, 0, -P["upperArm"]))
            self._limb(elbow, P["forearm"], L["forearmR"], "skin")
            wrist = self._joint(f"wrist{side}", elbow, (0, 0, -P["forearm"]))
            self._limb(wrist, P["hand"] * 0.6, L["handR"], "skin", depth=L["handDepth"])
            hip = self._joint(f"hip{side}", hips, (s * P["hipJointSpacing"] / 2, 0, 0))
            self._limb(hip, P["thigh"], L["thighR"], "kit")
            knee = self._joint(f"knee{side}", hip, (0, 0, -P["thigh"]))
            self._limb(knee, P["shin"], L["shinR"], "kit")
            ankle = self._joint(f"ankle{side}", knee, (0, 0, -P["shin"]))
            foot = self._limb(ankle, P["foot"] - L["heel"], L["footR"], "shoes", turn=(-math.pi / 2, 0.0, 0.0))
            foot.location = (0.0, L["heel"] * self.h, -(P["ankle"] - L["footR"][0]) * self.h)

    # ---- posing ----
    def pose(self, angles: dict):
        """Set every joint: angles maps joint names to (x, y, z) degrees; unlisted joints rest."""
        unknown = set(angles) - set(self.joints)
        if unknown:
            raise KeyError(f"unknown joints {sorted(unknown)}; joints are {sorted(self.joints)}")
        for name, joint in self.joints.items():
            joint.rotation_euler = [math.radians(a) for a in angles.get(name, (0.0, 0.0, 0.0))]

    def place(self, location, facing_deg=None):
        self.root.location = location
        if facing_deg is not None:
            self.root.rotation_euler = (0.0, 0.0, math.radians(facing_deg))

    def position(self, joint: str) -> list:
        """World position of a joint as posed now, from the pose values themselves (the depsgraph
        would report the last baked frame's pose, not the one just set)."""
        return list(self._world(self.joints[joint]).translation)

    def reach(self, side: str, target, pole):
        """Bend one arm (side "_l" or "_r") so its wrist lands on target (a world point), with the
        elbow pointing toward pole (a world direction): two-bone inverse kinematics. Pose the body
        first; this sets only that arm's shoulder and elbow. A target out of reach is reached for."""
        P = PROPORTIONS
        a, b = P["upperArm"] * self.h, P["forearm"] * self.h
        shoulder = self.joints[f"shoulder{side}"]
        frame = self._world(shoulder.parent) @ Matrix.Translation(shoulder.location)
        to = Vector(target) - frame.translation
        d = min(to.length, (a + b) * 0.999)
        n = to.normalized()
        p = Vector(pole) - Vector(pole).dot(n) * n
        p = p.normalized() if p.length > 1e-6 else n.orthogonal().normalized()
        cos_a = (a * a + d * d - b * b) / (2 * a * d)
        upper = n * cos_a + p * math.sqrt(max(0.0, 1 - cos_a * cos_a))
        fore = (n * d - upper * a).normalized()
        to_local = frame.to_3x3().inverted()
        u, f = (to_local @ upper).normalized(), (to_local @ fore).normalized()
        across = f - f.dot(u) * u
        y = -(across.normalized() if across.length > 1e-6 else u.orthogonal().normalized())
        z = -u
        shoulder.rotation_euler = Matrix((y.cross(z), y, z)).transposed().to_euler("XYZ")
        self.joints[f"elbow{side}"].rotation_euler = (-u.angle(f), 0.0, 0.0)

    @staticmethod
    def _world(obj):
        """World matrix of obj from its own and its parents' pose values."""
        m = obj.matrix_basis
        while obj.parent:
            obj = obj.parent
            m = obj.matrix_basis @ m
        return m

    def targets(self):
        """What rig.bake keys for this figure: where it stands and every joint's rotation."""
        return [(self.root, ("location", "rotation_euler"))] + [(j, ("rotation_euler",)) for j in self.joints.values()]
