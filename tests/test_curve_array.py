import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    ca = load("blender-curve-array", "curve_array.py")
    # 10 m straight-ish bezier path along X, plus a 0.5 m link scaled the "wrong" way
    bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0))
    c = bpy.context.object; c.name = "Path"
    pts = c.data.splines[0].bezier_points
    pts[0].co, pts[1].co = (0, 0, 0), (10, 0, 0)
    pts[0].handle_left, pts[0].handle_right = (-1, 0, 0), (3, 2, 0)
    pts[1].handle_left, pts[1].handle_right = (7, -2, 0), (11, 0, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(3, 3, 0)); o = bpy.context.object; o.name = "Link"
    o.scale = (0.5, 0.2, 0.2)
    r = ca["run"](object="Link", curve="Path", axis="X", gap=0.1)
    measure("run", r)
    need([t for _, t in r["stack"]] == ["ARRAY", "CURVE"], f"stack {r['stack']}")
    need(tuple(o.scale) == (1, 1, 1), "scale not applied")
    expect = r["curve_length"] / (0.5 * 1.1)
    need(abs(r["copies"] - expect) <= 2, f"copies {r['copies']} vs ~{expect:.1f} along a {r['curve_length']} m curve")
    need(near(r["evaluated_dimensions"][0], 10.0, 0.8), f"evaluated X span {r['evaluated_dimensions'][0]} should follow the 10 m curve")
    need(r["evaluated_dimensions"][1] > 0.5, "copies do not bend with the curve (Y span too small)")


main(t)
