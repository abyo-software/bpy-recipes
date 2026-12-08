"""glTF/GLB pre-flight check, export of exactly the objects you mean, and read-back. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/gltf_export.py").read())
    __result__ = run(objects=["Crate"], filepath=r"C:/out/crate.glb")
Pieces: preflight(objects) -> warnings; export(objects, filepath); inspect_glb(filepath).
"""
import json
import os
import struct

import bpy

_GLTF_SHADERS = {"ShaderNodeBsdfPrincipled", "ShaderNodeOutputMaterial", "ShaderNodeTexImage", "ShaderNodeNormalMap",
                 "ShaderNodeSeparateColor", "ShaderNodeMapping", "ShaderNodeTexCoord", "ShaderNodeEmission",
                 "ShaderNodeMix", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeVertexColor",
                 "ShaderNodeAttribute", "ShaderNodeUVMap", "ShaderNodeSeparateXYZ", "ShaderNodeBsdfDiffuse"}


def preflight(objects):
    warns = []
    for name in objects:
        o = bpy.data.objects.get(name)
        if o is None:
            warns.append(f"{name}: not found")
            continue
        if o.type != "MESH":
            continue
        if any(s < 0 for s in o.scale):
            warns.append(f"{name}: negative scale -> inverted normals in engines; apply scale")
        elif any(abs(s - 1) > 1e-4 for s in o.scale):
            warns.append(f"{name}: unapplied scale {tuple(round(s, 3) for s in o.scale)} (exported as node scale; physics/colliders may disagree)")
        if not o.data.uv_layers:
            warns.append(f"{name}: no UV map -> image textures cannot map")
        if not o.data.materials:
            warns.append(f"{name}: no material -> engine default grey")
        if o.parent and o.parent.name not in objects:
            warns.append(f"{name}: parent '{o.parent.name}' not exported -> its transform is baked in")
        if o.data.shape_keys and any(m.type not in {"ARMATURE"} for m in o.modifiers):
            warns.append(f"{name}: shape keys + modifiers: exporter drops shape keys when it applies modifiers")
        if len(o.data.vertices) > 200_000:
            warns.append(f"{name}: {len(o.data.vertices):,} verts; heavy for real-time")
        for mat in o.data.materials:
            if mat is None or not mat.node_tree:
                continue
            odd = sorted({n.bl_idname for n in mat.node_tree.nodes} - _GLTF_SHADERS - {"NodeReroute", "NodeFrame"})
            if odd:
                warns.append(f"{name}/{mat.name}: nodes glTF cannot express {odd} -> bake them to textures")
            for n in mat.node_tree.nodes:
                if n.bl_idname == "ShaderNodeTexImage":
                    if n.image is None:
                        warns.append(f"{mat.name}: Image Texture node without image")
                    elif n.image.source == "FILE" and not n.image.packed_file and not os.path.exists(bpy.path.abspath(n.image.filepath)):
                        warns.append(f"{mat.name}: image '{n.image.name}' file missing")
    return warns


def export(objects, filepath, apply_modifiers=True, y_up=True, extra=None):
    """Export ONLY `objects` (selection-based), restoring the selection afterwards."""
    fmt = "GLB" if filepath.lower().endswith(".glb") else "GLTF_SEPARATE"
    vl = bpy.context.view_layer
    prev_sel = [o for o in vl.objects if o.select_get()]
    prev_active = vl.objects.active
    if prev_active and prev_active.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in vl.objects:
        o.select_set(False)
    hidden = []
    for n in objects:
        o = bpy.data.objects[n]
        if o.hide_get():
            o.hide_set(False)          # hidden objects cannot be selected -> silently skipped
            hidden.append(o)
        o.select_set(True)
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    try:
        bpy.ops.export_scene.gltf(filepath=filepath, export_format=fmt, use_selection=True,
                                  export_apply=apply_modifiers, export_yup=y_up, **(extra or {}))
    finally:
        for o in hidden:
            o.hide_set(True)
        for o in vl.objects:
            o.select_set(o in prev_sel)
        vl.objects.active = prev_active
    return filepath


def inspect_glb(filepath):
    """Read the JSON chunk of a .glb (or a .gltf) and summarise nodes, meshes and materials."""
    with open(filepath, "rb") as f:
        data = f.read()
    if data[:4] == b"glTF":
        clen, ctype = struct.unpack_from("<II", data, 12)
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        doc = json.loads(data[20:20 + clen])
    else:
        doc = json.loads(data)
    mats = []
    for m in doc.get("materials", []):
        pbr = m.get("pbrMetallicRoughness", {})
        mats.append({"name": m.get("name"), "baseColorFactor": pbr.get("baseColorFactor"),
                     "metallic": pbr.get("metallicFactor", 1.0), "roughness": pbr.get("roughnessFactor", 1.0),
                     "textures": sorted(k for k in m if k.endswith("Texture")) + (["baseColorTexture"] if "baseColorTexture" in pbr else [])})
    return {"bytes": len(data), "generator": doc.get("asset", {}).get("generator"),
            "mesh_nodes": [n.get("name") for n in doc.get("nodes", []) if "mesh" in n],
            "nodes": [n.get("name") for n in doc.get("nodes", [])],
            "materials": mats, "animations": [a.get("name") for a in doc.get("animations", [])]}


def run(objects, filepath, apply_modifiers=True, strict=False):
    warns = preflight(objects)
    if strict and warns:
        return {"exported": False, "warnings": warns}
    export(objects, filepath, apply_modifiers)
    return {"exported": True, "warnings": warns, "file": inspect_glb(filepath)}


if __name__ == "__main__":
    import sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
