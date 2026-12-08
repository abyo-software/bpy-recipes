---
name: blender-curve-array
description: Repeat a mesh along a curve (chains, fences, rails, cables) with Array Fit Curve + Curve modifier, with matching axes, applied scale and origin placement.
---

# Array along a curve

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/curve_array.py").read())
__result__ = run(object="Link", curve="Path", axis="X", gap=0.1)   # count=N for a fixed count
```
Returns the stack, the curve length, the number of copies and the evaluated size.

## Gotchas
- Array offset axis and Curve `deform_axis` must be the same axis (X/`POS_X`), and the mesh must be long along that axis.
- Order is **Array, then Curve**. Curve first bends one copy and the array then repeats a bent piece.
- Put the object at the curve object's origin with zero rotation; the first spline point should be at the curve's local origin. Offsets shift the whole row.
- Apply scale on both the object and the curve, or Fit Curve fills the wrong length.
- The path must be a CURVE object. Convert a mesh path with `object.convert(target='CURVE')`.
- `curve.data.use_stretch` and `use_deform_bounds` keep the row on the curve at the ends.
- Add Weld (or Array merge) only if the pieces should be one connected mesh.

## Verify
Copies ≈ curve length / (piece length × (1 + gap)); evaluated bbox ≈ curve bbox.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/curve_array.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
