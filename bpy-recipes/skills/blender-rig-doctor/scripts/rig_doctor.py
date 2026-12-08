"""Diagnose and repair an armature + its skinned meshes. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/rig_doctor.py").read())
    __result__ = run(armature="Rig", fix=True)            # diagnose -> fix -> diagnose again
Pieces: diagnose(), fix_bone_names(), fix_armature_modifiers(), add_missing_groups(),
        normalize_weights(), mirror_rolls_report().
No edit-mode switches are needed for diagnosis, so it is safe on any open file.
"""
import re

import bpy

_SIDE = re.compile(r"^(?P<base>.+?)[\.\-_ ](?P<side>L|R|l|r|Left|Right|left|right)$|^(?P<side2>L|R|Left|Right|left|right)[\.\-_ ](?P<base2>.+)$")


def _split_side(name):
    m = _SIDE.match(name)
    if not m:
        return None, None
    side = (m.group("side") or m.group("side2"))[0].upper()
    return (m.group("base") or m.group("base2")), side


def skinned_meshes(arm):
    return [o for o in bpy.data.objects if o.type == "MESH"
            and any(md.type == "ARMATURE" and md.object == arm for md in o.modifiers)]


def meshes_parented_without_modifier(arm):
    return [o.name for o in bpy.data.objects if o.type == "MESH" and o.parent == arm
            and not any(md.type == "ARMATURE" and md.object == arm for md in o.modifiers)]


def diagnose(armature, max_influences=4):
    arm = bpy.data.objects[armature]
    bones = arm.data.bones
    names = {b.name for b in bones}
    deform = {b.name for b in bones if b.use_deform}
    issues = []

    def add(kind, sev, msg, details=None):
        issues.append({"type": kind, "severity": sev, "message": msg, "details": details})

    nonstd = [b.name for b in bones if _split_side(b.name)[1] and not re.search(r"\.(L|R)$", b.name)]
    if nonstd:
        add("non_standard_side_names", "warning", "side suffix is not .L/.R, so X-mirror / symmetrize / paste-flipped won't pair them", nonstd)
    by_base = {}
    for b in bones:
        base, side = _split_side(b.name)
        if side:
            by_base.setdefault(base, set()).add(side)
    unpaired = sorted(k for k, v in by_base.items() if len(v) == 1)
    if unpaired:
        add("unpaired_sides", "info", "bones with only one side", unpaired)

    loose = meshes_parented_without_modifier(arm)
    if loose:
        add("mesh_without_armature_modifier", "error", "mesh is parented to the rig but has no Armature modifier pointing at it", loose)
    for o in bpy.data.objects:
        for md in o.modifiers:
            if md.type == "ARMATURE" and md.object is None:
                add("armature_modifier_no_object", "error", f"'{o.name}' Armature modifier has no object", md.name)

    for me in skinned_meshes(arm):
        groups = {vg.name for vg in me.vertex_groups}
        miss = sorted(deform - groups)
        if miss:
            add("missing_vertex_groups", "warning", f"'{me.name}' has no group for deform bones", miss)
        idx2name = {vg.index: vg.name for vg in me.vertex_groups}
        zero = over = unnorm = 0
        for v in me.data.vertices:
            ws = [g.weight for g in v.groups if idx2name.get(g.group) in deform and g.weight > 1e-4]
            if not ws:
                zero += 1
            if len(ws) > max_influences:
                over += 1
            if ws and abs(sum(ws) - 1.0) > 0.01:
                unnorm += 1
        if zero:
            add("zero_weight_vertices", "error", f"'{me.name}': {zero} vertices follow no bone (they stay behind when posed)", zero)
        if over:
            add("too_many_influences", "warning", f"'{me.name}': {over} vertices have > {max_influences} bone weights (game engines cut these)", over)
        if unnorm:
            add("unnormalized_weights", "info", f"'{me.name}': {unnorm} vertices' weights do not sum to 1", unnorm)

    for pb in arm.pose.bones:
        for c in pb.constraints:
            if hasattr(c, "target") and c.target is None:
                add("constraint_no_target", "error", f"{pb.name}/{c.name} has no target", c.type)
            elif getattr(c, "subtarget", "") and c.target and c.target.type == "ARMATURE" and c.subtarget not in c.target.data.bones:
                add("constraint_bad_subtarget", "error", f"{pb.name}/{c.name} subtarget '{c.subtarget}' missing", c.type)
            if c.type == "IK" and c.chain_count == 0:
                add("ik_chain_zero", "warning", f"{pb.name}/{c.name}: chain_count 0 bends the whole hierarchy to the root", None)

    rolls = mirror_rolls_report(arm)
    if rolls:
        add("roll_asymmetry", "info", "mirrored pairs whose rolls are not opposite", rolls)
    sev = [i["severity"] for i in issues]
    return {"armature": arm.name, "bones": len(bones), "deform_bones": len(deform),
            "skinned_meshes": [m.name for m in skinned_meshes(arm)],
            "errors": sev.count("error"), "warnings": sev.count("warning"), "issues": issues}


def mirror_rolls_report(arm, tol=0.05):
    out = []
    for b in arm.data.bones:
        base, side = _split_side(b.name)
        if side != "L":
            continue
        other = next((o for o in arm.data.bones if _split_side(o.name) == (base, "R")), None)
        if other:
            r1 = bpy.types.Bone.AxisRollFromMatrix(b.matrix_local.to_3x3())[1]
            r2 = bpy.types.Bone.AxisRollFromMatrix(other.matrix_local.to_3x3())[1]
            if abs(r1 + r2) > tol:
                out.append((b.name, round(r1, 3), other.name, round(r2, 3)))
    return out


def fix_bone_names(armature):
    """Rename Left/_L/L_ style bones to Blender's .L/.R and rename matching vertex groups."""
    arm = bpy.data.objects[armature]
    renames = {}
    for b in arm.data.bones:   # Bone.name is writable outside edit mode
        base, side = _split_side(b.name)
        if side and not b.name.endswith(f".{side}"):
            new = f"{base}.{side}"
            if new not in arm.data.bones:
                old = b.name
                b.name = new
                renames[old] = b.name
    for me in bpy.data.objects:
        if me.type == "MESH" and (me.parent == arm or me in skinned_meshes(arm)):
            for vg in me.vertex_groups:
                if vg.name in renames:
                    vg.name = renames[vg.name]
    return renames


def fix_armature_modifiers(armature):
    arm = bpy.data.objects[armature]
    fixed = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        mods = [m for m in o.modifiers if m.type == "ARMATURE"]
        for m in mods:
            if m.object is None and o.parent == arm:
                m.object = arm
                fixed.append(o.name)
        if o.parent == arm and not mods:
            m = o.modifiers.new("Armature", "ARMATURE")
            m.object = arm
            while o.modifiers.find(m.name) > 0:   # armature must deform first
                o.modifiers.move(o.modifiers.find(m.name), 0)
            fixed.append(o.name)
    return fixed


def add_missing_groups(armature):
    arm = bpy.data.objects[armature]
    added = {}
    for me in skinned_meshes(arm):
        for b in arm.data.bones:
            if b.use_deform and b.name not in me.vertex_groups:
                me.vertex_groups.new(name=b.name)
                added.setdefault(me.name, []).append(b.name)
    return added


def normalize_weights(mesh, armature=None, limit=4):
    """Drop ~0 weights, keep the `limit` strongest deform weights, normalize to 1. Pure data API."""
    me = bpy.data.objects[mesh]
    deform = None
    if armature:
        deform = {b.name for b in bpy.data.objects[armature].data.bones if b.use_deform}
    idx = {vg.index for vg in me.vertex_groups if deform is None or vg.name in deform}
    changed = 0
    for v in me.data.vertices:
        ws = [(g.group, g.weight) for g in v.groups if g.group in idx]
        keep = sorted([w for w in ws if w[1] > 1e-4], key=lambda t: -t[1])[:limit]
        total = sum(w for _, w in keep)
        if not keep or (len(keep) == len(ws) and abs(total - 1) < 1e-4):
            continue
        for gi, _ in ws:
            me.vertex_groups[gi].remove([v.index])
        for gi, w in keep:
            me.vertex_groups[gi].add([v.index], w / total, "REPLACE")
        changed += 1
    return changed


def run(armature, fix=False, limit=4):
    before = diagnose(armature, limit)
    if not fix:
        return before
    actions = {
        "renamed": fix_bone_names(armature),
        "armature_modifiers": fix_armature_modifiers(armature),
        "groups_added": add_missing_groups(armature),
        "normalized": {m.name: normalize_weights(m.name, armature, limit) for m in skinned_meshes(bpy.data.objects[armature])},
    }
    after = diagnose(armature, limit)
    return {"before": {"errors": before["errors"], "warnings": before["warnings"]}, "actions": actions, "after": after,
            "note": "zero-weight vertices need real weights (paint or bind with automatic weights); they are not auto-filled"}


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
