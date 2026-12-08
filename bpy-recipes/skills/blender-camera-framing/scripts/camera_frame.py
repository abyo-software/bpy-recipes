"""Place a camera so that every target is inside the frame, and prove it. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/camera_frame.py").read())
    __result__ = run(camera="ShotCam", targets=["Statue"], lens=50, direction=[0, -1, 0.25],
                     margin=1.1, resolution=[1920, 1080])
"""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def world_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        ev = o.evaluated_get(dg)
        pts += [ev.matrix_world @ Vector(c) for c in ev.bound_box]   # includes modifiers
    return pts


def ensure_camera(name, lens=50.0):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(cam)
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.sensor_fit = "AUTO"
    return cam


def frame_report(cam, pts):
    sc = bpy.context.scene
    ndc = [world_to_camera_view(sc, cam, p) for p in pts]
    xs, ys = [c.x for c in ndc], [c.y for c in ndc]
    return {"inside": all(0 <= c.x <= 1 and 0 <= c.y <= 1 and c.z > 0 for c in ndc),
            "x_range": (round(min(xs), 3), round(max(xs), 3)), "y_range": (round(min(ys), 3), round(max(ys), 3)),
            "fill": round(max(max(xs) - min(xs), max(ys) - min(ys)), 3)}


def frame(cam, targets, direction=(0, -1, 0.25), margin=1.1):
    """Aim from `direction` (pointing FROM the subject TO the camera), then dolly until everything fits."""
    sc = bpy.context.scene
    pts = world_bbox([bpy.data.objects[t] for t in targets])
    center = sum(pts, Vector()) / len(pts)
    d = Vector(direction).normalized()
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()   # camera looks down its -Z
    radius = max((p - center).length for p in pts)
    cam.location = center + d * radius * 4
    bpy.context.view_layer.update()
    # camera_fit_coords returns the location that fits the points for the CURRENT rotation/lens/aspect
    flat = [c for p in pts for c in p]
    loc, _scale = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), flat)
    cam.location = center + (Vector(loc) - center) * margin
    bpy.context.view_layer.update()
    if cam.data.clip_end < (cam.location - center).length + radius:
        cam.data.clip_end = ((cam.location - center).length + radius) * 2
    sc.camera = cam
    return frame_report(cam, pts)


def run(camera, targets, lens=50.0, direction=(0, -1, 0.25), margin=1.1, resolution=None, track=False):
    sc = bpy.context.scene
    if resolution:
        sc.render.resolution_x, sc.render.resolution_y = resolution   # set BEFORE fitting: aspect changes the fit
        sc.render.resolution_percentage = 100
    cam = ensure_camera(camera, lens)
    rep = frame(cam, targets, direction, margin)
    if track:
        c = cam.constraints.get("Track") or cam.constraints.new("TRACK_TO")
        c.name = "Track"
        c.target = bpy.data.objects[targets[0]]
        c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    return {"camera": cam.name, "location": [round(v, 3) for v in cam.location], "lens": cam.data.lens, **rep}


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
