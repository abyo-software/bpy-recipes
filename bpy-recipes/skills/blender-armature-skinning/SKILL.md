---
name: blender-armature-skinning
description: Build a Blender bone chain from exact head/tail positions, bind a mesh with weights (automatic or distance-based), and add IK with a target and chain length.
---

# Armature, skinning and IK

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/armature_skin.py").read())
__result__ = run(armature="Rig", mesh="Arm", bind="NEAREST", bones=[
    {"name": "upper", "head": [0,0,0],   "tail": [0,0,2]},
    {"name": "lower", "head": [0,0,2],   "tail": [0,0,3.5], "parent": "upper", "connect": True},
    {"name": "hand",  "head": [0,0,3.5], "tail": [0,0,4],   "parent": "lower", "connect": True}],
    ik={"bone": "lower", "target": "IK_Target", "chain_count": 2})
```
`bind="NEAREST"` gives deterministic weights from distance to each bone segment (pure data, works headless). `bind="AUTO"` uses Blender's heat weights.

## Gotchas
- Bone coordinates are armature-local. Keep the armature at the origin with no rotation/scale while building.
- `edit_bones` exist only in Edit Mode and are written back when leaving it. Read `bones`/`pose.bones` after `mode_set("OBJECT")`.
- Set parents in a second pass; a parent must exist first. `use_connect=True` moves the child head onto the parent tail.
- Automatic weights fail silently on non-manifold or overlapping meshes ("Bone Heat Weighting failed"): check for empty groups and fall back to NEAREST.
- The mesh needs enough loops along the bend, or it deforms like a stick.
- IK: `chain_count=0` means "to the root" and bends the whole rig. Put the constraint on the last bone that should bend (e.g. forearm), with a target empty at its tail. Add a pole target to fix knee/elbow direction.
- Parenting must keep the world transform (`matrix_parent_inverse`), or the mesh jumps.

## Verify
Move the IK target and check the bone tail follows; evaluate the mesh and check vertices moved. Weight check: vertices near each bone have that bone's weight ≥ 0.5.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/armature_skin.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
