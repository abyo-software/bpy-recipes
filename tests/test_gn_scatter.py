import math, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    gs = load("blender-geonodes-scatter", "gn_scatter.py")
    # A) bench T03 spec: Poisson, plane kept, 0.2 m cubes
    bpy.ops.mesh.primitive_plane_add(size=10); bpy.context.object.name = "Ground"
    r = gs["run"](target="Ground", density=10, seed=7, distance_min=0.5, instance_cube_size=0.2, align_to_normal=False)
    measure("poisson", r)
    need(r["method"] == "POISSON" and r["instances"] >= 100, f"poisson instances {r['instances']}")
    d = next(n for n in bpy.data.node_groups[r["node_group"]].nodes if n.bl_idname == "GeometryNodeDistributePointsOnFaces")
    need(near(d.inputs["Distance Min"].default_value, 0.5, 1e-6), "distance min")
    # B) bench H07 spec: sphere, 5/m2, seed 3, scale 0.5..1.5, aligned to normal
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3); bpy.context.object.name = "Hill"
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.1, subdivisions=2, location=(5, 0, 0)); bpy.context.object.name = "Pebble"
    r = gs["run"](target="Hill", instance="Pebble", density=5, seed=3, scale_min=0.5, scale_max=1.5, align_to_normal=True)
    measure("sphere", r)
    hill = bpy.data.objects["Hill"]
    import bmesh
    bm = bmesh.new(); bm.from_mesh(hill.data); area = sum(f.calc_area() for f in bm.faces); bm.free()
    dg = bpy.context.evaluated_depsgraph_get()
    inst = [(i.object, i.matrix_world.copy()) for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == hill]
    n = len(inst)
    need(0.7 * 5 * area <= n <= 1.3 * 5 * area, f"{n} instances vs expected {5 * area:.0f}")
    misal, scales, offs = 0, [], 0
    for ob, m in inst:
        s = [m.col[i].xyz.length for i in range(3)]
        scales.append(s[0])
        misal += m.col[2].xyz.normalized().angle(m.translation.normalized()) > math.radians(10)
        offs += abs(m.translation.length - 3) > 0.1          # ORIGINAL space: pebble's (5,0,0) must not leak in
    measure("scale_range", (round(min(scales), 3), round(max(scales), 3))); measure("misaligned", misal); measure("offset_leak", offs)
    need(misal <= 0.02 * n, f"{misal}/{n} misaligned")
    need(min(scales) >= 0.49 and max(scales) <= 1.51 and max(scales) - min(scales) > 0.6, "scale spread")
    need(offs == 0, f"{offs} instances displaced by the instance object's own location")
    # modifier input by name -> identifier
    mod = hill.modifiers["Scatter"]
    ident = gs["set_modifier_input"](mod, "Density", 1.0)
    bpy.context.view_layer.update()
    n2 = gs["count_instances"](hill)
    measure("density_1", n2)
    need(n2 < n * 0.4, f"changing Density via {ident} did not reduce instances ({n2})")


main(t)
