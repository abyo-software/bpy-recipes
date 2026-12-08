---
name: blender-modifier-stack
description: Build or fix a Blender modifier stack (Bevel, Array, Mirror, Boolean, Subsurf, Solidify...) in the right order with applied scale, then verify evaluated size or apply it.
---

# Modifier stack

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/modifier_stack.py").read())
__result__ = run(object="Rail", stack=[
    {"type": "BEVEL", "params": {"width": 0.05, "segments": 3, "limit_method": "ANGLE"}},
    {"type": "ARRAY", "params": {"count": 5, "relative_offset_displace": [1.1, 0, 0]}}])
```
Headless: `blender -b in.blend --python ${CLAUDE_SKILL_DIR}/scripts/modifier_stack.py -- '{"object":"Rail","stack":[...],"_save":"out.blend"}'`.
`run()` bakes scale into the mesh, adds the stack, returns `stack`, `warnings` (order lint) and `evaluated_dimensions`. `apply=True` applies everything without `bpy.ops` (safe headless).

## Order rules
- Mirror first (after Armature). Boolean before Bevel. Solidify before Bevel. Bevel before Subsurf. Triangulate / Weighted Normal last.
- Bevel→Array bevels each copy; Array→Bevel bevels the merged result. Both are valid: pick from the request.
- Array relative offset is in units of the object's own size; evaluated length = size × (1 + (count−1) × offset).

## Gotchas
- Unapplied scale makes Bevel width, Solidify thickness and Array offsets wrong. Apply scale first (rotation too if Mirror axis matters).
- Bevel `limit_method="NONE"` bevels every edge; use `ANGLE` for hard-surface work.
- Boolean cutters: set `display_type="WIRE"` and `hide_render=True`, or they render.
- `modifier_apply` via `bpy.ops` needs a context override in background; the recipe avoids ops.
- Applying drops shape keys. Check `obj.data.shape_keys` before applying.

## Verify
Compare `evaluated_dimensions` to the expected size; it uses the depsgraph, so it includes the whole stack.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/modifier_stack.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
