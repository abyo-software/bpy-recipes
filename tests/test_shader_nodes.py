import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    bpy.ops.mesh.primitive_uv_sphere_add(); bpy.context.object.name = "Ball"
    sn = load("blender-shader-nodes", "shader_nodes.py")
    r = sn["run"](material="RoughMetal", object="Ball",
                  bsdf={"Metallic": 1.0, "Base Color": [0.8, 0.5, 0.2], "Specular": 0.3},   # 3.x name on purpose
                  nodes=[{"type": "ShaderNodeTexNoise", "name": "Noise", "inputs": {"Scale": 8}},
                         {"type": "ShaderNodeMapRange", "name": "Range", "props": {"data_type": "FLOAT", "interpolation_type": "LINEAR"},
                          "inputs": {"From Min": 0, "From Max": 1, "To Min": 0.2, "To Max": 0.6}}],
                  links=[["Noise", "Fac", "Range", "Value"], ["Range", "Result", "Principled BSDF", "Roughness"]])
    measure("links", r["links"])
    mat = bpy.data.materials["RoughMetal"]
    p = sn["principled"](mat)
    need(bpy.data.objects["Ball"].active_material == mat, "material not assigned")
    need(near(p.inputs["Metallic"].default_value, 1.0, 1e-4), "metallic")
    need(near(p.inputs["Specular IOR Level"].default_value, 0.3, 1e-4), "old name 'Specular' not translated")
    need(near(p.inputs["Base Color"].default_value[1], 0.5, 1e-3), "base color")
    rough = p.inputs["Roughness"]
    need(rough.is_linked and rough.links[0].from_node.name == "Range", "Roughness not fed by Range")
    rng = mat.node_tree.nodes["Range"]
    tomin = sn["socket"](rng.inputs, "To Min")
    need(near(tomin.default_value, 0.2, 1e-4) and tomin.enabled, "To Min on the enabled (float) socket")
    need(mat.node_tree.nodes["Range"].inputs[0].is_linked, "Range.Value not linked")
    out = sn["output_node"](mat)
    need(out.inputs["Surface"].links[0].from_node == p, "Principled not into Output")
    # re-linking the same input replaces, not stacks
    sn["link"](mat, "Noise", "Fac", "Principled BSDF", "Roughness")
    need(len(rough.links) == 1 and rough.links[0].from_node.name == "Noise", "relink did not replace")
    # Non-Color image for data maps
    img = sn["image_texture"](mat, name="Rock_Normal", non_color=True, size=(64, 64))
    need(img.image.colorspace_settings.name == "Non-Color", "colorspace")
    # bad socket name gives a helpful error
    try:
        sn["link"](mat, "Noise", "Fac", "Principled BSDF", "Rough")
        need(False, "bad socket name did not raise")
    except KeyError as e:
        measure("bad_socket_error", str(e)[:120])


main(t)
