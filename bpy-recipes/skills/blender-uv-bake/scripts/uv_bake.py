"""UV unwrap + Cycles bake that works headless. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/uv_bake.py").read())
    __result__ = run(object="Rock", bake_type="AO", size=1024, out_path=r"C:/tmp/rock_ao.png")
Pieces: unwrap(), uv_report(), bake_target(), bake().
"""
import bpy
import bmesh


def _select_only(obj):
    vl = bpy.context.view_layer
    if vl.objects.active and vl.objects.active.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in vl.objects:
        o.select_set(False)
    obj.hide_set(False)
    obj.select_set(True)
    vl.objects.active = obj


def unwrap(object, uv_name="UVMap", method="SMART", angle_limit=66.0, island_margin=0.02):
    """method: SMART | CUBE | UNWRAP (angle based, needs seams) | LIGHTMAP."""
    obj = bpy.data.objects[object]
    me = obj.data
    uv = me.uv_layers.get(uv_name) or me.uv_layers.new(name=uv_name)
    me.uv_layers.active = uv
    uv.active_render = True               # the one exporters and bakers use
    _select_only(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        bpy.ops.mesh.select_all(action="SELECT")
        if method == "SMART":
            import math
            bpy.ops.uv.smart_project(angle_limit=math.radians(angle_limit), island_margin=island_margin)
        elif method == "CUBE":
            bpy.ops.uv.cube_project(cube_size=1.0)
        elif method == "LIGHTMAP":
            bpy.ops.uv.lightmap_pack(PREF_MARGIN_DIV=island_margin * 10)
        else:
            bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=island_margin)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
    return uv_report(object, uv_name)


def uv_report(object, uv_name=None):
    obj = bpy.data.objects[object]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    lay = bm.loops.layers.uv.get(uv_name) if uv_name else bm.loops.layers.uv.active
    if lay is None:
        bm.free()
        return {"uv": None, "error": "no UV map"}
    us = [l[lay].uv for f in bm.faces for l in f.loops]
    area, zero = 0.0, 0
    for f in bm.faces:
        pts = [l[lay].uv for l in f.loops]
        a = 0.5 * abs(sum(pts[i].x * pts[i - 1].y - pts[i - 1].x * pts[i].y for i in range(len(pts))))
        area += a
        zero += a < 1e-9
    bm.free()
    return {"uv": uv_name or obj.data.uv_layers.active.name,
            "in_0_1": all(-1e-4 <= u.x <= 1.0001 and -1e-4 <= u.y <= 1.0001 for u in us),
            "uv_area": round(area, 4), "zero_area_faces": zero, "faces": len(obj.data.polygons)}


def bake_target(object, image_name, size=1024, non_color=False, alpha=False):
    """Add an UNCONNECTED, ACTIVE Image Texture node to every material of the object (that is what Cycles bakes into)."""
    obj = bpy.data.objects[object]
    img = bpy.data.images.get(image_name) or bpy.data.images.new(image_name, size, size, alpha=alpha, float_buffer=non_color)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    if not obj.data.materials:
        mat = bpy.data.materials.new(f"{obj.name}_Mat")
        if hasattr(mat, "use_nodes"):
            mat.use_nodes = True
        obj.data.materials.append(mat)
    for mat in obj.data.materials:
        if mat is None:
            continue
        nt = mat.node_tree
        n = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
        n.name = n.label = "BakeTarget"
        n.image = img
        n.location = (-600, 400)
        for o in n.outputs:                  # must NOT feed the shader, or you bake a feedback loop
            for l in list(o.links):
                nt.links.remove(l)
        nt.nodes.active = n
    return img


def bake(object, bake_type="AO", image=None, samples=32, margin=16, out_path=None, selected_to_active=None,
         cage_extrusion=0.05, device="CPU"):
    """bake_type: AO | NORMAL | DIFFUSE | ROUGHNESS | EMIT | COMBINED | SHADOW | GLOSSY | TRANSMISSION | POSITION | UV."""
    obj = bpy.data.objects[object]
    sc = bpy.context.scene
    prev_engine = sc.render.engine
    sc.render.engine = "CYCLES"               # EEVEE cannot bake
    sc.cycles.device = device
    sc.cycles.samples = samples
    b = sc.render.bake
    b.margin = margin
    if bake_type == "DIFFUSE":
        b.use_pass_direct = b.use_pass_indirect = False   # colour only, no lighting
        b.use_pass_color = True
    _select_only(obj)
    if selected_to_active:
        hi = bpy.data.objects[selected_to_active]
        hi.select_set(True)                   # high poly selected, low poly ACTIVE
        b.use_selected_to_active = True
        b.cage_extrusion = cage_extrusion
    else:
        b.use_selected_to_active = False
    try:
        bpy.ops.object.bake(type=bake_type)
    finally:
        sc.render.engine = prev_engine
    if image and out_path:
        img = bpy.data.images[image]
        img.filepath_raw = out_path
        img.file_format = "PNG"
        img.save()
    return {"object": obj.name, "type": bake_type, "image": image, "saved": out_path}


def run(object, bake_type="AO", size=1024, out_path=None, uv_method="SMART", uv_name="UVMap", samples=32,
        selected_to_active=None):
    o = bpy.data.objects[object]
    uv = uv_report(object, uv_name) if uv_name in o.data.uv_layers else None
    if uv is None or not uv["in_0_1"] or uv["zero_area_faces"] > 0.01 * uv["faces"]:
        uv = unwrap(object, uv_name, uv_method)
    non_color = bake_type in {"NORMAL", "ROUGHNESS", "AO", "POSITION", "UV"}
    img = bake_target(object, f"{object}_{bake_type}", size, non_color=non_color)
    res = bake(object, bake_type, img.name, samples=samples, out_path=out_path, selected_to_active=selected_to_active)
    px = list(img.pixels[:])
    lum = [px[i] for i in range(0, len(px), 4)]
    res.update(uv=uv, mean_red=round(sum(lum) / len(lum), 4), min_red=round(min(lum), 4), max_red=round(max(lum), 4))
    return res


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
