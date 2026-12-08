---
name: blender-keyframes
description: Keyframe Blender objects with exact interpolation, loops and NLA clips, using the slotted-action API of Blender 4.4+/5.x where Action.fcurves no longer exists.
---

# Keyframes, interpolation and NLA

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/keyframes.py").read())
__result__ = run(object="Spinner", data_path="rotation_euler", index=2,
                 keys=[[1, 0.0], [48, 6.283185]], interpolation="LINEAR", frame_range=[1, 48])
```
Helpers: `fcurves_of(obj)` (works on 4.x and 5.x), `fcurve()`, `set_interpolation()`, `make_cyclic()`, `new_action_for(obj, name)`, `push_to_nla(obj, track, start)`, `sample(obj, path, index, frames)`.

## Gotchas
- **Blender 5.0 removed `Action.fcurves`/`Action.groups`.** F-curves live in `action.layers[0].strips[0].channelbag(slot).fcurves`; use `bpy_extras.anim_utils.action_get_channelbag_for_slot(action, obj.animation_data.action_slot)`. Old snippets that loop `action.fcurves` raise AttributeError.
- Default interpolation is Bezier (ease in/out). "Constant speed" needs LINEAR on every key.
- Rotation is in radians. A full turn = 2π (6.283185). With `index=-1` give all three values.
- Keyframing `rotation_euler` does nothing visible if `rotation_mode` is QUATERNION.
- A Cycles F-modifier loops a clip; `frame_end` of the scene does not.
- NLA: push the action into a strip, then set `animation_data.action = None`, or the active action plays on top. Give spare actions `use_fake_user=True` or they vanish on save.
- `frame_set()` is needed before reading evaluated values in a script.

## Verify
`sample(obj, "rotation_euler", 2, [12.75, 24.5, 36.25])` against the linear expectation; `fcurves_of(obj)` lists only the channels you meant to key.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/keyframes.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
