---
name: blender-rig-doctor
description: Diagnose and repair a Blender armature and skinned meshes: L/R bone names, missing Armature modifier or vertex groups, zero or excess weights, broken constraints.
---

# Rig diagnosis and repair

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/rig_doctor.py").read())
__result__ = run(armature="Rig")            # report only
__result__ = run(armature="Rig", fix=True)  # fix + re-diagnose
```
`fix=True` renames to `.L/.R` (bones and groups), adds or points Armature modifiers (moved to the top), creates missing deform groups, keeps the 4 strongest weights and normalizes them. It does **not** invent weights for zero-weight vertices or pick IK targets: those stay in the report for a human or a re-bind.

## What each finding means
| type | fix |
|---|---|
| non_standard_side_names | rename to `name.L`/`name.R`; symmetrize and X-mirror need it |
| mesh_without_armature_modifier | add Armature modifier → rig, first in stack |
| missing_vertex_groups | add group (empty) or re-bind with weights |
| zero_weight_vertices | paint, or re-bind (`blender-armature-skinning`) |
| too_many_influences | limit to 4 (game engines) |
| constraint_no_target / bad_subtarget | set a target; ask which one if unclear |
| ik_chain_zero | set `chain_count` to the limb length (2 for arm/leg) |

## Gotchas
- Renaming a bone does **not** rename the vertex group: rename both, or the mesh stops following.
- Bone roll is only readable in Edit Mode as `roll`; the recipe uses `Bone.AxisRollFromMatrix` instead.
- Normalizing must skip non-deform groups (masks, etc.). Pass the armature so only deform-bone groups change.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/rig_doctor.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
