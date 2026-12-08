"""Build a bone chain, bind a mesh, add IK. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/armature_skin.py").read())
    __result__ = run(armature="Rig", mesh="Arm",
        bones=[{"name": "upper", "head": [0,0,0], "tail": [0,0,2]},
               {"name": "lower", "head": [0,0,2], "tail": [0,0,3.5], "parent": "upper", "connect": True},
               {"name": "hand",  "head": [0,0,3.5], "tail": [0,0,4], "parent": "lower", "connect": True}],
        bind="NEAREST", ik={"bone": "lower", "target": "IK_Target", "chain_count": 2})
"""
import bpy
from mathutils import Vector
from mathutils.geometry import intersect_point_line


def _mode(obj, mode):
    vl = bpy.context.view_layer
    if vl.objects.active is not None and vl.objects.active.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in vl.objects:
        o.select_set(False)
    vl.objects.active = obj
    obj.select_set(True)
    if mode != "OBJECT":
        bpy.ops.object.mode_set(mode=mode)


def build_armature(name, bones, location=(0, 0, 0)):
    """bones: list of {name, head, tail, parent?, connect?, roll?, deform?} in ARMATURE-LOCAL space."""
    arm = bpy.data.objects.get(name)
    if arm is None:
        arm = bpy.data.objects.new(name, bpy.data.armatures.new(name))
        bpy.context.scene.collection.objects.link(arm)
        arm.location = location
    _mode(arm, "EDIT")                      # edit_bones only exist in EDIT mode
    try:
        eb = arm.data.edit_bones
        for spec in bones:
            b = eb.get(spec["name"]) or eb.new(spec["name"])
            b.head, b.tail = Vector(spec["head"]), Vector(spec["tail"])
            b.roll = spec.get("roll", 0.0)
            b.use_deform = spec.get("deform", True)
        for spec in bones:                  # second pass: parents exist now
            if spec.get("parent"):
                b = eb[spec["name"]]
                b.parent = eb[spec["parent"]]
                b.use_connect = spec.get("connect", False)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")   # leaving EDIT writes edit_bones back to bones
    return arm


def _seg_dist(p, a, b):
    t = max(0.0, min(1.0, intersect_point_line(p, a, b)[1]))
    return (p - a.lerp(b, t)).length


def bind_nearest(mesh, armature, blend=0.25, limit=2):
    """Deterministic weights from distance to each deform bone segment (no heat solve, works headless)."""
    me, arm = bpy.data.objects[mesh], bpy.data.objects[armature]
    segs = [(b.name, arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local) for b in arm.data.bones if b.use_deform]
    groups = {n: (me.vertex_groups.get(n) or me.vertex_groups.new(name=n)) for n, _, _ in segs}
    for v in me.data.vertices:
        p = me.matrix_world @ v.co
        d = sorted((_seg_dist(p, a, b), n) for n, a, b in segs)[:limit]
        w = [1.0 / (x + blend) ** 4 for x, _ in d]
        s = sum(w)
        for (_, n), wi in zip(d, w):
            groups[n].add([v.index], wi / s, "REPLACE")
    _parent_with_modifier(me, arm)


def bind_auto(mesh, armature):
    """Blender's heat weights (Ctrl+P > With Automatic Weights). Can fail on non-manifold meshes."""
    me, arm = bpy.data.objects[mesh], bpy.data.objects[armature]
    _mode(arm, "OBJECT")
    me.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    empty = [vg.name for vg in me.vertex_groups if not any(g.group == vg.index for v in me.data.vertices for g in v.groups)]
    return {"empty_groups": empty}


def _parent_with_modifier(me, arm):
    mw = me.matrix_world.copy()
    me.parent = arm
    me.matrix_parent_inverse = arm.matrix_world.inverted()
    me.matrix_world = mw
    mod = next((m for m in me.modifiers if m.type == "ARMATURE"), None) or me.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    me.modifiers.move(me.modifiers.find(mod.name), 0)


def add_ik(armature, bone, target, chain_count=2, pole=None, pole_angle=0.0, target_bone=None):
    arm = bpy.data.objects[armature]
    tgt = bpy.data.objects.get(target)
    if tgt is None:
        tgt = bpy.data.objects.new(target, None)
        bpy.context.scene.collection.objects.link(tgt)
        tgt.location = arm.matrix_world @ arm.data.bones[bone].tail_local
    c = arm.pose.bones[bone].constraints.new("IK")
    c.target = tgt
    if target_bone:
        c.subtarget = target_bone
    c.chain_count = chain_count          # 0 = whole chain to the root: almost never what you want
    if pole:
        c.pole_target = bpy.data.objects[pole]
        c.pole_angle = pole_angle
    return c.name


def run(armature, bones, mesh=None, bind="NEAREST", ik=None):
    arm = build_armature(armature, bones)
    res = {"armature": arm.name, "bones": [b.name for b in arm.data.bones]}
    if mesh:
        res["bind"] = bind_auto(mesh, armature) if bind == "AUTO" else (bind_nearest(mesh, armature) or "nearest")
    if ik:
        res["ik"] = add_ik(armature, **ik)
    return res


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
