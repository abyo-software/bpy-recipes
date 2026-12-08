"""Low-poly / stylized game asset helpers: blockout, flat or angle-based shading, decimate, palette or
vertex colours, pivot and scale, and a polycount + topology report. Blender 4.2+ / 5.x.

    exec(open(r"<skill>/scripts/lowpoly_asset.py").read())
    block("Barrel", "cylinder", size=(0.6, 0.6, 0.9), segments=8)
    shade("Barrel", "angle", angle=40)
    palette_from_materials(["Barrel"], mode="TEXTURE")
    set_pivot("Barrel", "BOTTOM_CENTER")
    __result__ = report(["Barrel"], kind="prop")
Or headless (finishes an existing object):
    blender -b in.blend --python lowpoly_asset.py -- '{"object": "Barrel", "kind": "prop", "_save": "out.blend"}'
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

# Rules of thumb only (triangles, one asset, stylized low-poly for mobile/VR-class targets).
# A real project budget always wins. They are "look again above this" marks, not limits.
BUDGETS = {"prop": 1000, "environment": 2000, "character": 5000}


def _link(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _obj(o):
    obj = bpy.data.objects.get(o) if isinstance(o, str) else o
    if obj is None or obj.type != "MESH":
        raise ValueError(f"mesh object '{o}' not found")
    return obj


def block(name, kind="cube", size=(1, 1, 1), segments=8, rings=4, location=(0, 0, 0), base_at_zero=True):
    """Low-segment primitive built with bmesh (no operators). kind: cube, cylinder, cone, sphere, ico.
    size is the bounding box in metres; with base_at_zero the bottom sits on the object's origin."""
    bm = bmesh.new()
    if kind == "cube":
        bmesh.ops.create_cube(bm, size=1.0)
    elif kind in ("cylinder", "cone"):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=0.5,
                              radius2=0.5 if kind == "cylinder" else 0.0, depth=1.0)
    elif kind == "sphere":
        bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=0.5)
    elif kind == "ico":
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.5)
    else:
        raise ValueError(f"unknown kind '{kind}'")
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)          # size in mesh data, scale stays 1
    if base_at_zero:
        zmin = min(v.co.z for v in bm.verts)
        bmesh.ops.translate(bm, vec=(0, 0, -zmin), verts=bm.verts)
    obj = _link(name, bm)
    obj.location = location
    return obj


def shade(obj, mode="flat", angle=30.0, use_modifier=False):
    """mode "flat": faceted. mode "angle": smooth, but edges sharper than `angle` degrees stay hard.
    Blender 4.1+: writes the sharp_edge attribute (Mesh.set_sharp_from_angle), or with use_modifier=True adds
    the "Smooth by Angle" Geometry Nodes modifier from the Essentials assets. 4.0 and older: use_auto_smooth."""
    obj = _obj(obj)
    me = obj.data
    if mode == "flat":
        if hasattr(me, "shade_flat"):
            me.shade_flat()
        else:
            me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
        return {"object": obj.name, "shading": "flat"}
    if mode != "angle":
        raise ValueError("mode must be 'flat' or 'angle'")
    rad = math.radians(angle)
    if hasattr(me, "set_sharp_from_angle"):                          # 4.1+
        me.shade_smooth()
        if use_modifier:
            mod = _smooth_by_angle_modifier(obj, rad)
            me.update()
            return {"object": obj.name, "shading": "angle", "via": "modifier", "modifier": mod.name}
        me.set_sharp_from_angle(angle=rad)
        me.update()
        sharp = me.attributes.get("sharp_edge")
        n = sum(1 for d in sharp.data if d.value) if sharp else 0
        return {"object": obj.name, "shading": "angle", "via": "sharp_edge", "sharp_edges": n}
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))  # 4.0 and older
    me.use_auto_smooth = True
    me.auto_smooth_angle = rad
    return {"object": obj.name, "shading": "angle", "via": "use_auto_smooth"}


def _smooth_by_angle_modifier(obj, rad):
    import os
    ng = bpy.data.node_groups.get("Smooth by Angle")
    if ng is None:
        root = os.path.join(bpy.utils.system_resource("DATAFILES"), "assets")   # 4.1: geometry_nodes/, 5.x: nodes/
        blends = [os.path.join(d, f) for d, _, fs in os.walk(root) for f in sorted(fs) if f.endswith(".blend")]
        for path in sorted(blends, key=lambda p: "smooth" not in p.lower() and "geometry_nodes" not in p):
            with bpy.data.libraries.load(path) as (src, dst):
                if "Smooth by Angle" in src.node_groups:
                    dst.node_groups = ["Smooth by Angle"]
            ng = bpy.data.node_groups.get("Smooth by Angle")
            if ng:
                break
    if ng is None:
        raise RuntimeError("'Smooth by Angle' node group not found in the Essentials assets")
    mod = obj.modifiers.get("Smooth by Angle") or obj.modifiers.new("Smooth by Angle", "NODES")
    mod.node_group = ng
    for item in ng.interface.items_tree:
        if getattr(item, "in_out", None) == "INPUT" and item.name == "Angle":
            props = getattr(mod, "properties", None)
            if props is not None and hasattr(props, "inputs"):          # 5.2+
                getattr(props.inputs, item.identifier).value = rad
            else:                                                       # 4.x
                mod[item.identifier] = rad
    obj.update_tag()
    return mod


def tri_count(obj, evaluated=True):
    obj = _obj(obj)
    if evaluated:
        dg = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
        return n
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def apply_modifiers(obj):
    """Apply the whole stack without bpy.ops (safe headless)."""
    obj = _obj(obj)
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = obj.data
    obj.modifiers.clear()
    obj.data = new
    if old.users == 0:
        bpy.data.meshes.remove(old)


def decimate(obj, method="PLANAR", ratio=0.5, angle=5.0, iterations=1, delimit=("MATERIAL", "SEAM", "UV"),
             symmetry_axis=None, apply=True):
    """method: COLLAPSE (ratio), PLANAR (merge faces within `angle` degrees; keeps hard edges) or UNSUBDIV
    (undo `iterations` of grid subdivision). Returns tris before/after and new non-manifold edges."""
    obj = _obj(obj)
    before, nm_before = tri_count(obj), _topology(obj)["non_manifold_edges"]
    mod = obj.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = {"PLANAR": "DISSOLVE"}.get(method, method)
    if method == "COLLAPSE":
        mod.ratio = ratio
        if symmetry_axis:
            mod.use_symmetry, mod.symmetry_axis = True, symmetry_axis
    elif method == "PLANAR":
        mod.angle_limit = math.radians(angle)
        mod.delimit = set(delimit)
    elif method == "UNSUBDIV":
        mod.iterations = iterations
    after = tri_count(obj)
    if apply:
        apply_modifiers(obj)
    nm_after = _topology(obj)["non_manifold_edges"]
    warns = []
    if after >= before:
        warns.append("decimate removed nothing (UNSUBDIV needs grid topology; PLANAR needs coplanar faces)")
    if nm_after > nm_before:
        warns.append(f"decimate added {nm_after - nm_before} non-manifold edges")
    return {"object": obj.name, "method": method, "tris_before": before, "tris_after": after,
            "applied": apply, "warnings": warns}


def triangulate(obj, quad_method="BEAUTY", ngon_method="BEAUTY", apply=False):
    """Last-in-stack Triangulate. Only needed when you must control the diagonals (concave quads, deforming
    areas, an engine that must match the .blend); glTF export triangulates everything anyway."""
    obj = _obj(obj)
    mod = obj.modifiers.new("Triangulate", "TRIANGULATE")
    mod.quad_method, mod.ngon_method = quad_method, ngon_method
    if hasattr(mod, "keep_custom_normals"):
        mod.keep_custom_normals = True
    if apply:
        apply_modifiers(obj)
    return {"object": obj.name, "tris": tri_count(obj), "applied": apply}


def _lin_to_srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _base_color(mat):
    if mat and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                return tuple(n.inputs["Base Color"].default_value)
    return tuple(mat.diffuse_color) if mat else (0.8, 0.8, 0.8, 1.0)


def make_palette(colors, name="Palette", cell_px=8):
    """Square image of colour cells (linear RGBA in, stored sRGB), packed so glTF can export it."""
    n = max(1, math.ceil(math.sqrt(len(colors))))
    w = n * cell_px
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, w, alpha=False)
    if tuple(img.size) != (w, w):
        img.scale(w, w)
    px = [0.0] * (w * w * 4)
    for i, c in enumerate(colors):
        cx, cy = i % n, i // n
        rgb = [_lin_to_srgb(v) for v in c[:3]]
        for y in range(cy * cell_px, (cy + 1) * cell_px):
            for x in range(cx * cell_px, (cx + 1) * cell_px):
                k = (y * w + x) * 4
                px[k:k + 4] = [*rgb, 1.0]
    img.pixels = px
    img.pack()
    return img, n


def _cell_uv(index, n, margin=0.25):
    x0, y0, s = (index % n) / n, (index // n) / n, 1.0 / n
    return x0 + s * margin, y0 + s * margin, s * (1 - 2 * margin)


def palette_from_materials(objects, mode="TEXTURE", name="Palette", cell_px=8, keep_uv=False):
    """Turn per-colour blockout materials into ONE material. mode TEXTURE: palette image + every face's UVs
    scaled into its colour's cell (Closest filtering). mode VERTEX: per-face corner colours + Color Attribute
    node. Colours come from each slot's Principled Base Color. Fewer materials = fewer draw calls."""
    objs = [_obj(o) for o in objects]
    colors, key = [], {}
    for o in objs:
        for slot in o.material_slots:
            c = tuple(round(v, 4) for v in _base_color(slot.material))
            if c not in key:
                key[c] = len(colors)
                colors.append(c)
    if not colors:
        colors, key = [(0.8, 0.8, 0.8, 1.0)], {(0.8, 0.8, 0.8, 1.0): 0}
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):                                    # always on (and deprecated) in 5.x
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.8
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    img = None
    if mode == "TEXTURE":
        img, n = make_palette(colors, name, cell_px)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image, tex.interpolation = img, "Closest"                 # glTF: NEAREST sampler, no bleeding
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    elif mode == "VERTEX":
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Color"
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        raise ValueError("mode must be TEXTURE or VERTEX")
    for o in objs:
        me = o.data
        slot_idx = [key[tuple(round(v, 4) for v in _base_color(s.material))] for s in o.material_slots] or [0]
        face_cell = [slot_idx[min(p.material_index, len(slot_idx) - 1)] for p in me.polygons]
        if mode == "TEXTURE":
            uv = me.uv_layers.get("UVMap") if keep_uv else None
            src = [(l.uv.x, l.uv.y) for l in uv.data] if uv else None
            uv = uv or me.uv_layers.get("Palette") or me.uv_layers.new(name="Palette")
            for p, cell in zip(me.polygons, face_cell):
                x0, y0, s = _cell_uv(cell, n)
                loops = list(p.loop_indices)
                if src:
                    pts = [src[i] for i in loops]
                else:                                                  # project the face onto its own plane
                    t = p.normal.orthogonal().normalized()
                    b = p.normal.cross(t)
                    pts = [(me.vertices[me.loops[i].vertex_index].co.dot(t),
                            me.vertices[me.loops[i].vertex_index].co.dot(b)) for i in loops]
                mnx, mny = min(q[0] for q in pts), min(q[1] for q in pts)
                span = max(max(q[0] for q in pts) - mnx, max(q[1] for q in pts) - mny) or 1.0
                for i, q in zip(loops, pts):
                    uv.data[i].uv = (x0 + (q[0] - mnx) / span * s, y0 + (q[1] - mny) / span * s)
            uv.active = uv.active_render = True
        else:
            attr = me.color_attributes.get("Color") or me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
            for p, cell in zip(me.polygons, face_cell):
                for i in p.loop_indices:
                    attr.data[i].color = colors[cell]                 # linear in, stored sRGB by Blender
            me.color_attributes.active_color = attr
            me.color_attributes.render_color_index = me.color_attributes.find("Color")
        me.materials.clear()
        me.materials.append(mat)
    return {"material": mat.name, "mode": mode, "colors": len(colors),
            "image": img.name if img else None, "objects": [o.name for o in objs]}


def set_pivot(obj, pivot="BOTTOM_CENTER", to_world_origin=True, apply_rotation=True, apply_scale=True):
    """Bake rotation/scale into the mesh and move the origin. pivot: BOTTOM_CENTER (props, characters),
    CENTER, MIN_CORNER (modular kit pieces on a grid). No bpy.ops."""
    obj = _obj(obj)
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    loc, rot, scl = obj.matrix_basis.decompose()
    bake = Matrix.Identity(4)
    if apply_rotation:
        bake = rot.to_matrix().to_4x4() @ bake
    if apply_scale:
        bake = bake @ Matrix.Diagonal((*scl, 1.0))
    obj.data.transform(bake)
    rest = Matrix.LocRotScale(loc, None if apply_rotation else rot, None if apply_scale else scl)
    obj.matrix_basis = rest
    vs = [v.co for v in obj.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    if pivot == "BOTTOM_CENTER":
        p = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    elif pivot == "CENTER":
        p = (lo + hi) / 2
    elif pivot == "MIN_CORNER":
        p = lo
    else:
        raise ValueError("pivot must be BOTTOM_CENTER, CENTER or MIN_CORNER")
    obj.data.transform(Matrix.Translation(-p))
    obj.location = (0, 0, 0) if to_world_origin else rest @ p   # keep the asset where it was in the scene
    obj.data.update()
    bpy.context.view_layer.update()
    return {"object": obj.name, "pivot": pivot, "dimensions": [round(v, 4) for v in obj.dimensions]}


def _topology(obj):
    obj = _obj(obj)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    bm = bmesh.new()
    bm.from_mesh(ev.to_mesh())
    ev.to_mesh_clear()
    r = {"verts": len(bm.verts), "faces": len(bm.faces),
         "tris": sum(len(f.verts) - 2 for f in bm.faces),
         "quads": sum(1 for f in bm.faces if len(f.verts) == 4),
         "ngons": sum(1 for f in bm.faces if len(f.verts) > 4),
         "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold and not e.is_wire),
         "boundary_edges": sum(1 for e in bm.edges if e.is_boundary),
         "loose_edges": sum(1 for e in bm.edges if e.is_wire),
         "loose_verts": sum(1 for v in bm.verts if not v.link_edges),
         "zero_area_faces": sum(1 for f in bm.faces if f.calc_area() < 1e-10)}
    bm.free()
    return r


def report(objects, kind=None, budget=None):
    """Polycount per object and total, topology problems and export readiness. Uses the evaluated mesh."""
    rows, warns, total = [], [], 0
    bpy.context.view_layer.update()                                    # fresh dimensions after mesh edits
    for o in objects:
        obj = _obj(o)
        t = _topology(obj)
        vs = [v.co for v in obj.data.vertices]
        t.update({"name": obj.name, "materials": len([m for m in obj.data.materials if m]),
                  "uv_maps": [u.name for u in obj.data.uv_layers],
                  "color_attributes": [a.name for a in obj.data.color_attributes],
                  "scale": [round(v, 4) for v in obj.scale],
                  "rotation_applied": all(abs(v) < 1e-6 for v in obj.rotation_euler),
                  "dimensions": [round(v, 4) for v in obj.dimensions],
                  "pivot_at_bottom": bool(vs) and abs(min(v.z for v in vs)) < 1e-4})
        total += t["tris"]
        for k in ("non_manifold_edges", "loose_edges", "loose_verts", "zero_area_faces"):
            if t[k]:
                warns.append(f"{obj.name}: {t[k]} {k.replace('_', ' ')}")
        if any(abs(s - 1) > 1e-4 for s in obj.scale):
            warns.append(f"{obj.name}: unapplied scale {t['scale']}")
        if not t["uv_maps"] and not t["color_attributes"]:
            warns.append(f"{obj.name}: no UVs and no colour attribute")
        if t["materials"] > 1:
            warns.append(f"{obj.name}: {t['materials']} materials = {t['materials']} draw calls; consider one palette")
        if max(obj.dimensions, default=0) > 100 or 0 < max(obj.dimensions, default=0) < 0.01:
            warns.append(f"{obj.name}: size {t['dimensions']} m looks off (1 unit = 1 m in Unity/Godot/glTF)")
        rows.append(t)
    limit = budget or BUDGETS.get(kind)
    if limit and total > limit:
        warns.append(f"{total} tris is above the {kind or 'given'} rule-of-thumb mark {limit}; check the silhouette needs it")
    return {"objects": rows, "total_tris": total, "budget": limit, "kind": kind, "warnings": warns}


def run(object, kind="prop", shading="flat", angle=30.0, pivot="BOTTOM_CENTER", decimate_planar=None,
        palette=None):
    """Finish an existing blockout: optional planar decimate, shading, optional palette, pivot, report."""
    steps = {}
    if decimate_planar:
        steps["decimate"] = decimate(object, "PLANAR", angle=decimate_planar)
    steps["shade"] = shade(object, shading, angle)
    if palette:
        steps["palette"] = palette_from_materials([object], mode=palette)
    steps["pivot"] = set_pivot(object, pivot)
    steps["report"] = report([object], kind=kind)
    return steps


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
