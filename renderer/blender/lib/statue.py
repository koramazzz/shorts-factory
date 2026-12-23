"""Figures that hold one pose, frozen into a plain mesh. A background of standing men costs almost
nothing this way: every copy shares one mesh, and moving it re-computes no skeleton."""
import bpy

from . import mesh


class Statue:
    """What a posed figure looks like now, as one mesh in the figure's own place; the figure itself
    is removed. Pose the figure, and stand it on the origin facing -Y, first."""

    def __init__(self, fig):
        name = fig.name
        parts = [o for o in fig.root.children_recursive if o.type == "MESH"]
        frozen = [self._freeze(o) for o in parts]
        with bpy.context.temp_override(active_object=frozen[0], selected_editable_objects=frozen):
            bpy.ops.object.join()
        self.data = frozen[0].data
        self.data.name = f"{name} statue"
        for obj in (frozen[0], *parts, fig.root):
            bpy.data.objects.remove(obj)

    @staticmethod
    def _freeze(obj):
        deps = bpy.context.evaluated_depsgraph_get()
        shape = obj.evaluated_get(deps)
        data = bpy.data.meshes.new_from_object(shape)
        data.transform(shape.matrix_world)
        return mesh.link(bpy.data.objects.new(obj.name, data))

    def copy(self, name):
        """Another man in this pose; place and turn the object it returns."""
        return mesh.link(bpy.data.objects.new(name, self.data))
