---
name: blender-precise-modeling
description: Model parts to exact millimetre dimensions in Blender (boxes, cylinders, holes via applied booleans) and prove size, volume, watertightness and open holes for CAD or 3D printing.
---

# Dimension-exact modeling

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/precise_model.py").read())
set_display_mm()
box("Plate", size_mm=(40, 20, 4))
cylinder("Hole", diameter_mm=6, depth_mm=10)
boolean("Plate", "Hole", "DIFFERENCE")       # applied, cutter removed
__result__ = mesh_report("Plate")            # size_mm, center_mm, volume_mm3, watertight, ...
```
Headless: `blender -b --python ${CLAUDE_SKILL_DIR}/scripts/precise_model.py -- '{"parts":[{"kind":"box","name":"Plate","size_mm":[40,20,4]},{"kind":"cylinder","name":"Hole","diameter_mm":6,"depth_mm":10}],"booleans":[["Plate","Hole","DIFFERENCE"]],"_save":"plate.blend"}'`

## Gotchas
- 1 Blender unit = 1 m. 40 mm = 0.04. Display mm with `length_unit="MILLIMETERS"` and **keep `scale_length=1.0`**; changing scale_length changes what exporters write.
- Build size into mesh data, not object scale (`bmesh.ops.scale` or apply scale). Booleans and STL export behave with scale 1.
- Cutters must pass fully through (depth > thickness), or a skin is left. EXACT solver for coplanar or precise cuts.
- Apply the boolean and delete the cutter if the result must be standalone (STL/3D print).
- Cylinder segment count changes the hole volume slightly (64 segments ≈ −0.2%).
- `calc_volume` is only meaningful on watertight meshes; check `non_manifold_edges == 0` first.

## Verify
`mesh_report()` → `size_mm` within ±0.01, `watertight` True, `modifiers_left` empty, `scale` 1; `ray_hits("Plate", (0,0,10))` is False through the hole and True through solid material.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/precise_model.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
