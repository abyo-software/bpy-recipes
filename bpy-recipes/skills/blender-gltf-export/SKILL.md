---
name: blender-gltf-export
description: Check and export Blender objects to glTF/GLB for web or game engines: pre-flight issues, export only the named objects, then read the file back to confirm.
---

# glTF / GLB export with checks

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/gltf_export.py").read())
__result__ = run(objects=["Crate"], filepath=r"D:/out/crate.glb")      # strict=True: stop on warnings
```
`preflight()` flags negative/unapplied scale, missing UVs or materials, unexported parents, shape keys + modifiers, nodes glTF cannot express, missing image files. `export()` selects exactly the listed objects (un-hiding hidden ones temporarily) and restores the user's selection. `inspect_glb()` reads the file's JSON chunk: nodes, mesh nodes, materials (baseColorFactor, metallic, roughness, textures), animations.

## Gotchas
- `use_selection=True` exports the *current selection*; stray selected objects leak in and hidden objects are silently dropped.
- glTF materials = Principled BSDF + image textures (+ Normal Map, Mix for some cases). Procedural textures, Voronoi/Noise, node groups → bake to images first (`blender-uv-bake`).
- Negative scale flips normals in engines. Apply scale.
- `export_apply=True` applies modifiers on export but then shape keys are dropped.
- Y-up conversion is on by default (`export_yup`); engines expect it.
- Animations export from actions/NLA; push each clip to its own NLA track (see `blender-keyframes`).
- `.gltf` writes separate `.bin` and textures next to it; `.glb` is one file.

## Verify
`inspect_glb(path)["mesh_nodes"]` must equal the intended objects; check each material's `baseColorFactor` / textures.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/gltf_export.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
