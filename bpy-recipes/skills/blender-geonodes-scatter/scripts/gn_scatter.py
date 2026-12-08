"""Geometry Nodes scatter built with name-based sockets. Blender 4.2+ / 5.x.

    exec(open(r"<skill>/scripts/gn_scatter.py").read())
    __result__ = run(target="Hill", instance="Pebble", density=5, seed=3,
                     scale_min=0.5, scale_max=1.5, align_to_normal=True)
Poisson mode: pass distance_min (>0) and density as "Density Max".
"""
import bpy


def _in(node, name):
    s = [x for x in node.inputs if x.name == name and x.enabled]
    if not s:
        raise KeyError(f"{node.bl_idname} has no enabled input '{name}': {[x.name for x in node.inputs if x.enabled]}")
    return s[0]


def _out(node, name):
    s = [x for x in node.outputs if x.name == name and x.enabled]
    if not s:
        raise KeyError(f"{node.bl_idname} has no enabled output '{name}': {[x.name for x in node.outputs if x.enabled]}")
    return s[0]


def new_tree(name):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    return ng


def add_group_input(ng, name, socket_type, default=None, min_value=None):
    s = ng.interface.new_socket(name, in_out="INPUT", socket_type=socket_type)
    if default is not None:
        s.default_value = default
    if min_value is not None and hasattr(s, "min_value"):
        s.min_value = min_value
    return s


def set_modifier_input(mod, name, value):
    """Modifier inputs are keyed by the interface socket *identifier* (Socket_2...), not the name.

    Blender 5.2+: mod.properties.inputs.<identifier>.value   (mod[...] raises
                  "id properties not supported for this type")
    Blender 4.x : mod[identifier] = value
    """
    for item in mod.node_group.interface.items_tree:
        if getattr(item, "in_out", None) == "INPUT" and item.name == name:
            props = getattr(mod, "properties", None)
            if props is not None and hasattr(props, "inputs"):
                getattr(props.inputs, item.identifier).value = value
            else:
                mod[item.identifier] = value
            mod.id_data.update_tag()     # without this the evaluated result can stay stale
            return item.identifier
    raise KeyError(name)


def run(target, instance=None, density=10.0, seed=0, distance_min=0.0, scale_min=1.0, scale_max=1.0,
        align_to_normal=True, keep_base=True, instance_cube_size=None, tree_name=None, modifier_name="Scatter"):
    obj = bpy.data.objects[target]
    poisson = distance_min > 0
    ng = new_tree(tree_name or f"Scatter_{target}")
    add_group_input(ng, "Density", "NodeSocketFloat", float(density), 0.0)
    add_group_input(ng, "Seed", "NodeSocketInt", int(seed))
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    gi.location, go.location = (-800, 0), (600, 0)

    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "POISSON" if poisson else "RANDOM"   # set BEFORE touching sockets
    dist.location = (-500, 0)
    L.new(_out(gi, "Geometry"), _in(dist, "Mesh"))
    L.new(_out(gi, "Density"), _in(dist, "Density Max" if poisson else "Density"))
    L.new(_out(gi, "Seed"), _in(dist, "Seed"))
    if poisson:
        _in(dist, "Distance Min").default_value = distance_min

    iop = N.new("GeometryNodeInstanceOnPoints")
    iop.location = (100, 0)
    L.new(_out(dist, "Points"), _in(iop, "Points"))

    if instance_cube_size:
        src = N.new("GeometryNodeMeshCube")
        _in(src, "Size").default_value = (instance_cube_size,) * 3
        L.new(_out(src, "Mesh"), _in(iop, "Instance"))
    else:
        src = N.new("GeometryNodeObjectInfo")
        _in(src, "Object").default_value = bpy.data.objects[instance]
        src.transform_space = "ORIGINAL"   # RELATIVE would bake the instance's world offset into every copy
        L.new(_out(src, "Geometry"), _in(iop, "Instance"))
    src.location = (-200, -250)

    if align_to_normal:
        # Normal is a VECTOR; Instance on Points.Rotation is a ROTATION socket. Never link them directly.
        al = N.new("FunctionNodeAlignRotationToVector")
        al.axis = "Z"
        al.location = (-200, -450)
        L.new(_out(dist, "Normal"), _in(al, "Vector"))
        L.new(_out(al, "Rotation"), _in(iop, "Rotation"))

    if scale_min != 1.0 or scale_max != 1.0:
        rv = N.new("FunctionNodeRandomValue")
        rv.data_type = "FLOAT"                    # set first: Min/Max sockets exist per data type
        rv.location = (-200, -650)
        _in(rv, "Min").default_value = scale_min
        _in(rv, "Max").default_value = scale_max
        L.new(_out(gi, "Seed"), _in(rv, "Seed"))
        L.new(_out(rv, "Value"), _in(iop, "Scale"))

    last = _out(iop, "Instances")
    if keep_base:
        j = N.new("GeometryNodeJoinGeometry")
        j.location = (350, 0)
        L.new(_out(gi, "Geometry"), _in(j, "Geometry"))
        L.new(last, _in(j, "Geometry"))
        last = _out(j, "Geometry")
    L.new(last, _in(go, "Geometry"))

    mod = obj.modifiers.new(modifier_name, "NODES")
    mod.node_group = ng
    return {"object": obj.name, "modifier": mod.name, "node_group": ng.name,
            "method": dist.distribute_method, "instances": count_instances(obj)}


def count_instances(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    return sum(1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == obj)


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
