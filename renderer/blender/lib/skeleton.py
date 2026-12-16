"""The figure's posable skeleton as plain maths (numpy, no bpy): poses are joint rotations, and
forward kinematics turns them into where every bone of the body's armature goes.

Poses use the figure's joints, not the armature's bones: hips, waist, neck, head, and
shoulder/elbow/wrist/hip/knee/ankle with _l or _r (the figure's left is +X), each an (x, y, z)
rotation in degrees (Euler XYZ) in its parent's frame, from the rest pose: standing straight,
arms hanging, facing -Y. A forearm folds forward with a negative x (elbow_r (-90, 0, 0)), a shin
back with a positive one. fingers_l / fingers_r are (curl, thumb, 0): degrees each finger joint
folds toward the palm and the thumb swings across it.

A joint can turn several bones, each by a share of its rotation (the waist bends the whole spine,
a little at each vertebra). The armature's own rest pose (arms out in an A) is corrected per limb,
so the rest pose here has the arms hanging straight down."""
import math

import numpy as np

RIG = {
    # joint -> (parent joint, {bone: share of the joint's rotation}); the first bone is the pivot
    "joints": {
        "hips": (None, {"root": 1.0}),
        "waist": ("hips", {"spine05": 0.2, "spine04": 0.2, "spine03": 0.2, "spine02": 0.2, "spine01": 0.2}),
        "neck": ("waist", {"neck01": 0.34, "neck02": 0.33, "neck03": 0.33}),
        "head": ("neck", {"head": 1.0}),
        "shoulder{s}": ("waist", {"upperarm01{S}": 1.0}),
        "elbow{s}": ("shoulder{s}", {"lowerarm01{S}": 1.0}),
        "wrist{s}": ("elbow{s}", {"wrist{S}": 1.0}),
        "hip{s}": ("hips", {"upperleg01{S}": 1.0}),
        "knee{s}": ("hip{s}", {"lowerleg01{S}": 1.0}),
        "ankle{s}": ("knee{s}", {"foot{S}": 1.0}),
    },
    # limbs straightened from the armature's rest: from this bone down (until the next entry), the
    # bones turn so the segment from the first bone's head to the second's hangs straight down
    "straighten": {"upperarm01{S}": "lowerarm01{S}", "lowerarm01{S}": "wrist{S}",
                   "upperleg01{S}": "lowerleg01{S}", "lowerleg01{S}": "foot{S}"},
    # the fingers: each joint of fingers 2..5 folds by curl x its share; the thumb's by thumb x share
    "fingers": {"curl": [f"finger{i}-{j}{{S}}" for i in (2, 3, 4, 5) for j in (1, 2, 3)],
                "thumb": ["finger1-1{S}", "finger1-2{S}", "finger1-3{S}"],
                "curlShare": (0.8, 1.0, 0.7), "thumbShare": (0.6, 0.5, 0.4),
                "knuckles": ("finger2-1{S}", "finger5-1{S}"), "middle": "finger3-1{S}",
                # the armature's fingers are spread: at rest each closes this share of the way
                # toward lying along the middle finger
                "spread": ["finger2-1{S}", "finger4-1{S}", "finger5-1{S}"], "together": 0.7},
    "limbs": {"arm": ("shoulder", "elbow", "wrist", -1.0), "leg": ("hip", "knee", "ankle", 1.0)},  # fold: -Y or +Y
    "sides": {"_l": ".L", "_r": ".R"},
    "relaxed": (15.0, 10.0, 0.0),            # fingers when a pose does not say
}


def euler(deg):
    """Rotation matrix of Euler XYZ angles in degrees (as Blender's rotation_euler)."""
    x, y, z = (math.radians(a) for a in deg)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rz @ ry @ rx


def axis_angle(axis, angle):
    """Rotation matrix about a unit axis by angle (radians), right-handed."""
    x, y, z = np.asarray(axis, dtype=float) / np.linalg.norm(axis)
    c, s = math.cos(angle), math.sin(angle)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * k + (1 - c) * (k @ k)


def share(r, k):
    """The rotation k of the way from none to r (same axis, k times the angle)."""
    if k == 1.0:
        return r
    angle = math.acos(max(-1.0, min(1.0, (np.trace(r) - 1) / 2)))
    if angle < 1e-9 or k == 0.0:
        return np.eye(3)
    axis = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]])
    if np.linalg.norm(axis) < 1e-9:                  # half a turn: the axis is r's +1 eigenvector
        w, v = np.linalg.eigh((r + r.T) / 2)
        axis = v[:, np.argmax(w)]
    return axis_angle(axis, angle * k)


def turn_onto(a, b):
    """The smallest rotation taking direction a onto direction b."""
    a, b = np.asarray(a, float) / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b)
    axis = np.cross(a, b)
    s, c = np.linalg.norm(axis), float(np.dot(a, b))
    if s < 1e-12:
        return np.eye(3) if c > 0 else axis_angle(np.cross(a, [1.0, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1.0, 0]), math.pi)
    return axis_angle(axis, math.atan2(s, c))


def _expand(template, side):
    if not side:
        return template
    return template.replace("{s}", side).replace("{S}", RIG["sides"][side])


def _per_side(table):
    out = {}
    for key, value in table.items():
        for side in (RIG["sides"] if "{s}" in key or "{S}" in key else [""]):
            out[_expand(key, side)] = (value, side)
    return out


class Skeleton:
    """A body's bones (names, rest heads, parents, at its real size) posed by the figure's joints."""

    def __init__(self, names, heads, parents):
        self.names = list(names)
        self.index = {n: i for i, n in enumerate(self.names)}
        self.heads = np.asarray(heads, dtype=float)
        self.parents = list(parents)
        self.order = self._topological()
        self.joints, self.pivot, self.drive = {}, {}, {}
        for key, ((parent, bones), side) in _per_side(RIG["joints"]).items():
            self.joints[key] = _expand(parent, side) if parent else None
            bones = {_expand(b, side): k for b, k in bones.items()}
            self.pivot[key] = next(iter(bones))
            for b, k in bones.items():
                self.drive[b] = (key, k)
        self.fix = self._straighten()
        self.curls = self._finger_axes()
        self.rot = {}
        self.curl = {}
        self.pose({})

    # ---- rest ----
    def _topological(self):
        order, seen = [], set()

        def visit(i):
            if i in seen:
                return
            if self.parents[i] >= 0:
                visit(self.parents[i])
            seen.add(i)
            order.append(i)

        for i in range(len(self.names)):
            visit(i)
        return order

    def head(self, bone):
        return self.heads[self.index[bone]]

    def _straighten(self):
        """Each bone's rest correction: limbs hang straight down, everything else is as built."""
        starts = {}
        for key, (end, side) in _per_side(RIG["straighten"]).items():
            starts[key] = turn_onto(self.head(_expand(end, side)) - self.head(key), (0.0, 0.0, -1.0))
        fix = [None] * len(self.names)
        closing = self._closing()
        for i in self.order:
            name, p = self.names[i], self.parents[i]
            fix[i] = starts.get(name, fix[p] if p >= 0 else np.eye(3))
            if name in closing:
                fix[i] = fix[i] @ closing[name]
        return fix

    def _closing(self):
        """bone -> the rest turn that brings a spread finger toward the middle finger's line."""
        F, out = RIG["fingers"], {}
        for side in RIG["sides"]:
            middle = self._direction(_expand(F["middle"], side))
            for bone in F["spread"]:
                b = _expand(bone, side)
                out[b] = share(turn_onto(self._direction(b), middle), F["together"])
        return out

    def _direction(self, bone):
        """A bone's rest direction: from its head to its first child's."""
        i = self.index[bone]
        child = self.parents.index(i)
        return self.heads[child] - self.heads[i]

    def hand(self, side):
        """A hand at rest, as built: (wrist, along: wrist to middle knuckle, palm: the way the palm
        faces), the directions unit vectors."""
        F, S = RIG["fingers"], RIG["sides"][side]
        wrist = self.head(f"wrist{S}")
        k2, k5 = (self.head(_expand(b, side)) for b in F["knuckles"])
        along = self.head(_expand(F["middle"], side)) - wrist
        palm = np.cross(along, k2 - k5)
        if np.dot(self.head(f"finger1-3{S}") - wrist, palm) < 0:     # the thumb sits on the palm's side
            palm = -palm
        return wrist, along / np.linalg.norm(along), palm / np.linalg.norm(palm)

    def _finger_axes(self):
        """bone -> (fingers joint, 0 curl | 1 thumb, axis in the straightened hand, share)."""
        F, out = RIG["fingers"], {}
        for side, S in RIG["sides"].items():
            fix = self.fix[self.index[f"wrist{S}"]]
            _, along, palm = self.hand(side)
            along, palm = fix @ along, fix @ palm
            hinge = np.cross(along, palm)
            hinge /= np.linalg.norm(hinge)
            for i, bone in enumerate(F["curl"]):
                out[_expand(bone, side)] = (f"fingers{side}", 0, hinge, F["curlShare"][i % 3])
            for i, bone in enumerate(F["thumb"]):
                out[_expand(bone, side)] = (f"fingers{side}", 1, palm, F["thumbShare"][i])
        return out

    # ---- posing ----
    def pose(self, angles: dict):
        """Set every joint: angles maps joint names (and fingers_l / fingers_r) to (x, y, z)
        degrees; unlisted joints rest, unlisted fingers relax."""
        unknown = set(angles) - set(self.joints) - {f"fingers{s}" for s in RIG["sides"]}
        if unknown:
            raise KeyError(f"unknown joints {sorted(unknown)}; joints are {sorted(self.joints)}")
        self.rot = {j: euler(angles[j]) if j in angles else np.eye(3) for j in self.joints}
        self.curl = {f"fingers{s}": angles.get(f"fingers{s}", RIG["relaxed"]) for s in RIG["sides"]}
        self._solved = None

    def solve(self):
        """Every bone's (canonical rotation, posed head): bone b moves a rest point x to
        head + rotation @ fix_b @ (x - rest head)."""
        if self._solved is None:
            rot, at = [None] * len(self.names), [None] * len(self.names)
            for i in self.order:
                name, p = self.names[i], self.parents[i]
                r = rot[p] if p >= 0 else np.eye(3)
                at[i] = self._move(p, rot, at, self.heads[i]) if p >= 0 else self.heads[i].copy()
                rot[i] = r @ self._own(name)
            self._solved = (rot, at)
        return self._solved

    def _move(self, i, rot, at, x):
        return at[i] + rot[i] @ self.fix[i] @ (x - self.heads[i])

    def _own(self, bone):
        if bone in self.drive:
            joint, k = self.drive[bone]
            return share(self.rot[joint], k)
        if bone in self.curls:
            joint, which, axis, k = self.curls[bone]
            return axis_angle(axis, math.radians(self.curl[joint][which]) * k)
        return np.eye(3)

    def transform(self, bone):
        """(3x3, 3) of where a bone takes its rest points: x -> m @ x + t."""
        rot, at = self.solve()
        i = self.index[bone]
        m = rot[i] @ self.fix[i]
        return m, at[i] - m @ self.heads[i]

    def relative(self, bone):
        """A bone's rotation relative to its parent's, in the rest (armature) frame: what the
        armature's pose bone turns by."""
        rot, _ = self.solve()
        i, p = self.index[bone], self.parents[self.index[bone]]
        own = rot[i] @ self.fix[i]
        return own if p < 0 else (rot[p] @ self.fix[p]).T @ own

    def position(self, joint):
        """A joint's posed position (the figure's own frame)."""
        _, at = self.solve()
        return at[self.index[self.pivot[joint]]].copy()

    def frame(self, joint):
        """The rotation of the frame a joint turns in (its parent's): rest is the identity."""
        rot, _ = self.solve()
        return rot[self.parents[self.index[self.pivot[joint]]]]

    def reach(self, side, target, pole, limb="arm"):
        """Bend a limb ("arm" or "leg", side "_l" / "_r") so its end joint (wrist, ankle) lands on
        target with the middle joint (elbow, knee) toward pole, a direction: two-bone inverse
        kinematics in the figure's own frame. Pose the body first; this sets only the limb's two
        joints. A target out of reach is reached for."""
        top, mid, end, fold = RIG["limbs"][limb]
        top, mid, end = (f"{j}{side}" for j in (top, mid, end))
        s = self.position(top)
        a, b = (np.linalg.norm(self.head(self.pivot[j]) - self.head(self.pivot[i])) for i, j in ((top, mid), (mid, end)))
        to = np.asarray(target, float) - s
        d = min(np.linalg.norm(to), (a + b) * 0.999)
        n = to / np.linalg.norm(to)
        p = np.asarray(pole, float) - np.dot(pole, n) * n
        p = p / np.linalg.norm(p) if np.linalg.norm(p) > 1e-6 else np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0])
        cos_a = (a * a + d * d - b * b) / (2 * a * d)
        upper = n * cos_a + p * math.sqrt(max(0.0, 1 - cos_a * cos_a))
        lower = n * d - upper * a
        lower /= np.linalg.norm(lower)
        to_local = self.frame(top).T
        u, f = to_local @ upper, to_local @ lower
        u /= np.linalg.norm(u)
        across = f - np.dot(f, u) * u
        y = fold * (across / np.linalg.norm(across)) if np.linalg.norm(across) > 1e-6 else \
            np.cross(u, [1.0, 0, 0]) if abs(u[0]) < 0.9 else np.cross(u, [0, 1.0, 0])
        y /= np.linalg.norm(y)
        z = -u
        self.rot[top] = np.stack([np.cross(y, z), y, z], axis=1)
        bend = math.acos(max(-1.0, min(1.0, float(np.dot(u, f / np.linalg.norm(f))))))
        self.rot[mid] = euler((math.degrees(fold * bend), 0.0, 0.0))
        self._solved = None
