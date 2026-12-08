import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    sk = load("blender-armature-skinning", "armature_skin.py")
    rd = load("blender-rig-doctor", "rig_doctor.py")
    # Broken fixture: Left/Right names, mesh parented without Armature modifier, a deform bone
    # with no group, >4 influences, unnormalized weights, IK without target.
    sk["build_armature"]("Rig", [
        {"name": "spine", "head": [0, 0, 0], "tail": [0, 0, 1]},
        {"name": "arm_Left", "head": [0.2, 0, 1], "tail": [1, 0, 1], "parent": "spine"},
        {"name": "arm_Right", "head": [-0.2, 0, 1], "tail": [-1, 0, 1], "parent": "spine"},
        {"name": "hand_Left", "head": [1, 0, 1], "tail": [1.3, 0, 1], "parent": "arm_Left", "connect": True},
        {"name": "hand_Right", "head": [-1, 0, 1], "tail": [-1.3, 0, 1], "parent": "arm_Right", "connect": True},
        {"name": "tail", "head": [0, 0.2, 0], "tail": [0, 0.8, 0], "parent": "spine"},
    ])
    bpy.ops.mesh.primitive_cube_add(size=1); body = bpy.context.object; body.name = "Body"
    rig = bpy.data.objects["Rig"]
    body.parent = rig                                    # parented, but NO Armature modifier
    names = ["spine", "arm_Left", "arm_Right", "hand_Left", "hand_Right"]   # 'tail' group missing
    gs = [body.vertex_groups.new(name=n) for n in names]
    for i, v in enumerate(body.data.vertices):
        if i == 0:
            continue                                     # vertex 0: zero weight
        for g in gs:
            g.add([v.index], 0.5, "REPLACE")             # 5 influences, sum 2.5
    c = rig.pose.bones["hand_Left"].constraints.new("IK")  # no target
    before = rd["diagnose"]("Rig")
    kinds = {i["type"] for i in before["issues"]}
    measure("before_kinds", sorted(kinds))
    for k in ["non_standard_side_names", "mesh_without_armature_modifier", "constraint_no_target"]:
        need(k in kinds, f"diagnose missed {k}")
    # after binding the modifier, weight problems become visible
    r = rd["run"]("Rig", fix=True)
    after = {i["type"] for i in r["after"]["issues"]}
    measure("actions", r["actions"]); measure("after_kinds", sorted(after))
    need("arm.L" in rig.data.bones and "hand.R" in rig.data.bones, "bones not renamed to .L/.R")
    need("arm.L" in body.vertex_groups, "vertex groups not renamed with bones")
    need(any(m.type == "ARMATURE" and m.object == rig for m in body.modifiers), "armature modifier not added")
    need("tail" in body.vertex_groups, "missing deform group not added")
    need("too_many_influences" not in after and "unnormalized_weights" not in after, f"weights not fixed: {after}")
    need("zero_weight_vertices" in after, "zero-weight vertex should still be reported (not auto-filled)")
    need("constraint_no_target" in after, "missing IK target must stay reported (needs a human choice)")
    v1 = body.data.vertices[1]
    need(len(v1.groups) == 4 and near(sum(g.weight for g in v1.groups), 1.0, 1e-3), "limit/normalize result")


main(t)
