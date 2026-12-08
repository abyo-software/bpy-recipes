"""Wire shader node trees by socket NAME, safely. Blender 4.x / 5.x.

    exec(open(r"<skill>/scripts/shader_nodes.py").read())
    __result__ = run(material="RoughMetal", object="Ball",
        bsdf={"Metallic": 1.0, "Base Color": [0.8, 0.5, 0.2, 1]},
        nodes=[{"type": "ShaderNodeTexNoise", "name": "Noise", "inputs": {"Scale": 8}},
               {"type": "ShaderNodeMapRange", "name": "Range", "inputs": {"To Min": 0.2, "To Max": 0.6}}],
        links=[["Noise", "Fac", "Range", "Value"], ["Range", "Result", "Principled BSDF", "Roughness"]])
"""
import bpy

# Principled BSDF names that changed in Blender 4.0 (old -> new).
RENAMED_INPUTS = {
    "Subsurface": "Subsurface Weight", "Specular": "Specular IOR Level", "Transmission": "Transmission Weight",
    "Clearcoat": "Coat Weight", "Clearcoat Roughness": "Coat Roughness", "Clearcoat Normal": "Coat Normal",
    "Sheen": "Sheen Weight", "Emission": "Emission Color",
}


def ensure_material(name, object=None, reset=False):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes") and not mat.use_nodes:
        mat.use_nodes = True  # 4.x; in 5.x materials always have a node tree
    nt = mat.node_tree
    if reset:
        nt.nodes.clear()
    if not any(n.bl_idname == "ShaderNodeBsdfPrincipled" for n in nt.nodes):
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        p.name = "Principled BSDF"
        p.location = (0, 0)
    out = output_node(mat)
    if out is None:
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (300, 0)
    if not out.inputs["Surface"].is_linked:
        nt.links.new(principled(mat).outputs["BSDF"], out.inputs["Surface"])
    if object:
        obj = bpy.data.objects[object]
        if mat.name not in [m.name for m in obj.data.materials if m]:
            if len(obj.data.materials) == 0:
                obj.data.materials.append(mat)
            else:
                obj.data.materials[0] = mat
    return mat


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")


def output_node(mat):
    outs = [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial"]
    return next((n for n in outs if n.is_active_output), outs[0] if outs else None)


def socket(sockets, name):
    """Find a socket by name or identifier, preferring the *enabled* one.

    Nodes such as Map Range / Mix / Random Value carry several sockets with the
    same name (one per data type); only one of them is enabled at a time.
    """
    name = RENAMED_INPUTS.get(name, name)
    cands = [s for s in sockets if s.name == name or s.identifier == name]
    enabled = [s for s in cands if s.enabled]
    if not (enabled or cands):
        raise KeyError(f"socket '{name}' not found; available: {[s.name for s in sockets if s.enabled]}")
    return (enabled or cands)[0]


def node(mat, name):
    n = mat.node_tree.nodes.get(name) or next((x for x in mat.node_tree.nodes if x.label == name), None)
    if n is None:
        raise KeyError(f"node '{name}' not in '{mat.name}': {[x.name for x in mat.node_tree.nodes]}")
    return n


def add_node(mat, type, name=None, inputs=None, props=None, location=None):
    n = mat.node_tree.nodes.new(type)
    if name:
        n.name = n.label = name
    for k, v in (props or {}).items():   # set props FIRST: they switch which sockets are enabled
        setattr(n, k, v)
    for k, v in (inputs or {}).items():
        set_input(n, k, v)
    if location:
        n.location = location
    return n


def set_input(n, name, value):
    s = socket(n.inputs, name)
    if isinstance(value, (list, tuple)):
        value = tuple(value)
        if len(value) == 3 and len(s.default_value) == 4:
            value = (*value, 1.0)
    s.default_value = value
    return s


def link(mat, from_node, from_socket, to_node, to_socket):
    a, b = node(mat, from_node), node(mat, to_node)
    out_s, in_s = socket(a.outputs, from_socket), socket(b.inputs, to_socket)
    for l in list(in_s.links):  # an input takes one link; replace instead of stacking
        mat.node_tree.links.remove(l)
    return mat.node_tree.links.new(out_s, in_s)


def image_texture(mat, path=None, name="Image", non_color=False, size=None):
    """Image Texture node. non_color=True for normal/roughness/metal maps."""
    if path:
        img = bpy.data.images.load(path, check_existing=True)
    else:
        w, h = size or (1024, 1024)
        img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    n = add_node(mat, "ShaderNodeTexImage", name=name)
    n.image = img
    return n


def describe(mat):
    nt = mat.node_tree
    return {
        "nodes": [(n.name, n.bl_idname) for n in nt.nodes],
        "links": [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in nt.links],
        "unlinked_outputs": [n.name for n in nt.nodes if n.outputs and not any(o.is_linked for o in n.outputs)
                             and n.bl_idname not in {"ShaderNodeOutputMaterial", "ShaderNodeTexImage"}],
    }


def run(material, object=None, bsdf=None, nodes=None, links=None, reset=False):
    """bsdf: {input name: value} for the Principled BSDF (old 3.x names are translated)."""
    mat = ensure_material(material, object, reset=reset)
    p = principled(mat)
    for k, v in (bsdf or {}).items():
        set_input(p, k, v)
    for spec in nodes or []:
        add_node(mat, spec["type"], spec.get("name"), spec.get("inputs"), spec.get("props"), spec.get("location"))
    for fn, fs, tn, ts in links or []:
        link(mat, fn, fs, tn, ts)
    return {"material": mat.name, **describe(mat)}


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
