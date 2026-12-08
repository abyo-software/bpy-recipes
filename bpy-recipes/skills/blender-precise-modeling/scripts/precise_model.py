"""Dimension-exact modeling: boxes/cylinders by size, applied booleans, and a mesh report
(dimensions, volume, manifold) to prove the result. Blender 4.x / 5.x. 1 Blender unit = 1 m.

    exec(open(r"<skill>/scripts/precise_model.py").read())
    plate = box("Plate", size_mm=(40, 20, 4))
    hole = cylinder("Hole", diameter_mm=6, depth_mm=10)
    boolean("Plate", "Hole", "DIFFERENCE")          # applied, cutter deleted
    __result__ = mesh_report("Plate")
"""
import math

import bmesh
import bpy
from mathutils import Vector

MM = 0.001


def set_display_mm(scene=None):
    """Display lengths in mm. Data stays in metres (unit_settings.scale_length stays 1.0)."""
    us = (scene or bpy.context.scene).unit_settings
    us.system, us.length_unit, us.scale_length = "METRIC", "MILLIMETERS", 1.0


def _mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def box(name, size_mm, center_mm=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size_mm) * MM, verts=bm.verts)   # scale the DATA, object scale stays 1
    obj = _mesh_obj(name, bm)
    obj.location = Vector(center_mm) * MM
    return obj


def cylinder(name, diameter_mm, depth_mm, center_mm=(0, 0, 0), segments=64, axis="Z"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=diameter_mm * MM / 2,
                          radius2=diameter_mm * MM / 2, depth=depth_mm * MM)
    rot = {"Z": None, "X": ("Y", 90), "Y": ("X", 90)}[axis]
    if rot:
        from mathutils import Matrix
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(rot[1]), 3, rot[0]))
    obj = _mesh_obj(name, bm)
    obj.location = Vector(center_mm) * MM
    return obj


def boolean(target, cutter, operation="DIFFERENCE", apply=True, delete_cutter=True, solver="EXACT"):
    t, c = bpy.data.objects[target], bpy.data.objects[cutter]
    m = t.modifiers.new(f"Bool_{cutter}", "BOOLEAN")
    m.operation, m.object = operation, c
    if hasattr(m, "solver"):
        m.solver = solver
    c.display_type = "WIRE"
    c.hide_render = True
    if apply:
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(t.evaluated_get(dg), depsgraph=dg)
        old = t.data
        t.modifiers.remove(m)
        t.data = new
        if old.users == 0:
            bpy.data.meshes.remove(old)
        if delete_cutter:
            me = c.data
            bpy.data.objects.remove(c)
            if me.users == 0:
                bpy.data.meshes.remove(me)
    return t


def mesh_report(name, evaluated=True):
    o = bpy.data.objects[name]
    bm = bmesh.new()
    if evaluated:
        dg = bpy.context.evaluated_depsgraph_get()
        bm.from_object(o, dg)
    else:
        bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    xs = [v.co for v in bm.verts]
    lo = Vector((min(p.x for p in xs), min(p.y for p in xs), min(p.z for p in xs)))
    hi = Vector((max(p.x for p in xs), max(p.y for p in xs), max(p.z for p in xs)))
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    rep = {"name": name,
           "size_mm": [round(v / MM, 4) for v in hi - lo],
           "center_mm": [round(v / MM, 4) for v in (hi + lo) / 2],
           "volume_mm3": round(bm.calc_volume(signed=False) / MM ** 3, 3),
           "area_mm2": round(sum(f.calc_area() for f in bm.faces) / MM ** 2, 3),
           "non_manifold_edges": non_manifold, "watertight": non_manifold == 0,
           "verts": len(bm.verts), "faces": len(bm.faces),
           "modifiers_left": [m.name for m in o.modifiers], "scale": [round(s, 6) for s in o.scale]}
    bm.free()
    return rep


def ray_hits(name, origin_mm, direction=(0, 0, -1)):
    """True if a ray from origin hits the object's (evaluated) surface. Handy to prove a hole is open."""
    o = bpy.data.objects[name]
    dg = bpy.context.evaluated_depsgraph_get()
    inv = o.matrix_world.inverted()
    org = inv @ (Vector(origin_mm) * MM)
    d = (inv.to_3x3() @ Vector(direction)).normalized()
    hit, *_ = o.evaluated_get(dg).ray_cast(org, d)
    return hit


def run(parts, booleans=None, report=None, display_mm=True):
    """parts: [{"kind": "box"|"cylinder", "name", ...kwargs}], booleans: [[target, cutter, op]]."""
    if display_mm:
        set_display_mm()
    for p in parts:
        p = dict(p)
        kind = p.pop("kind")
        (box if kind == "box" else cylinder)(**p)
    for t, c, op in booleans or []:
        boolean(t, c, op)
    return [mesh_report(n) for n in (report or [parts[0]["name"]])]


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
