"""Three-point lighting aimed at a subject, sized to it. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/three_point.py").read())
    __result__ = run(subject="Subject", key=1000, fill=300, rim=500, rim_type="SPOT")
Watts are Blender light power. Area/Spot/Point use W; Sun uses W/m^2 (irradiance, ~1-10).
"""
import math

import bpy
from mathutils import Vector


def subject_frame(name):
    o = bpy.data.objects[name]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    pts = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    center = sum(pts, Vector()) / 8
    size = max((p - center).length for p in pts) * 2
    return center, max(size, 0.1)


def aim(obj, target):
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()   # lights shine down -Z


def make_light(name, type, power, location, target, size=None, color=(1, 1, 1), spot_deg=45):
    data = bpy.data.lights.get(name)
    if data is None or data.type != type:
        data = bpy.data.lights.new(name, type)
    data.energy = power
    data.color = color
    if type == "AREA" and size:
        data.shape, data.size = "DISK", size
    if type == "SPOT":
        data.spot_size, data.spot_blend = math.radians(spot_deg), 0.3
    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
    obj.data = data
    obj.location = location
    aim(obj, target)
    return obj


def _around(center, dist, azimuth_deg, elevation_deg):
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    # azimuth 0 = -Y (in front of a subject facing -Y, the Blender front view)
    return center + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist


def run(subject, key=1000.0, fill=300.0, rim=500.0, distance=None, key_azimuth=45.0,
        key_type="AREA", fill_type="AREA", rim_type="AREA", names=("Key", "Fill", "Rim")):
    center, size = subject_frame(subject)
    d = distance or max(2.5, size * 1.5)      # size = bbox diagonal
    lights = [
        make_light(names[0], key_type, key, _around(center, d, key_azimuth, 35), center, size * 0.8, (1.0, 0.97, 0.93)),
        make_light(names[1], fill_type, fill, _around(center, d, key_azimuth - 100, 15), center, size * 1.5),
        make_light(names[2], rim_type, rim, _around(center, d, key_azimuth + 180, 45), center, size * 0.6, (0.93, 0.97, 1.0)),
    ]
    bpy.context.view_layer.update()            # matrix_world is stale until the depsgraph updates
    rep = []
    for L in lights:
        fwd = L.matrix_world.to_3x3() @ Vector((0, 0, -1))
        err = math.degrees(fwd.angle(center - L.location))
        rep.append({"name": L.name, "type": L.data.type, "power": L.data.energy,
                    "distance": round((L.location - center).length, 3), "aim_error_deg": round(err, 3)})
    return {"subject": subject, "center": [round(v, 3) for v in center], "lights": rep}


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
