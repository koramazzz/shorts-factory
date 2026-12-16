"""Bakes the figure's body asset (renderer/blender/assets/figure/body.npz) from the MakeHuman data
(CC0 1.0: base mesh, macro targets, default skeleton and its weights; see the asset's NOTICE.md).
Run once, by hand, when the body should change; renders only read the baked asset.

    python3 renderer/blender/tools/bake_figure.py <makehuman/data folder> [<out.npz>]

The body is a young adult male shaped by MakeHuman's macro targets, sculpted into look B ("Stilize"):
anatomy smoothed away, fingers kept, toes merged. It is stored at a standing height of 1 (metres
times the figure's height), Blender axes (Z up, facing -Y, its left at +X). The skeleton keeps the
body's bones (spine, neck, head, arms, hands, fingers, legs, feet); the face, toe and helper bones
are folded into their nearest kept parent, weights and all."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.sculpt import taubin  # noqa: E402

CFG = {
    # macro sliders, 0..1 as in MakeHuman; 0.5 is the average
    "macro": {"muscle": 0.8, "weight": 0.45, "height": 0.75, "proportions": 1.0},
    "races": ("african", "asian", "caucasian"),
    "smooth": 10, "handSmooth": 0.35, "footSmooth": 40,
    "drop": ("head", "jaw", "eye", "oris", "levator", "oculi", "orbicularis", "risorius", "temporalis", "special",
             "tongue", "toe", "breast", "pelvis"),
    "regions": [("neck", "neck"), ("spine", "torso"), ("breast", "torso"), ("clavicle", "torso"),
                ("shoulder", "torso"), ("root", "torso"), ("pelvis", "torso"), ("upperarm", "arm"),
                ("lowerarm", "arm"), ("wrist", "hand"), ("metacarpal", "hand"), ("finger", "hand"),
                ("upperleg", "leg"), ("lowerleg", "leg"), ("foot", "foot"), ("toe", "foot")],
    "regionNames": ("torso", "neck", "head", "arm", "hand", "leg", "foot"),
    "keepBones": ("head",),          # kept although "drop" matches their prefix
}
OUT = Path(__file__).resolve().parent.parent / "assets" / "figure" / "body.npz"


def read_obj(path, group):
    verts, faces = [], []
    current = None
    for line in Path(path).read_text().splitlines():
        if line.startswith("v "):
            verts.append([float(c) for c in line.split()[1:4]])
        elif line.startswith("g "):
            current = line.split()[1]
        elif line.startswith("f ") and current == group:
            faces.append([int(p.split("/")[0]) - 1 for p in line.split()[1:]])
    return np.array(verts), np.array(faces)


def read_target(path):
    rows = [line.split() for line in Path(path).read_text().splitlines() if line and not line.startswith("#")]
    return np.array([int(r[0]) for r in rows], dtype=int), np.array([[float(c) for c in r[1:4]] for r in rows]).reshape(-1, 3)


def macro_targets(data, macro):
    """(target file, weight) pairs blending a young adult male the way MakeHuman's macro sliders do:
    each slider splits between its min / average / max targets."""
    t = Path(data) / "targets" / "macrodetails"

    def levels(value, names):
        if value < 0.5:
            return [(names[0], 1 - value / 0.5), (names[1], value / 0.5)]
        return [(names[1], 1 - (value - 0.5) / 0.5), (names[2], (value - 0.5) / 0.5)]

    out = [(t / f"{r}-male-young.target", 1 / len(CFG["races"])) for r in CFG["races"]]
    h = macro["height"]
    for m, wm in levels(macro["muscle"], ("minmuscle", "averagemuscle", "maxmuscle")):
        for w, ww in levels(macro["weight"], ("minweight", "averageweight", "maxweight")):
            k = wm * ww
            out.append((t / f"universal-male-young-{m}-{w}.target", k))
            out.append((t / "height" / f"male-young-{m}-{w}-{'maxheight' if h >= 0.5 else 'minheight'}.target",
                        k * abs(h - 0.5) / 0.5))
            out.append((t / "proportions" / f"male-young-{m}-{w}-idealproportions.target", k * macro["proportions"]))
    return [(p, k) for p, k in out if k > 1e-6]


def region_of(bone):
    for prefix, region in CFG["regions"]:
        if bone.startswith(prefix):
            return region
    return "head"


def kept(bone):
    return bone in CFG["keepBones"] or not bone.startswith(CFG["drop"])


def main():
    data = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    v, faces = read_obj(data / "3dobjs" / "base.obj", "body")
    for path, k in macro_targets(data, CFG["macro"]):
        idx, delta = read_target(path)
        v[idx] += k * delta
    v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)              # MakeHuman Y up, facing +Z
    skel = json.loads((data / "rigs" / "default.mhskel").read_text())
    weights = json.loads((data / "rigs" / "default_weights.mhw").read_text())["weights"]

    used = np.unique(faces)
    remap = np.full(len(v), -1)
    remap[used] = np.arange(len(used))
    ground, top = v[used, 2].min(), v[used, 2].max()

    def norm(p):
        return (np.asarray(p) - [0.0, 0.0, ground]) / (top - ground)

    joints = {n: norm(v[ix].mean(axis=0)) for n, ix in skel["joints"].items()}
    body = norm(v[used])
    faces = remap[faces]

    # every vertex's bone weights and its region (by the bone that moves it most)
    bones = skel["bones"]
    best = np.zeros(len(used))
    owner = np.array(["root"] * len(used), dtype=object)
    for bone, vw in weights.items():
        for i, w in vw:
            j = remap[i]
            if j >= 0 and w > best[j]:
                best[j], owner[j] = w, bone
    region = np.array([CFG["regionNames"].index(region_of(b)) for b in owner], dtype=np.uint8)

    def keeper(bone):
        while not kept(bone):
            bone = bones[bone]["parent"]
        return bone

    names = [b for b in bones if kept(b)]
    index = {b: i for i, b in enumerate(names)}
    merged = {}
    for bone, vw in weights.items():
        b = index[keeper(bone)]
        for i, w in vw:
            j = remap[i]
            if j >= 0:
                merged[(j, b)] = merged.get((j, b), 0.0) + w
    keys = np.array(list(merged), dtype=np.int32)

    head = np.array([joints[bones[b]["head"]] for b in names])
    tail = np.array([joints[bones[b]["tail"]] for b in names])
    parent = np.array([index[keeper(bones[b]["parent"])] if bones[b]["parent"] else -1 for b in names], dtype=np.int16)
    roll = np.zeros_like(head)
    for i, b in enumerate(names):
        a, c, d = (joints[j] for j in skel["planes"][bones[b]["rotation_plane"]])
        n = np.cross(c - a, d - c)
        roll[i] = n / np.linalg.norm(n) if np.linalg.norm(n) > 1e-9 else 0.0

    # the skull (head vertices above the eyes) from the unsculpted body: where the egg head goes
    eye_z = joints["eye.L____head"][2]
    skull = body[(region == CFG["regionNames"].index("head")) & (body[:, 2] > eye_z)]
    lo, hi = skull.min(axis=0), skull.max(axis=0)
    centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, eye_z])
    half = np.array([(hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, hi[2] - eye_z])

    hand, foot = (region == CFG["regionNames"].index(r) for r in ("hand", "foot"))
    sculpted = taubin(body, faces, np.where(hand, CFG["handSmooth"], 1.0), CFG["smooth"])
    sculpted = taubin(sculpted, faces, foot.astype(float), CFG["footSmooth"])

    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, verts=sculpted.astype(np.float32), faces=faces.astype(np.int32), region=region,
                        region_names=np.array(CFG["regionNames"]), weight_keys=keys,
                        weight_values=np.array(list(merged.values()), dtype=np.float32),
                        bone_names=np.array(names), bone_head=head.astype(np.float32),
                        bone_tail=tail.astype(np.float32), bone_parent=parent, bone_roll=roll.astype(np.float32),
                        skull_centre=centre.astype(np.float32), skull_half=half.astype(np.float32))
    print(f"{out}: {len(sculpted)} vertices, {len(faces)} faces, {len(names)} bones, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
