"""A real face, and real clothes, on the figure's skeleton: the baked people of assets/people (see tools/bake_people.py). The
faces are invented, nobody's likeness. A person is made of parts (skin, eyes, brows, lashes, teeth, clothes) that bend with the
figure's bones; the face also has expressions (blink, frown, talk, press, raise, smile, and gaze, the eyes to his left), each from 0 to 1."""
import json
from pathlib import Path

import bpy
import numpy as np

from . import mesh
from .nodes import material

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "people"
LOOK = {
    "skin": {"tint": (0.86, 0.74, 0.70), "sss": 0.35, "radius": (1.0, 0.30, 0.16), "scaleM": 0.006, "rough": (0.34, 0.56), "poresM": 0.0004, "flush": {"color": (0.95, 0.52, 0.46), "amount": 0.35}},
    "cloth": {"rough": 0.88, "sheen": 0.25, "weaveM": 0.0006}, "leather": {"rough": 0.45},
    "snow": {"color": (0.80, 0.86, 0.95), "amount": 0.55},
    "subsurf": {"skin": 2, "teeth": 0, "default": 1},
}
CLOTHES = ("clothes", "gloves", "boots")


def _image(name, data=False):
    im = bpy.data.images.load(str(ASSETS / name), check_existing=True)
    if data:
        im.colorspace_settings.name = "Non-Color"
    return im


def _skin(g, tex, tint):
    L = LOOK["skin"]
    colour = g.multiply((g.node("ShaderNodeTexImage", image=_image(tex["color"])), "Color"), (*L["tint"], 1))
    pores = g.noise(g.coords(), 900.0, 4.0)
    patches = g.noise(g.coords(), 60.0, 3.0)
    rough = g.math("ADD", L["rough"][0], (g.math("MULTIPLY", (patches, "Factor") if "Factor" in patches.outputs else (patches, 0), L["rough"][1] - L["rough"][0]), 0))
    return g.principled(Base_Color=colour, Roughness=(rough, 0), Subsurface_Weight=L["sss"], Subsurface_Radius=L["radius"], Subsurface_Scale=L["scaleM"],
                        Normal=(g.bump((pores, 0), 0.35, L["poresM"]), "Normal"))


def _eye(g, tex, tint):
    """The eyeball, and over the iris a clear cornea (the texture's transparent corner) that only shines."""
    im = g.node("ShaderNodeTexImage", image=_image(tex["color"]))
    ball = g.principled(Base_Color=g.multiply((im, "Color"), (0.74, 0.70, 0.68, 1)), Roughness=0.12, Coat_Weight=1.0, Coat_Roughness=0.02)
    clear = g.node("ShaderNodeMixShader")
    links, fresnel = g.tree.links, g.node("ShaderNodeFresnel", {"IOR": 1.38})
    links.new(fresnel.outputs[0], clear.inputs[0]); links.new(g.node("ShaderNodeBsdfTransparent").outputs[0], clear.inputs[1])
    links.new(g.node("ShaderNodeBsdfGlossy", {"Roughness": 0.02}).outputs[0], clear.inputs[2])
    both = g.node("ShaderNodeMixShader")
    links.new(im.outputs["Alpha"], both.inputs[0]); links.new(clear.outputs[0], both.inputs[1]); links.new(ball.outputs[0], both.inputs[2])
    return both


def _hair(g, tex, tint):
    im = g.node("ShaderNodeTexImage", image=_image(tex["color"]))
    return g.principled(Base_Color=g.multiply((im, "Color"), (*tint, 1)), Alpha=(im, "Alpha"), Roughness=0.6)


def _cloth(g, tex, tint, rough=None, folds=0.0, pins=None, trim=None):
    """The garment's own texture, tinted, with snow settling where it faces up; folds: how deep the cloth creases (m)."""
    L, S = LOOK["cloth"], LOOK["snow"]
    if "color" in tex:                                   # a tint's fourth number, if any, is how much of the texture's own colour stays
        image = (g.node("ShaderNodeTexImage", image=_image(tex["color"])), "Color")
        if len(tint) > 3:
            grey = g.node("ShaderNodeHueSaturation", {"Saturation": tint[3]})
            g.tree.links.new(image[0].outputs[image[1]], grey.inputs["Color"])
            image = (grey, "Color")
        colour = g.multiply(image, (*tint[:3], 1))
    elif pins:
        colour = _pinstripes(g, tint, *pins)
    else:
        colour = (*tint, 1)
    if trim:                                             # a border of another colour along the open edges (see uniform.mark_edges)
        edge = g.math("LESS_THAN", (g.node("ShaderNodeAttribute", attribute_name="edge"), "Factor"), trim[1])
        colour = g.mix((edge, 0), colour, (*trim[0], 1))
    up = g.node("ShaderNodeSeparateXYZ"); g.tree.links.new(g.node("ShaderNodeNewGeometry").outputs["Normal"], up.inputs[0])
    flakes = g.ramp((g.noise(g.coords(), 260.0, 5.0), 0), [(0.50, (0, 0, 0)), (0.60, (1, 1, 1))])
    level = g.ramp((up, "Z"), [(0.35, (0, 0, 0)), (0.95, (1, 1, 1))])
    snow = g.math("MULTIPLY", (g.math("MULTIPLY", (flakes, "Color"), (level, "Color")), 0), S["amount"])
    inputs = {"Base_Color": g.mix((snow, 0), colour, (*S["color"], 1)), "Roughness": rough or L["rough"], "Sheen_Weight": L["sheen"] if rough is None else 0.0}
    normal = None
    if "normal" in tex:
        n = g.node("ShaderNodeNormalMap", {"Strength": 1.2}); g.tree.links.new(g.node("ShaderNodeTexImage", image=_image(tex["normal"], True)).outputs["Color"], n.inputs["Color"])
        normal = (n, "Normal")
    if folds:
        normal = (g.bump((g.noise(g.coords(), 13.0, 3.0, 0.55), 0), 0.9, folds, normal), "Normal")
    inputs["Normal"] = (g.bump((g.noise(g.coords(), 1400.0, 2.0), 0), 0.4, L["weaveM"], normal), "Normal")
    return g.principled(**inputs)


def _pinstripes(g, color, line, lines, share):
    """Thin upright lines on cloth: their colour, how many across the garment, and how much of the way between two is line."""
    x = g.node("ShaderNodeSeparateXYZ"); g.tree.links.new(g.node("ShaderNodeTexCoord").outputs["Generated"], x.inputs[0])
    on = g.math("LESS_THAN", (g.math("FRACT", (g.math("MULTIPLY", (x, "X"), float(lines)), 0)), 0), share)
    return g.mix((on, 0), (*color, 1), (*line, 1))


def fabric(name, color, folds=0.0, pins=None, trim=None):
    """Plain cloth of one colour, with the weave and the settled snow of the baked clothes; pins: see _pinstripes; trim: a border's (colour, width in m)."""
    return material(name, lambda g: _cloth(g, {}, color, folds=folds, pins=pins, trim=trim))


MATERIALS = {"skin": _skin, "eyes": _eye, "lashes": _hair, "brows": _hair, "hair": _hair, "teeth": lambda g, t, c: g.principled(Base_Color=(g.node("ShaderNodeTexImage", image=_image(t["color"])), "Color"), Roughness=0.25),
             "clothes": _cloth, "gloves": lambda g, t, c: _cloth(g, t, c, LOOK["leather"]["rough"]), "boots": lambda g, t, c: _cloth(g, t, c, LOOK["leather"]["rough"]),
             "hat": _cloth}
_loaded = {}


def load(name):
    if name not in _loaded:
        d = np.load(ASSETS / f"{name}.npz"); _loaded[name] = (json.loads(str(d["info"])), {k: d[k] for k in d.files if k != "info"})
    return _loaded[name]


class Person:
    """The parts of person `name` hung on a figure; tints: a colour per part (hair, clothes) to multiply its texture by."""

    def __init__(self, fig, name, tints=None):
        info, d = load(name)
        self.dressed = any(p in info["parts"] for p in CLOTHES)
        self.bare = not self.dressed and float(d["skin/verts"][:, 2].min()) < 0.5      # his arms and legs show, not just his head
        self.parts, self.faces = {}, []
        self.skull = self._skull(d["skin/verts"], float(d["eyes/verts"][:, 2].mean()))
        for part, tex in info["parts"].items():
            colour = tuple((tints or {}).get(part, (1.0, 1.0, 1.0)))
            mat = material(f"{fig.name} {part}", lambda g, p=part, t=tex, c=colour: MATERIALS[p](g, t, c))
            self.parts[part] = self._part(fig, part, d, info["bones"], mat)

    @staticmethod
    def _skull(skin, eyes, above=0.02):
        """Centre (at eye height) and half-size of the cranium, fractions of height."""
        top = skin[skin[:, 2] > eyes + above]
        lo, hi = top.min(axis=0), top.max(axis=0)
        return np.array([0.0, (lo[1] + hi[1]) / 2, eyes]), np.array([(hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, hi[2] - eyes])

    def _part(self, fig, part, d, bones, mat):
        faces = [tuple(int(i) for i in f if i >= 0) for f in d[f"{part}/faces"]]
        obj = mesh.mesh_object(f"{fig.name} {part}", d[f"{part}/verts"] * fig.h, faces, mat)
        uv, flat = obj.data.uv_layers.new(name="uv"), d[f"{part}/uv"][d[f"{part}/faces"] >= 0]
        uv.data.foreach_set("uv", flat.ravel())
        w = d[f"{part}/weights"].astype(float)
        for b in np.flatnonzero(w.max(axis=0) > 1e-3):
            group = obj.vertex_groups.new(name=bones[b]); r = np.round(w[:, b], 2)
            for value in np.unique(r[r > 0]):
                group.add(np.flatnonzero(r == value).tolist(), float(value), "REPLACE")
        shapes = {k.split("/")[-1]: v for k, v in d.items() if k.startswith(f"{part}/shape/")}
        if shapes:
            rest = d[f"{part}/verts"]; obj.shape_key_add(name="rest")
            for name, move in shapes.items():
                key = obj.shape_key_add(name=name, from_mix=False); key.value = 0.0
                key.data.foreach_set("co", ((rest + move) * fig.h).astype(np.float32).ravel())
            obj.data.shape_keys.name = f"{fig.name} {part} face"
            self.faces.append(obj.data.shape_keys.key_blocks)
        obj.modifiers.new("skeleton", "ARMATURE").object = fig.root
        obj.parent = fig.root
        fig._subsurf(obj, LOOK["subsurf"].get(part, LOOK["subsurf"]["default"]))
        return obj

    def express(self, **amounts):
        """Set the face: expressions not named rest."""
        for blocks in self.faces:
            for block in blocks[1:]:
                block.value = amounts.get(block.name, 0.0)

    def targets(self):
        return [(block, ("value",)) for blocks in self.faces for block in blocks[1:]]
