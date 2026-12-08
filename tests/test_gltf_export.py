import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    ge = load("blender-gltf-export", "gltf_export.py")
    bpy.ops.mesh.primitive_cube_add(); crate = bpy.context.object; crate.name = "Crate"
    crate.scale = (1, 1, -1)                                    # negative scale -> warning
    crate.modifiers.new("Bevel", "BEVEL")
    mat = bpy.data.materials.new("CrateMat"); mat.use_nodes = True       # plain bpy keeps this test independent of the shader-nodes recipe
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 0, 0, 1)
    crate.data.materials.append(mat)
    bpy.ops.mesh.primitive_uv_sphere_add(location=(4, 0, 0)); decoy = bpy.context.object; decoy.name = "Decoy"
    decoy.select_set(True)                                       # stray selection must not leak into the file
    hidden = bpy.data.objects.new("HiddenPart", bpy.data.meshes.new("hp"))
    bpy.context.scene.collection.objects.link(hidden)
    # an odd shader node to trigger the glTF warning
    bpy.data.materials["CrateMat"].node_tree.nodes.new("ShaderNodeTexVoronoi").name = "Vor"
    w = ge["preflight"](["Crate"])
    measure("warnings", w)
    need(any("negative scale" in x for x in w), "neg scale not flagged")
    need(any("Voronoi" in x for x in w), "unsupported node not flagged")
    crate.scale = (1, 1, 1)
    hidden.hide_set(True)
    out = os.path.join(OUT, "crate.glb")
    r = ge["run"](["Crate", "HiddenPart"], out)
    measure("file", r["file"])
    f = r["file"]
    need(sorted(f["mesh_nodes"]) == ["Crate"] or sorted(f["nodes"]) == ["Crate", "HiddenPart"], f"exported nodes {f['nodes']}")
    need("Decoy" not in f["nodes"], "Decoy leaked into export")
    need("HiddenPart" in f["nodes"], "hidden object was silently skipped")
    need("Decoy" in bpy.data.objects and decoy.select_get(), "scene selection not restored")
    need(hidden.hide_get(), "hidden state not restored")
    mat = next(m for m in f["materials"] if m["name"] == "CrateMat")
    need(mat["baseColorFactor"] and near(mat["baseColorFactor"][0], 1, 0.02) and near(mat["baseColorFactor"][1], 0, 0.02), f"color {mat}")


main(t)
