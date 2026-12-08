import json, math, os, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import *  # noqa
import bmesh


def glb_json(path):
    with open(path, "rb") as f:
        data = f.read()
    clen = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + clen])


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
    return m


def t():
    empty_scene()
    la = load("blender-lowpoly-asset", "lowpoly_asset.py")
    ge = load("blender-gltf-export", "gltf_export.py")

    # 1. blockout: 8-sided barrel, size in mesh data, base on the origin
    b = la["block"]("Barrel", "cylinder", size=(0.6, 0.6, 0.9), segments=8)
    r = la["report"](["Barrel"], kind="prop")["objects"][0]
    measure("barrel", {k: r[k] for k in ("tris", "faces", "dimensions", "non_manifold_edges")})
    need(r["tris"] == 28 and r["faces"] == 10, f"8-seg cylinder tris/faces {r['tris']}/{r['faces']} != 28/10")
    need(all(near(a, e, 1e-4) for a, e in zip(r["dimensions"], (0.6, 0.6, 0.9))), f"dims {r['dimensions']}")
    need(r["pivot_at_bottom"] and tuple(b.scale) == (1, 1, 1), "base not at origin or scale not 1")
    need(r["non_manifold_edges"] == 0 and r["loose_verts"] == 0, "fresh blockout not clean")

    # 2. shading: flat, then smooth by angle (sides 45 deg apart stay smooth at 50, caps 90 deg stay hard)
    la["shade"]("Barrel", "flat")
    need(not any(p.use_smooth for p in b.data.polygons), "flat shading left smooth faces")
    s = la["shade"]("Barrel", "angle", angle=50)
    measure("shade_attr", s)
    need(all(p.use_smooth for p in b.data.polygons), "angle shading left flat faces")
    need(s.get("sharp_edges") == 16, f"sharp edges {s.get('sharp_edges')} != 16 (two cap rings)")
    s40 = la["shade"]("Barrel", "angle", angle=40)
    need(s40.get("sharp_edges") == 24, f"at 40 deg every side edge should be sharp too: {s40.get('sharp_edges')}")
    m = la["block"]("ModBarrel", "cylinder", size=(0.6, 0.6, 0.9), segments=8)
    sm = la["shade"]("ModBarrel", "angle", angle=50, use_modifier=True)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = m.evaluated_get(dg).to_mesh()
    att = ev.attributes.get("sharp_edge")
    n_ev = sum(1 for d in att.data if d.value) if att else 0
    m.evaluated_get(dg).to_mesh_clear()
    measure("shade_modifier", {"result": sm, "evaluated_sharp_edges": n_ev})
    need(m.modifiers and m.modifiers[0].type == "NODES", "Smooth by Angle modifier missing")
    need(n_ev == 16, f"Smooth by Angle modifier: evaluated sharp edges {n_ev} != 16")

    # 3. decimate: planar merges a subdivided cube back to 6 faces; collapse halves a sphere; no-op warns
    cube = la["block"]("Sub", "cube")
    bm = bmesh.new(); bm.from_mesh(cube.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=3, use_grid_fill=True)
    bm.to_mesh(cube.data); bm.free()
    d = la["decimate"]("Sub", "PLANAR", angle=5)
    measure("planar", d)
    need(d["tris_before"] == 192 and d["tris_after"] == 12 and len(cube.data.polygons) == 6, f"planar {d}")
    need(not d["warnings"] and not cube.modifiers, f"planar warnings/mods {d['warnings']}")
    sph = la["block"]("Ball", "sphere", size=(1, 1, 1), segments=16, rings=8)
    c = la["decimate"]("Ball", "COLLAPSE", ratio=0.5)
    measure("collapse", c)
    need(0.4 * c["tris_before"] <= c["tris_after"] <= 0.6 * c["tris_before"], f"collapse {c}")
    noop = la["decimate"]("Barrel", "PLANAR", angle=1, apply=False)
    need(noop["warnings"] and "removed nothing" in noop["warnings"][0], f"no-op decimate not flagged {noop}")
    b.modifiers.clear()

    # 4. palette texture: two blockout colours -> one material, UVs inside the right cells, Closest filter
    crate = la["block"]("Crate", "cube", size=(1, 1, 1))
    crate.data.materials.append(mat("Wood", (0.30, 0.12, 0.04)))
    crate.data.materials.append(mat("Red", (0.80, 0.02, 0.02)))
    top = max(crate.data.polygons, key=lambda p: p.center.z)
    top.material_index = 1
    p = la["palette_from_materials"](["Crate"], mode="TEXTURE")
    measure("palette", p)
    need(p["colors"] == 2 and len(crate.data.materials) == 1, f"palette {p}")
    img = bpy.data.images[p["image"]]
    w = img.size[0]
    px = list(img.pixels)
    uv = crate.data.uv_layers.active.data

    def sample(face):
        u = sum(uv[i].uv.x for i in face.loop_indices) / face.loop_total
        v = sum(uv[i].uv.y for i in face.loop_indices) / face.loop_total
        k = (int(v * w) * w + int(u * w)) * 4
        return px[k:k + 3]

    def srgb(c):
        return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055

    red, side = sample(top), sample(crate.data.polygons[0] if crate.data.polygons[0] != top else crate.data.polygons[1])
    measure("palette_samples", {"top": [round(x, 3) for x in red], "side": [round(x, 3) for x in side]})
    need(near(red[0], srgb(0.8), 0.01) and near(red[1], srgb(0.02), 0.01), f"top face samples {red}")
    need(near(side[0], srgb(0.30), 0.01) and near(side[2], srgb(0.04), 0.01), f"side face samples {side}")
    need(img.packed_file is not None, "palette image not packed")

    # 5. vertex colours on a second prop
    post = la["block"]("Post", "cylinder", size=(0.2, 0.2, 1.2), segments=6)
    post.data.materials.append(mat("Paint", (0.1, 0.3, 0.8)))
    v = la["palette_from_materials"](["Post"], mode="VERTEX", name="PostColors")
    ca = post.data.color_attributes.get("Color")
    need(ca and ca.domain == "CORNER" and near(ca.data[0].color[2], 0.8, 0.01), f"vertex colours {v}")

    # 6. pivot: rotated, scaled, moved object -> transforms baked, bottom-centre origin at world origin
    piv = la["block"]("Rock", "ico", size=(1, 1, 1), base_at_zero=False)
    piv.location, piv.rotation_euler, piv.scale = (3, 0, 1), (0, 0, math.radians(90)), (2, 1, 1)
    bpy.context.view_layer.update()
    wv = [piv.matrix_world @ v.co for v in piv.data.vertices]
    want = [max(c[i] for c in wv) - min(c[i] for c in wv) for i in range(3)]
    sp = la["set_pivot"]("Rock", "BOTTOM_CENTER")
    rr = la["report"](["Rock"])["objects"][0]
    measure("pivot", {"set": sp, "dims": rr["dimensions"]})
    need(tuple(piv.location) == (0, 0, 0) and rr["scale"] == [1, 1, 1] and rr["rotation_applied"], "transforms not baked")
    need(rr["pivot_at_bottom"] and all(near(a, e, 1e-4) for a, e in zip(rr["dimensions"], want)), f"pivot/dims {rr['dimensions']}")

    # 7. export both colour styles and read the GLB back
    out = os.path.join(OUT, "lowpoly.glb")
    ex = ge["run"](["Crate", "Post"], out)
    doc = glb_json(out)
    measure("export", {"warnings": ex["warnings"], "mesh_nodes": ex["file"]["mesh_nodes"]})
    need(sorted(ex["file"]["mesh_nodes"]) == ["Crate", "Post"], f"exported {ex['file']['mesh_nodes']}")
    need(not any("cannot express" in x for x in ex["warnings"]), f"palette material not glTF-safe {ex['warnings']}")
    pal = next(m for m in doc["materials"] if m["name"] == "Palette")
    need("baseColorTexture" in pal.get("pbrMetallicRoughness", {}), "palette texture not exported")
    need(any(s.get("magFilter") == 9728 for s in doc.get("samplers", [])), f"no NEAREST sampler {doc.get('samplers')}")
    post_mesh = doc["meshes"][next(n["mesh"] for n in doc["nodes"] if n.get("name") == "Post")]
    need("COLOR_0" in post_mesh["primitives"][0]["attributes"], "vertex colours not exported as COLOR_0")

    # 8. checks: loose vertex + missing face are reported; budget mark; triangulate
    bad = la["block"]("Broken", "cube")
    bm = bmesh.new(); bm.from_mesh(bad.data)
    bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[0]], context="FACES_ONLY")
    bm.verts.new((5, 5, 5)); bm.to_mesh(bad.data); bm.free()
    big = la["block"]("Dense", "sphere", segments=64, rings=32)
    rep = la["report"](["Broken", "Dense"], kind="prop")
    measure("report_warnings", rep["warnings"])
    br = rep["objects"][0]
    need(br["non_manifold_edges"] == 4 and br["loose_verts"] == 1, f"broken mesh report {br}")
    need(any("rule-of-thumb" in x for x in rep["warnings"]), "budget mark not reported")
    tri = la["triangulate"]("Barrel", apply=True)
    need(tri["tris"] == 28 and all(len(p.vertices) == 3 for p in b.data.polygons), f"triangulate {tri}")


main(t)
