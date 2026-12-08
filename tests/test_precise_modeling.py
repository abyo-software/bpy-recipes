import math, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    pm = load("blender-precise-modeling", "precise_model.py")
    pm["set_display_mm"]()
    pm["box"]("Plate", size_mm=(40, 20, 4))
    pm["cylinder"]("Hole", diameter_mm=6, depth_mm=10)
    pm["boolean"]("Plate", "Hole", "DIFFERENCE")
    r = pm["mesh_report"]("Plate")
    measure("report", r)
    need(all(near(a, b, 0.01) for a, b in zip(r["size_mm"], (40, 20, 4))), f"size {r['size_mm']}")
    need(all(near(a, 0, 0.01) for a in r["center_mm"]), "center")
    need(r["watertight"], f"non-manifold edges {r['non_manifold_edges']}")
    need(not r["modifiers_left"] and r["scale"] == [1, 1, 1], "modifiers/scale left")
    vbox, vhole = 40 * 20 * 4, math.pi * 9 * 4
    need(vbox - 1.10 * vhole <= r["volume_mm3"] <= vbox - 0.85 * vhole, f"volume {r['volume_mm3']}")
    need("Hole" not in bpy.data.objects, "cutter left in scene")
    need(not pm["ray_hits"]("Plate", (0, 0, 10)), "ray through the hole centre hits (hole not open)")
    need(pm["ray_hits"]("Plate", (15, 0, 10)), "ray through solid part misses")
    need(bpy.context.scene.unit_settings.length_unit == "MILLIMETERS" and bpy.context.scene.unit_settings.scale_length == 1.0, "units")


main(t)
