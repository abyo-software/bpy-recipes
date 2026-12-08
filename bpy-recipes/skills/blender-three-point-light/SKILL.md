---
name: blender-three-point-light
description: Set up key, fill and rim lights in Blender aimed at a subject, sized to it, with sensible wattage per light type, and check each light actually points at the subject.
---

# Three-point lighting

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/three_point.py").read())
__result__ = run(subject="Subject", key=1000, fill=300, rim=500, rim_type="SPOT")
```
Places Key at 45° azimuth / 35° up, Fill at −55° / 15°, Rim behind (+180°) / 45°, at a distance from the subject size (or `distance=`), aims each, and returns distance and `aim_error_deg` per light.

## Gotchas
- Lights shine down local −Z. Aim with `(target - loc).to_track_quat('-Z','Y')`, then `view_layer.update()` before reading `matrix_world`.
- Power units: Point/Spot/Area in W (a 1 m² area at 3–5 m: 300–1500 W); Sun in W/m² (1–10). A "1000" sun blows out everything.
- Area light `size` controls softness; scale with the subject.
- Spot `spot_size` is the full cone angle in radians.
- Typical ratios: fill 25–50% of key, rim 50–100% of key.
- EEVEE and Cycles differ in falloff; preview in the target engine.

## Verify
For each light: angle between its −Z axis and (subject − light) < 2°; distance in the intended range; rim azimuth ≈ key + 180°.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/three_point.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
