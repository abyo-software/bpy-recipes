import math, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa


def t():
    empty_scene()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=3, location=(0, 0, 1.5)); bpy.context.object.name = "Statue"
    cf = load("blender-camera-framing", "camera_frame.py")
    r = cf["run"](camera="ShotCam", targets=["Statue"], lens=50, direction=[0, -1, 0.25], margin=1.1, resolution=[1920, 1080])
    measure("camera", r)
    cam = bpy.data.objects["ShotCam"]
    need(bpy.context.scene.camera == cam and cam.location.y < 0, "scene camera on -Y side")
    need(r["inside"], f"bbox not inside frame {r}")
    need(r["y_range"][1] - r["y_range"][0] >= 0.5, f"subject too small vertically {r['y_range']}")
    # portrait / wide subject, different lens
    bpy.ops.mesh.primitive_cube_add(size=1, location=(5, 5, 0)); w = bpy.context.object; w.name = "Wide"; w.scale = (6, 0.5, 0.5)
    r2 = cf["run"](camera="Cam2", targets=["Wide"], lens=85, direction=[0.3, -1, 0.5], resolution=[1080, 1920])
    measure("wide", r2)
    need(r2["inside"] and r2["fill"] > 0.6, f"wide subject framing {r2}")

    empty_scene()
    bpy.ops.mesh.primitive_monkey_add(); bpy.context.object.name = "Subject"
    tp = load("blender-three-point-light", "three_point.py")
    r = tp["run"](subject="Subject", key=1000, fill=300, rim=500, rim_type="SPOT")
    measure("lights", r)
    L = {x["name"]: x for x in r["lights"]}
    need(L["Key"]["type"] == "AREA" and L["Rim"]["type"] == "SPOT", "types")
    need(all(x["aim_error_deg"] < 1 for x in r["lights"]), "aim")
    need(all(2 <= x["distance"] <= 8 for x in r["lights"]), "distance 2-8 m")
    k, rim = bpy.data.objects["Key"].location, bpy.data.objects["Rim"].location
    ang = math.degrees(math.atan2(k.y, k.x) - math.atan2(rim.y, rim.x)) % 360
    measure("key_rim_azimuth_deg", round(ang, 1))
    need(150 <= ang <= 210, "rim not opposite key")


main(t)
