import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = "Rail"
    o.scale = (2, 1, 1)                                  # unapplied scale: recipe must bake it
    ms = load("blender-modifier-stack", "modifier_stack.py")
    r = ms["run"](object="Rail", stack=[
        {"type": "BEVEL", "params": {"width": 0.05, "segments": 3, "limit_method": "ANGLE"}},
        {"type": "ARRAY", "params": {"count": 5, "relative_offset_displace": [1.1, 0, 0]}},
    ])
    measure("run", r)
    need([m.type for m in o.modifiers] == ["BEVEL", "ARRAY"], f"stack {r['stack']}")
    need(tuple(o.scale) == (1, 1, 1), "scale was not applied")
    # width 2 x (4 gaps * 1.1 + 1) = 10.8
    need(near(r["evaluated_dimensions"][0], 10.8, 0.01), f"eval X {r['evaluated_dimensions'][0]} != 10.8")
    need(not any("above" in w for w in r["warnings"]), f"unexpected order warning {r['warnings']}")
    # lint must flag a bad order (Subsurf above Bevel) and a visible boolean cutter
    bpy.ops.mesh.primitive_cube_add(size=1); bad = bpy.context.object; bad.name = "Bad"
    bpy.ops.mesh.primitive_cylinder_add(); bpy.context.object.name = "Cutter"
    r2 = ms["run"](object="Bad", stack=[{"type": "SUBSURF"}, {"type": "BEVEL"}, {"type": "BOOLEAN", "params": {"object": "Cutter"}}])
    measure("lint", r2["warnings"])
    need(any("SUBSURF" in w and "BEVEL" in w for w in r2["warnings"]), "order lint missed SUBSURF above BEVEL")
    need(any("cutter" in w for w in r2["warnings"]), "lint missed visible cutter")
    # apply all (no bpy.ops)
    r3 = ms["run"](object="Rail", apply=True)
    need(len(o.modifiers) == 0 and near(o.dimensions.x, 10.8, 0.01), f"apply failed: mods {len(o.modifiers)}, X {o.dimensions.x}")


main(t)
