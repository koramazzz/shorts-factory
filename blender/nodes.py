"""A thin layer over Blender's shader nodes so materials read as recipes, not socket bookkeeping."""
import bpy


def _socket(sockets, name, kind=None):
    for s in sockets:
        if s.name == name and s.enabled and (kind is None or s.type == kind):
            return s
    raise KeyError(f"no socket {name} ({kind})")


class Graph:
    """Builds one node tree. Inputs are given as constants or as (node, output name) pairs."""

    def __init__(self, tree):
        self.tree = tree

    def node(self, kind, inputs=None, **props):
        n = self.tree.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for name, value in (inputs or {}).items():
            self.set(n, name, value)
        return n

    def set(self, node, name, value):
        kind = None
        if isinstance(name, tuple):
            name, kind = name
        sock = _socket(node.inputs, name, kind)
        if isinstance(value, tuple) and value and isinstance(value[0], bpy.types.Node):
            src, out = value
            self.tree.links.new(_socket(src.outputs, out) if isinstance(out, str) else src.outputs[out], sock)
        else:
            sock.default_value = value

    # ---- shortcuts used by several materials ----
    def coords(self, space="Object"):
        return (self.node("ShaderNodeTexCoord"), space)

    def noise(self, vector, scale, detail=6.0, roughness=0.55):
        return self.node("ShaderNodeTexNoise", {"Vector": vector, "Scale": scale, "Detail": detail, "Roughness": roughness})

    def mix(self, factor, a, b):
        m = self.node("ShaderNodeMix", data_type="RGBA")
        self.set(m, ("Factor", "VALUE"), factor)
        self.set(m, ("A", "RGBA"), a)
        self.set(m, ("B", "RGBA"), b)
        return (m, 2)  # the colour result

    def multiply(self, a, b):
        m = self.node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        self.set(m, ("Factor", "VALUE"), 1.0)
        self.set(m, ("A", "RGBA"), a)
        self.set(m, ("B", "RGBA"), b)
        return (m, 2)

    def ramp(self, factor, stops):
        r = self.node("ShaderNodeValToRGB")
        self.set(r, "Factor", factor)
        els = r.color_ramp.elements
        while len(els) > 2:
            els.remove(els[-1])
        for i, (pos, col) in enumerate(stops):
            e = els[i] if i < 2 else els.new(pos)
            e.position, e.color = pos, (*col, 1.0) if len(col) == 3 else col
        return r

    def math(self, op, a, b=0.0):
        """A Math node; a and b are constants or (node, output) pairs. Its two inputs share a name,
        so they are wired by position."""
        n = self.tree.nodes.new("ShaderNodeMath")
        n.operation = op
        for sock, v in zip(n.inputs[:2], (a, b)):
            if isinstance(v, tuple):
                self.tree.links.new(v[0].outputs[v[1]] if isinstance(v[1], int) else _socket(v[0].outputs, v[1]), sock)
            else:
                sock.default_value = v
        return n

    def bump(self, height, strength, distance, normal=None):
        inputs = {"Height": height, "Strength": strength, "Distance": distance}
        if normal is not None:
            inputs["Normal"] = normal
        return self.node("ShaderNodeBump", inputs)

    def principled(self, **inputs):
        return self.node("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in inputs.items()})


def material(name, build):
    """A new node material whose surface is whatever build(graph) returns (a BSDF node)."""
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree if mat.node_tree else None
    if tree is None:
        mat.use_nodes = True
        tree = mat.node_tree
    for n in list(tree.nodes):
        tree.nodes.remove(n)
    g = Graph(tree)
    out = g.node("ShaderNodeOutputMaterial")
    g.tree.links.new(build(g).outputs[0], out.inputs["Surface"])
    return mat
