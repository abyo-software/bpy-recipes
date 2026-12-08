---
name: blender-uv-bake
description: UV-unwrap a Blender mesh and bake AO, normal, diffuse or roughness maps with Cycles (including high-to-low poly), headless-safe, with the right image colour space.
---

# UV unwrap and texture baking

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/uv_bake.py").read())
__result__ = run(object="Rock", bake_type="AO", size=1024, out_path=r"D:/out/rock_ao.png")
# high -> low:  run(object="Low", bake_type="NORMAL", selected_to_active="High")
```
`run()` re-unwraps only if the UVs are missing, outside 0..1 or degenerate, creates one reusable `BakeTarget` node per material, bakes on CPU, saves the PNG, restores the render engine and returns UV stats and pixel min/mean/max.
Pieces: `unwrap()`, `uv_report()`, `bake_target()`, `bake()`.

## Gotchas
- Cycles only. EEVEE cannot bake.
- Cycles bakes into the **active** Image Texture node of **every** material on the object. The node must not be connected to the shader (feedback).
- Data maps (normal, roughness, AO, metallic) must be Non-Color; colour maps sRGB.
- Smart UV and other unwrap operators need Edit Mode with faces selected. In background, set the object active and selected first.
- `uv.active_render` decides which UV map bakers and exporters use, not just `active`.
- DIFFUSE without turning off Direct/Indirect bakes lighting into the colour.
- Selected-to-active: high poly selected, low poly **active**; set `cage_extrusion` (≈ a few % of size) or rays miss.
- A bake that "succeeds" can still be empty: check the pixel range (all 0 or all 1 means no geometry was hit or wrong UVs).

## Verify
`uv_report()` → `in_0_1`, `uv_area` > 0.2, `zero_area_faces` ≈ 0; after baking, `max_red − min_red` > 0.1 and the PNG exists.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/uv_bake.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
