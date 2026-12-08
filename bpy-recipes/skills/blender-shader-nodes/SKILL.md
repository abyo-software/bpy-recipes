---
name: blender-shader-nodes
description: Create or rewire Blender material node trees (Principled BSDF, textures, Map Range, Mix, image maps) by socket name, with Blender 4/5 input names and correct colour spaces.
---

# Shader node wiring

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/shader_nodes.py").read())
__result__ = run(material="RoughMetal", object="Ball",
    bsdf={"Metallic": 1.0, "Base Color": [0.8, 0.5, 0.2]},
    nodes=[{"type": "ShaderNodeTexNoise", "name": "Noise", "inputs": {"Scale": 8}},
           {"type": "ShaderNodeMapRange", "name": "Range", "props": {"data_type": "FLOAT"},
            "inputs": {"To Min": 0.2, "To Max": 0.6}}],
    links=[["Noise", "Fac", "Range", "Value"], ["Range", "Result", "Principled BSDF", "Roughness"]])
```
Helpers: `socket()` picks the *enabled* socket of a duplicated name, `link()` replaces an existing input link, `image_texture(mat, path, non_color=True)`, `describe(mat)`.

## Gotchas
- Blender 4.0 renamed Principled inputs: `Specular`→`Specular IOR Level`, `Transmission`→`Transmission Weight`, `Subsurface`→`Subsurface Weight`, `Clearcoat`→`Coat Weight`, `Sheen`→`Sheen Weight`, `Emission`→`Emission Color`. The recipe translates old names.
- Map Range, Mix and Random Value have several sockets with the same name (one per data type). `inputs["From Min"]` may hit a disabled one. Set `data_type` first, then pick the enabled socket.
- Colour inputs take RGBA (4 values). The recipe pads RGB.
- Normal, roughness, metallic, AO and other data maps: image colour space **Non-Color**. Base colour: sRGB. Normal maps go through a `ShaderNodeNormalMap` node, never straight into `Normal`.
- `mat.use_nodes` is deprecated in 5.x (always node-based); setting it is harmless in 4.x.
- An input accepts one link; adding another silently replaces it. Check with `describe()`.

## Verify
`describe(mat)["links"]` lists every link as (from node, socket, to node, socket); `unlinked_outputs` shows dead nodes.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/shader_nodes.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
