import math, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; o.name = "Spinner"
    kf = load("blender-keyframes", "keyframes.py")
    r = kf["run"](object="Spinner", data_path="rotation_euler", index=2,
                  keys=[[1, 0.0], [48, 2 * math.pi]], interpolation="LINEAR", frame_range=[1, 48], action_name="Spin")
    measure("run", r)
    s = kf["sample"](o, "rotation_euler", 2, [12.75, 24.5, 36.25])
    measure("samples", s)
    exp = [2 * math.pi * (f - 1) / 47 for f in (12.75, 24.5, 36.25)]
    need(s and all(near(a, b, 2e-3) for a, b in zip(s, exp)), f"not linear {s} vs {exp}")
    measure("legacy_action_fcurves_exists", hasattr(o.animation_data.action, "fcurves"))
    need(len(kf["fcurves_of"](o)) == 1, "only Z rotation should be keyed")
    bpy.context.scene.frame_set(24)
    need(near(o.rotation_euler.x, 0, 1e-6), "X changed")
    kf["make_cyclic"](o)
    need(near(kf["fcurve"](o, "rotation_euler", 2).evaluate(48 + 23.5), s[1], 2e-3), "cycles modifier")
    # Two clips into NLA
    nla1 = kf["push_to_nla"](o, "SpinTrack")
    kf["run"](object="Spinner", data_path="location", keys=[[1, [0, 0, 0]], [24, [0, 0, 2]]], action_name="Hop")
    nla2 = kf["push_to_nla"](o, "HopTrack", start=50)
    measure("nla", [nla1, nla2])
    ad = o.animation_data
    need(ad.action is None and [t.name for t in ad.nla_tracks] == ["SpinTrack", "HopTrack"], "nla tracks")
    need(bpy.data.actions["Hop"].use_fake_user, "fake user")
    need(near(ad.nla_tracks["HopTrack"].strips[0].frame_start, 50, 1e-6), "strip start")


main(t)
