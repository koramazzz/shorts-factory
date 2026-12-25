"""Uniforms in real cloth on a figure in a kit's jersey and pants: a colour for each piece, a stripe round the sleeves and the
socks, a seam down the pants. Neutral colours only: no team's, no number, no name."""
import bmesh

from .person import fabric


def wear(fig, name, cloth, folds, stripes, hands=None):
    """cloth: colours of the jersey, pants, sleeves (under the jersey), socks, stripe and gloves, and "pins": pinstripes for a piece (see person.fabric); folds: how deep each creases (m);
    stripes: where they run on the socks (heights) and the jersey's sleeves (shares of the arm), how far to the side the pants'
    seam is, where the gloves start, how thick an arm is, how wide the border along a garment's open edges is ("trim", m, if any), and (if any) how wide a jersey's button band is to either side and from where up its collar is; hands: a material for bare hands instead of gloves."""
    border = (cloth["stripe"], stripes["trim"]) if "trim" in stripes else None
    paint = {k: fabric(f"{name} {k}", cloth[k], depth, cloth.get("pins", {}).get(k), border if k in ("jersey", "pants") else None) for k, depth in folds.items()}
    for obj in fig.root.children_recursive:
        used = {slot.material for slot in obj.material_slots}
        worn = obj.name.split(" ")[-1].split(".")[0]
        if fig.mats["kit"] in used:
            _paint(obj, fig, [paint[worn], paint["stripe"]], _on_seam if worn == "pants" else _on_sleeve, stripes)
            if border:
                mark_edges(obj, stripes["waist"], fig.h)
        elif fig.mats["vinyl"] in used and worn == "body":
            _paint(obj, fig, [paint["sleeves"], hands or paint["gloves"], paint["socks"], paint["stripe"]], _under, stripes)
        elif worn == "shoe":
            obj.material_slots[0].material = paint["gloves"]
    return fig


def _paint(obj, fig, mats, which, stripes):
    """Give each face of obj, a mesh in its rest pose, one of mats: which(stripes, centre as a fraction of height, normal, arm share).
    The mesh is first cut along the stripes' edges, so they are clean."""
    obj.data.materials.clear()
    for m in mats:
        obj.data.materials.append(m)
    head = {b.name: b.head_local.copy() for b in fig.root.data.bones}
    arms = {side: (head[f"upperarm01{side}"], head[f"wrist{side}"] - head[f"upperarm01{side}"]) for side in (".L", ".R")}

    def arm_share(p):
        a, arm = arms[".L" if p.x > 0 else ".R"]
        along = (p - a).dot(arm) / arm.length_squared
        return along if (p - a - arm * along).length < stripes["armR"] * fig.h else -1.0

    def cut(chosen, at, normal):
        faces = [f for f in bm.faces if chosen(f.calc_center_median())]
        bmesh.ops.bisect_plane(bm, geom=list({g for f in faces for g in (f, *f.edges, *f.verts)}), plane_co=at, plane_no=normal, dist=1e-5)

    bm = bmesh.new(); bm.from_mesh(obj.data)
    for side in (-1, 1) if "placket" in stripes else ():
        cut(lambda c: c.z > 0.4 * fig.h and abs(c.x) < 0.06 * fig.h, (side * stripes["placket"] * fig.h, 0.0, 0.0), (1.0, 0.0, 0.0))
    if "collar" in stripes:
        cut(lambda c: c.z > 0.75 * fig.h and abs(c.x) < 0.12 * fig.h, (0.0, 0.0, stripes["collar"] * fig.h), (0.0, 0.0, 1.0))
    for z in stripes["socks"]:
        cut(lambda c: c.z < 0.3 * fig.h, (0.0, 0.0, z * fig.h), (0.0, 0.0, 1.0))
    for side, (a, arm) in arms.items():
        for share in (*stripes["sleeve"], stripes["glove"]):
            cut(lambda c: (c.x > 0) == (side == ".L") and arm_share(c) > 0.2, a + arm * share, arm)
    bm.to_mesh(obj.data); bm.free()
    for f in obj.data.polygons:
        f.material_index = which(stripes, f.center / fig.h, f.normal, arm_share(f.center))


def mark_edges(obj, waist, tall):
    """Store on each vertex of a garment how far it is from the nearest open edge (neck, armholes, legs), leaving out the edges
    at the waist (between these shares of his height tall), for a border drawn by fabric()'s trim."""
    bm = bmesh.new(); bm.from_mesh(obj.data)
    ends = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges if e.is_boundary and not waist[0] * tall < e.verts[0].co.z < waist[1] * tall]
    bm.free()
    def away(p):
        return min((p - (a + (b - a) * min(1.0, max(0.0, (p - a).dot(b - a) / max((b - a).length_squared, 1e-12))))).length for a, b in ends)
    obj.data.attributes.new("edge", "FLOAT", "POINT").data.foreach_set("value", [away(v.co) for v in obj.data.vertices])


def _on_seam(stripes, c, n, arm):
    return int(abs(n.x) > stripes["seam"] and c.x * n.x > 0)


def _on_sleeve(stripes, c, n, arm):
    buttons = abs(c.x) < stripes.get("placket", 0.0) and n.y < -0.2
    collar = c.z > stripes.get("collar", 9.0) and abs(c.x) < 0.09
    return int(buttons or collar or stripes["sleeve"][0] < arm < stripes["sleeve"][1])


def _under(stripes, c, n, arm):
    if c.z > 0.35:
        return int(arm > stripes["glove"])
    return 3 if stripes["socks"][0] < c.z < stripes["socks"][1] else 2


def tuck(fig, half_wide, below):
    """Cut away the skin that a loose collar covers, so that it never shows through the shoulders."""
    _cut_skin(fig, lambda x, z: x > half_wide and z < below)


def cover(fig, boxes):
    """Cut away a bare man's skin that his clothes cover: boxes of (from, to, half width), shares of his height."""
    _cut_skin(fig, lambda x, z: any(low < z < high and x < half for low, high, half in boxes))


def _cut_skin(fig, gone):
    skin = fig.person.parts["skin"].data
    bm = bmesh.new(); bm.from_mesh(skin)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if gone(abs(v.co.x) / fig.h, v.co.z / fig.h)], context="VERTS")
    bm.to_mesh(skin); bm.free()
