"""Keyframes, interpolation, cycles and NLA with Blender 4.4+/5.x slotted actions.

    exec(open(r"<skill>/scripts/keyframes.py").read())
    __result__ = run(object="Spinner", data_path="rotation_euler", index=2,
                     keys=[[1, 0.0], [48, 6.283185]], interpolation="LINEAR", frame_range=[1, 48])
Blender 5.0 removed Action.fcurves / Action.groups. Reach F-curves through the
action's layer -> strip -> channelbag(slot). fcurves_of() does that and falls back for 4.x.
"""
import bpy


def channelbag(obj, create=False):
    ad = obj.animation_data or (obj.animation_data_create() if create else None)
    if ad is None or ad.action is None:
        return None
    act = ad.action
    if not hasattr(act, "layers"):          # Blender < 4.4: legacy action
        return act
    slot = ad.action_slot
    try:
        from bpy_extras import anim_utils
        if create:
            return anim_utils.action_ensure_channelbag_for_slot(act, slot)
        return anim_utils.action_get_channelbag_for_slot(act, slot)
    except (ImportError, AttributeError):
        for layer in act.layers:
            for strip in layer.strips:
                cb = strip.channelbag(slot)
                if cb:
                    return cb
    return None


def fcurves_of(obj):
    cb = channelbag(obj)
    return list(cb.fcurves) if cb else []


def fcurve(obj, data_path, index=0):
    return next((f for f in fcurves_of(obj) if f.data_path == data_path and f.array_index == index), None)


def insert_keys(obj, data_path, keys, index=-1):
    """keys: [[frame, value], ...]; value may be a list for index=-1 vector props."""
    for frame, value in keys:
        prop = obj.path_resolve(data_path)
        if index >= 0:
            prop[index] = value
        elif hasattr(prop, "__len__"):
            for i, v in enumerate(value):
                prop[i] = v
        else:
            setattr(obj, data_path, value)
        obj.keyframe_insert(data_path=data_path, index=index, frame=frame)


def set_interpolation(obj, data_path=None, mode="LINEAR", easing=None):
    n = 0
    for f in fcurves_of(obj):
        if data_path and f.data_path != data_path:
            continue
        for kp in f.keyframe_points:
            kp.interpolation = mode
            if easing:
                kp.easing = easing
            n += 1
        f.update()
    return n


def make_cyclic(obj, data_path=None):
    for f in fcurves_of(obj):
        if (data_path is None or f.data_path == data_path) and not any(m.type == "CYCLES" for m in f.modifiers):
            f.modifiers.new("CYCLES")


def push_to_nla(obj, track_name=None, start=None):
    """Push the active action down into a new NLA strip and clear the active action."""
    ad = obj.animation_data
    act = ad.action
    tr = ad.nla_tracks.new()
    tr.name = track_name or act.name
    st = tr.strips.new(act.name, int(start if start is not None else act.frame_range[0]), act)
    ad.action = None
    return {"track": tr.name, "strip": st.name, "frames": (st.frame_start, st.frame_end)}


def new_action_for(obj, name):
    """Start a fresh action on obj (e.g. a second clip) without touching the existing one."""
    ad = obj.animation_data or obj.animation_data_create()
    act = bpy.data.actions.new(name)
    ad.action = act
    act.use_fake_user = True       # keep it when no longer assigned (NLA/export clips)
    return act


def sample(obj, data_path, index, frames):
    f = fcurve(obj, data_path, index)
    return [round(f.evaluate(fr), 5) for fr in frames] if f else None


def run(object, data_path, keys, index=-1, interpolation="LINEAR", frame_range=None, cyclic=False, action_name=None):
    obj = bpy.data.objects[object]
    sc = bpy.context.scene
    if frame_range:
        sc.frame_start, sc.frame_end = frame_range
    if action_name:
        new_action_for(obj, action_name)
    insert_keys(obj, data_path, keys, index)
    set_interpolation(obj, data_path, interpolation)
    if cyclic:
        make_cyclic(obj, data_path)
    ad = obj.animation_data
    return {"object": obj.name, "action": ad.action.name,
            "slot": getattr(ad.action_slot, "identifier", None) if hasattr(ad, "action_slot") else None,
            "fcurves": [(f.data_path, f.array_index, len(f.keyframe_points)) for f in fcurves_of(obj)]}


if __name__ == "__main__":
    import json, sys
    _kw = json.loads(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else {}
    _save = _kw.pop("_save", None)
    print("RESULT:", json.dumps(run(**_kw), default=str))
    if _save:
        bpy.ops.wm.save_as_mainfile(filepath=_save)
