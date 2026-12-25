"""Bakes people with real faces (assets/people/<name>.npz and their textures) from the MakeHuman base mesh, its targets
and its asset packs (all CC0 1.0; see assets/people/NOTICE.md). The faces are invented: shaped by sliders, nobody's likeness.

    python3 renderer/blender/tools/bake_people.py <makehuman/data folder> <asset packs folder> [name ...]

A person stands on the figure's own skeleton (same body sliders as body.npz), so every pose works on it. It is stored as parts
(skin, eyes, brows, lashes, teeth, clothes), each with vertices at a standing height of 1, faces, UVs, bone weights, and how far
the vertices move for each expression."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import bake_figure as base  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "people"
SYSTEM, BEARDS, GLOVES, BOOTS, SKINS = "makehuman_system_assets", "bodyparts05/clothes", "gloves01/clothes", "shoes01/clothes", "skins02/skins"
FACE = {"eyes": f"{SYSTEM}/eyes/high-poly", "lashes": f"{SYSTEM}/eyelashes/eyelashes01", "teeth": f"{SYSTEM}/teeth/teeth_base"}
OUTDOOR = {"clothes": f"{SYSTEM}/clothes/male_casualsuit05", "gloves": f"{GLOVES}/toigo_gloves_short", "boots": f"{BOOTS}/toigo_ankle_boots_male"}
SUIT = {"clothes": f"{SYSTEM}/clothes/male_elegantsuit01", "boots": f"{BOOTS}/toigo_ankle_boots_male"}
SHIRT = {"clothes": f"{SYSTEM}/clothes/male_casualsuit01", "boots": f"{BOOTS}/toigo_ankle_boots_male"}
CAIN = {"macro": {"caucasian-male-young": 1.0}, "skin": f"{SYSTEM}/skins/young_caucasian_male", "eyes": "brown", "brows": "009", "hair": "short02",
        "face": {"head/head-oval": 0.45, "chin/chin-width-decr": 0.2, "chin/chin-height-incr": 0.25, "nose/nose-scale-vert-incr": 0.25, "nose/nose-point-up": 0.2, "ears/*-ear-scale-incr": 0.4, "cheek/*-cheek-volume-decr": 0.3,
                 "mouth/mouth-scale-horiz-incr": 0.35, "eyebrows/eyebrows-trans-up": 0.25}}
# race and age shares, face sliders (targets/<path>, both sides for l-/r- ones), skin, eye colour, brows, clothes
PEOPLE = {
    "henderson": {"macro": {"caucasian-male-young": 1.0}, "skin": f"{SYSTEM}/skins/young_caucasian_male2", "eyes": "blue", "brows": "012", "wear": OUTDOOR,
                  "face": {"head/head-rectangular": 0.35, "chin/chin-width-incr": 0.35, "chin/chin-bones-incr": 0.4, "nose/nose-hump-incr": 0.45, "nose/nose-scale-horiz-incr": 0.25, "cheek/*-cheek-bones-incr": 0.5,
                           "cheek/*-cheek-volume-decr": 0.45, "eyebrows/eyebrows-trans-down": 0.35, "eyes/*-eye-height2-decr": 0.35, "eyes/*-eye-bag-incr": 0.35, "mouth/mouth-scale-horiz-incr": 0.3, "mouth/mouth-upperlip-volume-decr": 0.4}},
    "coach": {"macro": {"caucasian-male-young": 0.45, "caucasian-male-old": 0.55}, "skin": f"{SYSTEM}/skins/middleage_caucasian_male", "eyes": "brown", "brows": "009", "hair": "short02", "wear": SUIT,
              "face": {"head/head-square": 0.45, "head/head-fat-incr": 0.25, "chin/chin-jaw-drop-incr": 0.2, "nose/nose-scale-horiz-incr": 0.4, "nose/nose-point-down": 0.3, "mouth/mouth-laugh-lines-in": 0.6, "eyes/*-eye-bag-incr": 0.6,
                       "eyebrows/eyebrows-trans-down": 0.4, "mouth/mouth-lowerlip-volume-decr": 0.3}},
    "rival": {"macro": {"caucasian-male-young": 0.25, "caucasian-male-old": 0.75}, "skin": f"{SYSTEM}/skins/old_caucasian_male", "eyes": "brown", "brows": "001", "hair": "short04", "wear": OUTDOOR,
              "face": {"head/head-oval": 0.35, "chin/chin-jaw-drop-incr": 0.3, "chin/chin-width-decr": 0.25, "nose/nose-scale-vert-incr": 0.35, "nose/nose-hump-incr": 0.3, "cheek/*-cheek-volume-decr": 0.35, "mouth/mouth-laugh-lines-in": 0.5, "eyes/*-eye-bag-incr": 0.5}},
    "eddie": {"macro": {"caucasian-male-young": 0.85, "caucasian-male-old": 0.15}, "skin": f"{SYSTEM}/skins/young_caucasian_male2", "eyes": "brown", "brows": "001", "hair": "short02",
              "face": {"head/head-round": 0.45, "chin/chin-width-incr": 0.25, "chin/chin-height-decr": 0.25, "nose/nose-scale-horiz-incr": 0.35, "nose/nose-scale-vert-decr": 0.25, "ears/*-ear-scale-incr": 0.35, "cheek/*-cheek-volume-incr": 0.35,
                       "forehead/forehead-scale-vert-incr": 0.3, "mouth/mouth-laugh-lines-in": 0.3}},
    "owner": {"macro": {"caucasian-male-young": 0.6, "caucasian-male-old": 0.4}, "skin": f"{SYSTEM}/skins/middleage_caucasian_male", "eyes": "blue", "brows": "012", "hair": "short01", "wear": SHIRT,
              "face": {"head/head-rectangular": 0.4, "head/head-fat-incr": 0.2, "chin/chin-jaw-drop-incr": 0.35, "nose/nose-scale-horiz-incr": 0.35, "nose/nose-hump-incr": 0.25, "mouth/mouth-scale-horiz-incr": 0.45, "mouth/mouth-laugh-lines-in": 0.6,
                       "ears/*-ear-scale-incr": 0.35, "forehead/forehead-scale-vert-incr": 0.25}},
    "umpire": {"macro": {"caucasian-male-young": 0.35, "caucasian-male-old": 0.65}, "skin": f"{SYSTEM}/skins/old_caucasian_male", "eyes": "grey", "brows": "009", "hair": "short02", "wear": SUIT,
               "face": {"head/head-square": 0.6, "head/head-fat-incr": 0.55, "chin/chin-width-incr": 0.4, "nose/nose-scale-horiz-incr": 0.55, "mouth/mouth-laugh-lines-in": 0.6, "eyes/*-eye-bag-incr": 0.6, "eyebrows/eyebrows-trans-down": 0.4}},
    "manager": {"macro": {"caucasian-male-young": 0.3, "caucasian-male-old": 0.7}, "skin": f"{SYSTEM}/skins/middleage_caucasian_male", "eyes": "blue", "brows": "001", "hair": "short04",
                "face": {"head/head-oval": 0.4, "chin/chin-width-decr": 0.2, "nose/nose-scale-vert-incr": 0.4, "nose/nose-point-down": 0.3, "cheek/*-cheek-volume-decr": 0.4, "mouth/mouth-laugh-lines-in": 0.6, "eyes/*-eye-bag-incr": 0.4}},
    "cain": CAIN, "cain-suit": {**CAIN, "wear": SUIT},
    "player1": {"macro": {"african-male-young": 1.0}, "skin": f"{SYSTEM}/skins/young_african_male", "eyes": "brown", "brows": "001", "face": {"head/head-oval": 0.3, "chin/chin-width-incr": 0.3, "cheek/*-cheek-bones-incr": 0.3}},
    "player2": {"macro": {"caucasian-male-young": 0.8, "asian-male-young": 0.2}, "skin": f"{SKINS}/jartur69_middleage_slavic_male_with_genitals_and_beard", "eyes": "grey", "brows": "012", "face": {"head/head-square": 0.5, "nose/nose-hump-incr": 0.5}},
    "player3": {"macro": {"african-male-young": 0.7, "caucasian-male-young": 0.3}, "skin": f"{SYSTEM}/skins/middleage_african_male", "eyes": "brown", "brows": "009", "face": {"head/head-round": 0.5, "head/head-fat-incr": 0.3, "chin/chin-width-incr": 0.5}},
    # 1950, basketball: the players' own arms and legs show ("bare")
    "center": {"bare": True, "macro": {"caucasian-male-young": 1.0}, "skin": f"{SYSTEM}/skins/young_caucasian_male2", "eyes": "brown", "brows": "012", "hair": "short04",
               "face": {"head/head-rectangular": 0.5, "chin/chin-bones-incr": 0.3, "chin/chin-height-incr": 0.35, "nose/nose-scale-vert-incr": 0.2, "nose/nose-scale-horiz-decr": 0.2, "ears/*-ear-scale-incr": 0.5, "eyebrows/eyebrows-trans-down": 0.3, "cheek/*-cheek-volume-decr": 0.2}},
    "giant": {"bare": True, "macro": {"caucasian-male-young": 0.8, "caucasian-male-old": 0.2}, "skin": f"{SYSTEM}/skins/young_caucasian_male", "eyes": "blue", "brows": "001", "hair": "short02",
              "face": {"head/head-square": 0.55, "head/head-fat-incr": 0.2, "chin/chin-width-incr": 0.5, "chin/chin-jaw-drop-incr": 0.35, "nose/nose-scale-horiz-incr": 0.45, "nose/nose-hump-incr": 0.35, "mouth/mouth-scale-horiz-incr": 0.35, "eyes/*-eye-bag-incr": 0.3}},
    "guard": {"bare": True, "macro": {"caucasian-male-young": 1.0}, "skin": f"{SYSTEM}/skins/young_caucasian_male", "eyes": "grey", "brows": "009", "hair": "short01",
              "face": {"head/head-oval": 0.4, "nose/nose-point-up": 0.3, "chin/chin-width-decr": 0.2, "ears/*-ear-scale-incr": 0.3, "mouth/mouth-laugh-lines-in": 0.2}},
    "schemer": {"macro": {"caucasian-male-young": 0.35, "caucasian-male-old": 0.65}, "skin": f"{SYSTEM}/skins/middleage_caucasian_male", "eyes": "grey", "brows": "001", "hair": "short02", "wear": SUIT,
                "face": {"head/head-round": 0.4, "head/head-fat-incr": 0.3, "chin/chin-height-decr": 0.2, "nose/nose-point-down": 0.35, "nose/nose-scale-horiz-incr": 0.2, "mouth/mouth-scale-horiz-incr": 0.3, "mouth/mouth-laugh-lines-in": 0.5, "eyes/*-eye-bag-incr": 0.5, "forehead/forehead-scale-vert-incr": 0.35}},
    "loser": {"macro": {"caucasian-male-young": 0.7, "caucasian-male-old": 0.3}, "skin": f"{SYSTEM}/skins/young_caucasian_male2", "eyes": "blue", "brows": "009", "hair": "short04", "wear": SUIT,
              "face": {"head/head-rectangular": 0.35, "chin/chin-width-decr": 0.25, "nose/nose-scale-vert-incr": 0.35, "nose/nose-hump-incr": 0.25, "cheek/*-cheek-volume-decr": 0.4, "mouth/mouth-upperlip-volume-decr": 0.4, "eyebrows/eyebrows-trans-down": 0.3}},
    "referee": {"macro": {"caucasian-male-young": 0.4, "caucasian-male-old": 0.6}, "skin": f"{SYSTEM}/skins/middleage_caucasian_male", "eyes": "brown", "brows": "012", "hair": "short01", "wear": SHIRT,
                "face": {"head/head-square": 0.35, "chin/chin-jaw-drop-incr": 0.3, "nose/nose-scale-vert-incr": 0.3, "nose/nose-scale-horiz-incr": 0.3, "cheek/*-cheek-bones-incr": 0.4, "mouth/mouth-laugh-lines-in": 0.5, "eyebrows/eyebrows-trans-down": 0.4}},
    "alley": {"macro": {"caucasian-male-young": 0.25, "caucasian-male-old": 0.75}, "skin": f"{SYSTEM}/skins/old_caucasian_male", "eyes": "brown", "brows": "001", "hair": "short04", "wear": {**SUIT, "hat": f"{SYSTEM}/clothes/fedora01"},
              "face": {"head/head-round": 0.35, "chin/chin-height-decr": 0.25, "nose/nose-scale-horiz-incr": 0.4, "nose/nose-scale-vert-incr": 0.2, "ears/*-ear-scale-incr": 0.5, "mouth/mouth-laugh-lines-in": 0.6, "eyes/*-eye-bag-incr": 0.5, "cheek/*-cheek-volume-incr": 0.2}},
}
UNITS = {"blink": ["eye-left-closure", "eye-right-closure"], "frown": ["eyebrows-left-down", "eyebrows-right-down", "eye-left-slit", "eye-right-slit"],
         "talk": ["mouth-open"], "press": ["mouth-compression"], "raise": ["eyebrows-left-up", "eyebrows-right-up"],
         "smile": ["mouth-corner-puller"]}
GAZE_DEG = 20.0                                           # the "gaze" expression: the eyeballs turned to his left
NECK = {"fromZ": 0.80, "halfX": 0.085}       # without clothes, the skin shown: head, neck and a little under the collar (fractions of height)
TEXTURE = {"skin": 2048, "clothes": 2048, "default": 1024}


def read_mesh(path, group=None):
    """(vertices, faces as vertex index tuples, faces as UV index tuples, UVs) of an obj file (one group of it)."""
    v, vt, f, ft, current = [], [], [], [], None
    for line in Path(path).read_text().splitlines():
        k, *r = line.split() or [""]
        if k == "v": v.append([float(c) for c in r[:3]])
        elif k == "vt": vt.append([float(c) for c in r[:2]])
        elif k == "g": current = r[0] if r else None
        elif k == "f" and (group is None or current == group):
            c = [p.split("/") for p in r]; f.append([int(p[0]) - 1 for p in c]); ft.append([int(p[1]) - 1 for p in c])
    quad = lambda rows: np.array([r if len(r) == 4 else [*r, -1] for r in rows], dtype=np.int32)
    return np.array(v), quad(f), quad(ft), np.array(vt)


def read_fit(path):
    """How a part hangs on the base mesh: (three vertices each of its own follows, their weights, offsets, scale rules, the base vertices it hides)."""
    refs, w, off, scales, hidden, mode = [], [], [], {}, set(), None
    for line in Path(path).read_text().splitlines():
        r = line.split()
        if not r or line.startswith("#"): continue
        if r[0] in ("verts", "delete_verts"): mode = r[0]
        elif r[0][1:] == "_scale": scales["xyz".index(r[0][0])] = (int(r[1]), int(r[2]), float(r[3]))
        elif mode == "verts" and r[0].lstrip("-").isdigit():
            if len(r) == 1: refs.append([int(r[0])] * 3); w.append([1, 0, 0]); off.append([0, 0, 0])
            else: refs.append([int(c) for c in r[:3]]); w.append([float(c) for c in r[3:6]]); off.append([float(c) for c in r[6:9]])
        elif mode == "delete_verts" and r[0].isdigit():
            k = 0
            while k < len(r):
                if k + 2 < len(r) and r[k + 1] == "-": hidden.update(range(int(r[k]), int(r[k + 2]) + 1)); k += 3
                else: hidden.add(int(r[k])); k += 1
    return np.array(refs), np.array(w), np.array(off), scales, hidden


def fitted(v, fit):
    refs, w, off, scales, _ = fit
    k = np.array([abs(v[scales[a][0], a] - v[scales[a][1], a]) / scales[a][2] if a in scales else 1.0 for a in range(3)])
    return (v[refs] * w[..., None]).sum(axis=1) + off * k


def turned(eyes, angle):
    """Both eyeballs turned about their own middles, about the upright axis (MakeHuman's y)."""
    out = eyes.copy()
    for side in (eyes[:, 0] > 0, eyes[:, 0] <= 0):
        c = (eyes[side].min(axis=0) + eyes[side].max(axis=0)) / 2
        d = eyes[side] - c
        out[side] = c + np.stack([d[:, 0] * math.cos(angle) + d[:, 2] * math.sin(angle), d[:, 1], -d[:, 0] * math.sin(angle) + d[:, 2] * math.cos(angle)], axis=1)
    return out


def person(data, packs, spec):
    """The person's base mesh: the figure's body with this face."""
    v = base.read_obj(data / "3dobjs/base.obj", "body")[0]
    plain = v.copy()
    for path, k in base.macro_targets(data, base.CFG["macro"]):
        i, d = base.read_target(path); plain[i] += k * d
    own = plain.copy()
    macro = data / "targets/macrodetails"
    for races, sign in (({f"{r}-male-young": 1 / 3 for r in base.CFG["races"]}, -1), (spec["macro"], 1)):
        for name, k in races.items():
            i, d = base.read_target(macro / f"{name}.target"); own[i] += sign * k * d
    for name, k in spec["face"].items():
        for side in ("l", "r") if "*" in name else ("",):
            i, d = base.read_target(data / "targets" / f"{name.replace('*', side)}.target"); own[i] += k * d
    # the face is its own; from the middle of the neck down it is the shared body
    skel = json.loads((data / "rigs/default.mhskel").read_text())["joints"]
    lo, hi = plain[skel["neck01____head"]].mean(axis=0)[1], plain[skel["head____head"]].mean(axis=0)[1]
    s = np.clip((plain[:, 1] - lo) / (hi - lo), 0, 1); s = (s * s * (3 - 2 * s))[:, None]
    arms = np.abs(plain[:, 0]) > 1.6; s[arms] = 0
    return plain, plain + (own - plain) * s


def weights(data, n):
    """Bone weights of every base vertex, in the figure's own bones: a dense (vertices, bones) table."""
    bones = json.loads((data / "rigs/default.mhskel").read_text())["bones"]
    names = [b for b in bones if base.kept(b)]
    table = np.zeros((n, len(names)))
    for bone, vw in json.loads((data / "rigs/default_weights.mhw").read_text())["weights"].items():
        b = bone
        while not base.kept(b): b = bones[b]["parent"]
        for i, w in vw: table[i, names.index(b)] += w
    return table, names


def texture(src, name, size, alpha):
    im = Image.open(src); im = im.convert("RGBA" if alpha else "RGB")
    if im.width > size: im = im.resize((size, size), Image.LANCZOS)
    to = OUT / f"{name}.{'png' if alpha else 'jpg'}"
    im.save(to, **({} if alpha else {"quality": 90})); return to.name


def only_used(path, uvs, faces, size=2048):
    """Blank everything on a skin texture that the shown faces do not use."""
    from PIL import ImageDraw, ImageFilter
    im = Image.open(path).convert("RGB"); w, h = im.size
    mask = Image.new("L", im.size); d = ImageDraw.Draw(mask)
    for f in faces: d.polygon([(uvs[i][0] * w, (1 - uvs[i][1]) * h) for i in f if i >= 0], fill=255)
    mask = mask.filter(ImageFilter.MaxFilter(9))
    flat = Image.new("RGB", im.size, tuple(int(c) for c in np.asarray(im)[np.asarray(mask) > 0].mean(axis=0)))
    flat.paste(im, mask=mask); flat.save(path)


def main():
    data, packs = Path(sys.argv[1]), Path(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    _, skin_f, skin_t, skin_uv = read_mesh(data / "3dobjs/base.obj", "body")
    for name in sys.argv[3:] or PEOPLE:
        spec = PEOPLE[name]
        plain, v = person(data, packs, spec)
        used = np.unique(skin_f); ground, top = plain[used, 1].min(), plain[used, 1].max()
        norm = lambda p: np.stack([p[:, 0], -p[:, 2], p[:, 1] - ground], axis=1) / (top - ground)
        table, bones = weights(data, len(v))
        faces_of = {k: v.copy() for k in UNITS}
        for k, units in UNITS.items():
            for u in units:
                i, d = base.read_target(data / f"targets/expression/units/caucasian/{u}.target"); faces_of[k][i] += d
        wear = spec.get("wear", {})
        parts = {**{k: packs / p for k, p in FACE.items()}, "brows": packs / f"{SYSTEM}/eyebrows/eyebrow{spec['brows']}", **({"hair": packs / f"{SYSTEM}/hair/{spec['hair']}"} if "hair" in spec else {}), **{k: packs / p for k, p in wear.items()}}
        store, info, hidden = {}, {"parts": {}, "bones": bones}, set()

        def keep(part, verts, f, t, uv, w, shapes, tex):
            use = np.unique(f[f >= 0]); new = np.full(len(verts), -1); new[use] = np.arange(len(use))
            corners = f >= 0
            store.update({f"{part}/verts": norm(verts)[use].astype(np.float32), f"{part}/faces": np.where(corners, new[np.maximum(f, 0)], -1).astype(np.int32), f"{part}/uv": uv[np.maximum(t, 0)].astype(np.float32),
                          f"{part}/weights": w[use].astype(np.float16)})
            for k, moved in shapes.items():
                d = norm(moved)[use] - norm(verts)[use]
                if np.abs(d).max() > 1e-5: store[f"{part}/shape/{k}"] = d.astype(np.float32)
            info["parts"][part] = tex

        for part, folder in parts.items():
            fit = read_fit(next(folder.glob("*.mhclo"))); _, f, t, uv = read_mesh(next(folder.glob("*.obj")))
            if part in wear: hidden |= fit[4]
            w = (table[fit[0]] * np.clip(fit[1], 0, None)[..., None]).sum(axis=1); w /= np.maximum(w.sum(axis=1, keepdims=True), 1e-6)
            mat = {l.split()[0]: l.split()[1] for l in next(folder.glob("*.mhmat")).read_text().splitlines() if len(l.split()) == 2} if part != "eyes" else {"diffuseTexture": f"../materials/{spec['eyes']}_eye.png"}
            alpha = part in ("eyes", "lashes", "brows", "hair"); size = TEXTURE.get(part, TEXTURE["default"])
            stem = f"eye-{spec['eyes']}" if part == "eyes" else folder.name
            tex = {"color": texture(folder / mat["diffuseTexture"], stem, size, alpha)}
            if "normalmapTexture" in mat: tex["normal"] = texture(folder / mat["normalmapTexture"], f"{folder.name}-normal", size, False)
            at = fitted(v, fit)
            shapes = {k: fitted(m, fit) for k, m in faces_of.items()} if part not in wear and part != "hair" else {}
            if part == "eyes":
                shapes["gaze"] = turned(at, math.radians(GAZE_DEG))
            keep(part, at, f, t, uv, w, shapes, tex)
        # the skin that shows: all of it but what clothes hide; without clothes, the head and neck, or (bare) all but the feet
        region = np.array([base.region_of(b) for b in np.array(bones)[table.argmax(axis=1)]])
        show = ~np.isin(np.arange(len(v)), list(hidden)) if wear else region != "foot" if spec.get("bare") else (norm(v)[:, 2] > NECK["fromZ"]) & (np.abs(norm(v)[:, 0]) < NECK["halfX"])
        if "boots" in wear: show &= region != "foot"
        if "gloves" in wear: show &= region != "hand"
        on = np.all(show[skin_f], axis=1)
        skin = packs / spec["skin"]; tex = {"color": texture(next(p for p in skin.glob("*.png") if "NRM" not in p.name and "SPEC" not in p.name), f"skin-{name}", TEXTURE["skin"], False)}
        only_used(OUT / tex["color"], skin_uv, skin_t[on])
        keep("skin", v, skin_f[on], skin_t[on], skin_uv, table / np.maximum(table.sum(axis=1, keepdims=True), 1e-6), faces_of, tex)
        np.savez_compressed(OUT / f"{name}.npz", info=json.dumps(info), **store)
        print(name, {k: len(store[f"{k}/verts"]) for k in info["parts"]}, (OUT / f"{name}.npz").stat().st_size >> 10, "KB", flush=True)


if __name__ == "__main__":
    main()
