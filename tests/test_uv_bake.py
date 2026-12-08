import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); rock = bpy.context.object; rock.name = "Rock"
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -1)); bpy.context.object.name = "Floor"   # occluder for AO
    ub = load("blender-uv-bake", "uv_bake.py")
    out = os.path.join(OUT, "rock_ao.png")
    if os.path.exists(out):
        os.remove(out)
    engine_before = bpy.context.scene.render.engine
    r = ub["run"](object="Rock", bake_type="AO", size=128, out_path=out, samples=8)
    measure("run", r)
    uv = r["uv"]
    need(uv["in_0_1"] and uv["uv_area"] >= 0.2 and uv["zero_area_faces"] <= 0.01 * uv["faces"], f"uv report {uv}")
    need(rock.data.uv_layers.active.name == "UVMap", "active uv")
    need(os.path.exists(out) and os.path.getsize(out) > 500, "baked PNG not written")
    need(r["max_red"] - r["min_red"] > 0.2, f"AO image has no contrast ({r['min_red']}..{r['max_red']}), bake probably empty")
    mat = rock.data.materials[0]
    n = mat.node_tree.nodes["BakeTarget"]
    need(mat.node_tree.nodes.active == n and not any(o.is_linked for o in n.outputs), "bake target must be active and unconnected")
    need(n.image.colorspace_settings.name == "Non-Color", "AO/normal target must be Non-Color")
    need(bpy.context.scene.render.engine == engine_before, "render engine not restored after bake")
    # bench T09 style: named UV map + normal-map target only (no bake)
    bpy.ops.mesh.primitive_cube_add(); bpy.context.object.name = "Box"
    rep = ub["unwrap"]("Box", "BakeUV", "CUBE")
    img = ub["bake_target"]("Box", "Box_Normal", 256, non_color=True)
    measure("cube_uv", rep)
    need(rep["uv"] == "BakeUV" and rep["zero_area_faces"] == 0, "cube unwrap")


main(t)
