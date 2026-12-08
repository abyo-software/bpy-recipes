---
name: blender-geonodes-scatter
description: Scatter objects over a surface with Geometry Nodes (random or Poisson spacing, random scale, align to normal, keep the base mesh) and set modifier inputs in Blender 4.x/5.x.
---

# Geometry Nodes scatter

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/gn_scatter.py").read())
__result__ = run(target="Hill", instance="Pebble", density=5, seed=3,
                 scale_min=0.5, scale_max=1.5, align_to_normal=True)
# Poisson spacing: run(..., distance_min=0.5, density=10)   (density -> "Density Max")
# Built-in cube instead of an object: run(..., instance_cube_size=0.2)
```
Returns the node group name and the evaluated instance count. `set_modifier_input(mod, "Density", 2.0)` changes an exposed input.

## Gotchas
- Set `distribute_method` before touching sockets. RANDOM uses `Density`; POISSON uses `Distance Min` + `Density Max`.
- `Normal` is a vector; `Instance on Points.Rotation` is a rotation socket. Go through **Align Rotation to Vector** (axis Z). Linking Normal straight in gives wrong orientation.
- Random Value: set `data_type="FLOAT"` first; sockets exist per type (`Min`/`Max` by name, never by index).
- Object Info `transform_space`: `ORIGINAL` for instances. `RELATIVE` adds the instance object's own offset to every copy.
- Keep the base surface with Join Geometry (Group Input geometry + instances), or the mesh disappears.
- Modifier inputs are keyed by identifier (`Socket_2`), not name. **Blender 5.2:** `mod["Socket_2"] = v` raises "id properties not supported"; use `mod.properties.inputs.Socket_2.value = v` (the helper handles both) and `obj.update_tag()`.
- Instances are not real mesh until Realize Instances / apply. Exporters and `obj.data` only see the base mesh.

## Verify
Count instances from `depsgraph.object_instances` whose `parent.original` is the target; check scale range and that each instance's Z axis is within ~10° of the surface normal.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/gn_scatter.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
