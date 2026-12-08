"""Repeat a mesh along a curve: Array (Fit Curve) + Curve modifier. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/curve_array.py").read())
    __result__ = run(object="Link", curve="Path", axis="X", gap=0.0)
"""
import bpy
from mathutils import Matrix, Vector

_AXIS = {"X": 0, "Y": 1, "Z": 2}


def curve_length(curve_obj):
    """World-space length of the evaluated curve (sum of evaluated mesh edges)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = curve_obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = curve_obj.matrix_world
    length = sum(((mw @ me.vertices[e.vertices[0]].co) - (mw @ me.vertices[e.vertices[1]].co)).length for e in me.edges)
    ev.to_mesh_clear()
    return length


def curve_start(curve_obj):
    sp = curve_obj.data.splines[0]
    p = sp.bezier_points[0].co if sp.type == "BEZIER" else sp.points[0].co.xyz
    return curve_obj.matrix_world @ Vector(p[:3])


def run(object, curve, axis="X", gap=0.0, count=None, snap_to_start=True, merge=False):
    obj, crv = bpy.data.objects[object], bpy.data.objects[curve]
    if crv.type != "CURVE":
        raise TypeError(f"'{curve}' is {crv.type}, need a CURVE object (convert mesh paths first)")
    i = _AXIS[axis]
    # 1. scale must be applied on both or the fit length is wrong
    for o in (obj, crv):
        if any(abs(s - 1) > 1e-4 for s in o.scale) and o.type == "MESH":
            o.data.transform(Matrix.Diagonal((*o.scale, 1)))
            o.scale = (1, 1, 1)
    # 2. the deformed object should sit at the curve start, unrotated
    if snap_to_start:
        obj.rotation_euler = (0, 0, 0)
        obj.location = crv.matrix_world.translation if crv.data.splines else obj.location
    crv.data.use_stretch = True     # let Curve modifier follow the whole length
    crv.data.use_deform_bounds = True

    arr = obj.modifiers.new("CurveArray", "ARRAY")
    arr.use_relative_offset = True
    off = [0.0, 0.0, 0.0]
    off[i] = 1.0 + gap
    arr.relative_offset_displace = off
    if count:
        arr.fit_type, arr.count = "FIXED_COUNT", int(count)
    else:
        arr.fit_type, arr.curve = "FIT_CURVE", crv
    arr.use_merge_vertices = merge

    cm = obj.modifiers.new("FollowCurve", "CURVE")
    cm.object = crv
    cm.deform_axis = f"POS_{axis}"   # must match the Array offset axis

    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    copies = max(1, len(ev.data.vertices) // max(1, len(obj.data.vertices)))
    return {"object": obj.name, "stack": [(m.name, m.type) for m in obj.modifiers],
            "curve_length": round(curve_length(crv), 4), "copies": copies,
            "evaluated_dimensions": [round(v, 4) for v in ev.dimensions]}


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
