"""Build, lint and (optionally) apply a modifier stack. Blender 4.2+ / 5.x.

Use inside Blender:
    exec(open(r"<skill>/scripts/modifier_stack.py").read())
    __result__ = run(object="Rail", stack=[{"type": "BEVEL", "params": {"width": 0.05, "segments": 3}},
                                           {"type": "ARRAY", "params": {"count": 5}}])
Or headless:
    blender -b in.blend --python modifier_stack.py -- '{"object": "Rail", "stack": [...], "_save": "out.blend"}'
"""
import bpy
from mathutils import Matrix

# Params whose value is an object name and must be resolved to an Object.
_OBJECT_PARAMS = {"object", "mirror_object", "offset_object", "start_cap", "end_cap", "target", "auxiliary_target"}

# Rough "where it belongs" rank for the clear-cut cases only. Lower = earlier in the stack.
# Array/Curve/Screw are left out on purpose: Bevel->Array and Array->Bevel are both valid
# (bevel each copy vs bevel the merged result).
_RANK = {
    "ARMATURE": -1, "MIRROR": 0,
    "BOOLEAN": 4, "SOLIDIFY": 6, "BEVEL": 7,
    "SUBSURF": 8, "MULTIRES": 8,
    "DECIMATE": 10, "WEIGHTED_NORMAL": 11, "TRIANGULATE": 12,
}


def apply_scale(obj):
    """Bake object scale into mesh data (no bpy.ops, safe in background). Returns old scale."""
    old = tuple(obj.scale)
    if obj.type != "MESH" or all(abs(s - 1) < 1e-6 for s in old):
        return old
    if obj.data.users > 1:
        obj.data = obj.data.copy()  # do not scale other users of a shared mesh
    obj.data.transform(Matrix.Diagonal((*old, 1.0)))
    obj.scale = (1, 1, 1)
    obj.data.update()
    return old


def add_modifier(obj, type, name=None, params=None):
    mod = obj.modifiers.new(name=name or type.title(), type=type)
    for key, val in (params or {}).items():
        if key in _OBJECT_PARAMS and isinstance(val, str):
            target = bpy.data.objects.get(val)
            if target is None:
                raise ValueError(f"{type}.{key}: object '{val}' not found")
            val = target
        if not hasattr(mod, key):
            raise AttributeError(f"{type} modifier has no property '{key}'")
        setattr(mod, key, tuple(val) if isinstance(val, list) else val)
    return mod


def lint_stack(obj):
    """Return a list of human-readable warnings about the stack order and setup."""
    warns = []
    mods = list(obj.modifiers)
    if any(abs(s - 1) > 1e-4 for s in obj.scale):
        warns.append(f"unapplied scale {tuple(round(s, 3) for s in obj.scale)}: Bevel/Solidify/Array offsets will be uneven")
    if any(s < 0 for s in obj.scale):
        warns.append("negative scale: normals flip after apply")
    for i, a in enumerate(mods):
        for b in mods[i + 1:]:
            ra, rb = _RANK.get(a.type), _RANK.get(b.type)
            if ra is not None and rb is not None and ra > rb and a.type != b.type:
                warns.append(f"'{a.name}' ({a.type}) is above '{b.name}' ({b.type}); usual order puts {b.type} first")
        if a.type == "BOOLEAN" and getattr(a, "operand_type", "OBJECT") == "OBJECT":
            if a.object is None:
                warns.append(f"'{a.name}': Boolean has no cutter object")
            elif a.object.visible_get() or not a.object.hide_render:
                warns.append(f"'{a.name}': cutter '{a.object.name}' is still visible/renderable (set display_type='WIRE', hide_render=True)")
        if a.type == "MIRROR" and a.use_clip is False and a.use_mirror_merge is False:
            warns.append(f"'{a.name}': Mirror without merge/clip leaves a seam at the centre")
        if a.type in {"BEVEL"} and a.limit_method == "NONE":
            warns.append(f"'{a.name}': Bevel with limit_method NONE bevels every edge (use ANGLE)")
    return warns


def evaluated_dimensions(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    return [round(v, 6) for v in obj.evaluated_get(dg).dimensions]


def apply_all(obj):
    """Apply every modifier without bpy.ops (works headless). Keeps materials, drops shape keys."""
    dg = bpy.context.evaluated_depsgraph_get()
    new_mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = obj.data
    obj.modifiers.clear()
    obj.data = new_mesh
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return len(new_mesh.vertices)


def run(object, stack=None, replace=False, fix_scale=True, apply=False):
    obj = bpy.data.objects.get(object)
    if obj is None:
        raise ValueError(f"object '{object}' not found")
    if fix_scale:
        apply_scale(obj)
    if replace:
        obj.modifiers.clear()
    added = [add_modifier(obj, s["type"], s.get("name"), s.get("params")).name for s in (stack or [])]
    result = {
        "object": obj.name,
        "added": added,
        "stack": [(m.name, m.type) for m in obj.modifiers],
        "warnings": lint_stack(obj),
        "evaluated_dimensions": evaluated_dimensions(obj),
    }
    if apply:
        result["applied_vertex_count"] = apply_all(obj)
    return result


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
