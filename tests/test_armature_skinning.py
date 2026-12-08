import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa
from mathutils import Vector


def t():
    empty_scene()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=4, location=(0, 0, 2), vertices=16)
    arm_mesh = bpy.context.object; arm_mesh.name = "Arm"
    # add loop cuts so the cylinder can bend
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=12); bpy.ops.object.mode_set(mode="OBJECT")
    sk = load("blender-armature-skinning", "armature_skin.py")
    r = sk["run"](armature="Rig", mesh="Arm", bind="NEAREST", bones=[
        {"name": "upper", "head": [0, 0, 0], "tail": [0, 0, 2]},
        {"name": "lower", "head": [0, 0, 2], "tail": [0, 0, 3.5], "parent": "upper", "connect": True},
        {"name": "hand", "head": [0, 0, 3.5], "tail": [0, 0, 4], "parent": "lower", "connect": True}],
        ik={"bone": "lower", "target": "IK_Target", "chain_count": 2})
    measure("run", r)
    rig = bpy.data.objects["Rig"]; b = rig.data.bones
    need([x.name for x in b] == ["upper", "lower", "hand"], "bones")
    need(b["lower"].parent == b["upper"] and b["lower"].use_connect, "parent/connect")
    need(arm_mesh.parent == rig and arm_mesh.modifiers[0].type == "ARMATURE", "bind")
    need(near((arm_mesh.matrix_world.translation - Vector((0, 0, 2))).length, 0, 1e-5), "mesh moved by parenting")
    g = {vg.index: vg.name for vg in arm_mesh.vertex_groups}
    bad_low = bad_hi = 0
    for v in arm_mesh.data.vertices:
        z = (arm_mesh.matrix_world @ v.co).z
        w = {g[x.group]: x.weight for x in v.groups}
        if z < 1 and w.get("upper", 0) < 0.5: bad_low += 1
        if z > 3.6 and w.get("hand", 0) < 0.5: bad_hi += 1
    need(bad_low == 0 and bad_hi == 0, f"weights wrong: low {bad_low}, high {bad_hi}")
    # IK: move target sideways; the lower chain must follow, the mesh must deform
    tgt = bpy.data.objects["IK_Target"]
    c = rig.pose.bones["lower"].constraints[0]
    need(c.type == "IK" and c.target == tgt and c.chain_count == 2, "IK setup")
    tgt.location = (1.5, 0, 3)
    bpy.context.view_layer.update()
    tip = rig.matrix_world @ rig.pose.bones["lower"].tail
    measure("ik_tip", [round(x, 3) for x in tip])
    need(tip.x > 0.5, "IK did not bend the chain toward the target")
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm_mesh.evaluated_get(dg)
    maxx = max((ev.matrix_world @ v.co).x for v in ev.data.vertices)
    measure("deformed_max_x", round(maxx, 3))
    need(maxx > 0.8, "mesh did not follow the bones")


main(t)
