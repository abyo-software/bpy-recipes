# Tested bpy Recipes for Blender

Thirteen Agent Skills for Blender jobs that AI agents do often and often get wrong. Each skill gives Claude a short procedure, the Blender 4.x/5.x traps to avoid, and a small bpy script (a "recipe") that does the job **and checks its own result**: the evaluated size of a modifier stack, the number of scattered instances, the camera's view of every corner of the subject, sampled animation values, the volume and watertightness of a part, the triangle count and loose or non-manifold geometry of a game asset, the contents of an exported glTF file read back. The recipes are plain, readable Python and are tested on Blender 5.2.3 LTS.

Claude only reads a skill's one-line description until a task needs it (about 40 tokens per skill), then reads the steps (about 500 tokens). The recipe itself is run by path, so Claude does not have to read or retype it.

| Skill | What it covers |
|---|---|
| `blender-modifier-stack` | modifier order, applied scale, order lint, apply without operators |
| `blender-shader-nodes` | wiring by socket name, Blender 4 input renames, Non-Color maps |
| `blender-geonodes-scatter` | random or Poisson scatter, align to normal, modifier inputs in 5.x |
| `blender-curve-array` | Array Fit Curve + Curve modifier |
| `blender-rig-doctor` | diagnose and fix bone names, Armature modifiers, vertex groups, weights |
| `blender-armature-skinning` | bone chain, binding, IK |
| `blender-uv-bake` | unwrap + Cycles bake (AO, normal, diffuse, roughness), headless |
| `blender-gltf-export` | pre-flight checks, export exactly the named objects, read the GLB back |
| `blender-lowpoly-asset` | low-poly blockout, flat / Smooth by Angle shading, decimate, palette or vertex colours, pivot, polycount report |
| `blender-camera-framing` | fit the subject in frame, proven by projection |
| `blender-three-point-light` | key, fill and rim lights, aimed and sized |
| `blender-keyframes` | interpolation, cycles, NLA, with the Blender 5 slotted-action API |
| `blender-precise-modeling` | millimetre-exact parts, applied booleans, volume and manifold check |

## Requirements

- **Blender 4.2 or newer** installed on the same computer as Claude Code. Tested on 5.2.3 LTS; the recipes handle the 4.x and 5.x API differences, but only 5.2.3 is covered by the test suite.
- **Claude Code** (the recipes need a shell or a Blender tool to run; see "How it runs").
- No account, API key or network access is needed.

## Install

In Claude Code, open `/plugin`, find **bpy-recipes** in the plugin directory and install it. Or add this repository as a marketplace:

```
/plugin marketplace add abyo-software/bpy-recipes
/plugin install bpy-recipes@bpy-recipes
```

To try it for one session without installing: `claude --plugin-dir ./bpy-recipes`.

Skills show up as `bpy-recipes:blender-gltf-export` and so on. Claude picks them by their descriptions; you can also name one ("use the blender-gltf-export skill").

## How it runs

Each recipe is a Python file inside Blender. Claude runs it in one of two ways:

1. **Blender is open and a Blender tool that runs Python is connected** (any MCP server for Blender with an "execute Python" tool). Claude sends a two-line snippet that loads the recipe and calls `run(...)`. Changes appear in your open scene.
2. **No such tool.** Claude runs Blender headless from the shell:
   `blender -b in.blend --python <skill>/scripts/<recipe>.py -- '{"object": "Rail", ..., "_save": "out.blend"}'`.
   The recipe prints `RESULT: {...}` and, with `_save`, writes the changed scene to a **new** file. Your original .blend is not overwritten unless you ask for it.

If `blender` is not on your PATH, tell Claude where it is (for example `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`).

On claude.ai and Claude Desktop without Claude Code, skills cannot start Blender. There the plugin only helps if a Blender tool that runs Python is connected, and that tool can read the skill's files.

## Examples

**1. Export for a game engine, and prove what is in the file**

> Export the objects Crate and Barrel from scene.blend to D:/game/props.glb for Godot. Check for problems first and tell me what ended up in the file.

Claude uses `blender-gltf-export`: it reports pre-flight issues (negative scale, missing UVs, procedural nodes glTF cannot store), exports only those two objects, then reads the GLB back and lists its mesh nodes and materials.

**2. Fix animation code that broke in Blender 5**

> My script loops over `obj.animation_data.action.fcurves` and fails in Blender 5. Make the Spinner object do one full turn over 48 frames at constant speed, then put it on an NLA track.

Claude uses `blender-keyframes`: keys through the slotted-action API, sets LINEAR interpolation, pushes the clip to NLA and samples three frames to show the rotation is linear.

**3. Bevel and repeat a rail**

> On the object Rail, bevel the edges (5 cm, 3 segments) and make 5 copies along X with a small gap. Tell me the final length.

Claude uses `blender-modifier-stack`: applies scale first, adds Bevel then Array, warns if the order is unusual, and reports the evaluated size.

**4. Model a part for 3D printing to exact millimetres**

> Make a 40 x 20 x 4 mm plate with a 6 mm through-hole in the centre, check that it is watertight, and save it as plate.blend.

Claude uses `blender-precise-modeling`: builds the plate and the hole at real-world scale, applies the boolean, and reports size, volume and non-manifold edges (0 means watertight) before saving to a new file.

**5. Check a model before it goes to the web**

> Before I export Tree as a GLB for a three.js viewer, tell me what in this file glTF can't carry and what I should fix first. Don't export yet.

Claude uses `blender-gltf-export` and runs only its pre-flight check (`preflight()`) on Tree and lists the problems (unapplied or negative scale, missing UVs, shader nodes glTF can't express, missing image files) before anything is written.

**6. Make a low-poly game prop**

> Make a low-poly wooden barrel for a mobile game, flat-coloured with a small palette, ready for Godot.

Claude uses `blender-lowpoly-asset`: blocks it out from an 8-sided cylinder, shades it by angle, puts the colours into one palette texture, sets the origin at the bottom centre, reports the triangle count and any loose or non-manifold geometry, then hands off to `blender-gltf-export`. Whether it looks right is still for you to judge; ask for a preview render.

## What the plugin reads, writes and sends

- **Reads**: the .blend file or open scene you point it at.
- **Writes**: only what the task asks for: a new .blend via `_save`, an exported .glb/.gltf, or a baked PNG texture. Paths come from your request.
- **Sends**: nothing. The skills and recipes make no network requests and collect no data. See [PRIVACY.md](PRIVACY.md).
- **Runs**: Blender, with the recipe scripts in `skills/*/scripts/`. You can read every script before use.

## Troubleshooting

- **`blender` not found**: give Claude the full path to `blender.exe` / `Blender.app/Contents/MacOS/Blender`, or add Blender to PATH.
- **`AttributeError: 'Action' object has no attribute 'fcurves'`**: that is old code meeting Blender 5. Ask Claude to use `blender-keyframes`.
- **The recipe can't open its file through a Blender tool**: the Blender process can't see the skill folder (for example, Blender runs on another machine or in a sandbox). Use the headless route instead.
- **Results look wrong in another Blender version**: please open an issue with the Blender version and the `RESULT:` line.

## Tests

The repository has a test for every recipe. Each runs in its own `blender -b --factory-startup`:

```
python tests/run_all.py --blender "<path to blender>"
```

## Support

Questions and bug reports: [GitHub Issues](https://github.com/abyo-software/bpy-recipes/issues). Email: contact@abyo.net.

## Related

The same skills, with extra routing for its own tools, also ship with Blender MCP Pro, a paid MCP server for Blender by the same author. This plugin does not need it and does not call it.

## License

MIT. See [LICENSE](LICENSE). Blender is a trademark of the Blender Foundation; this plugin is not made or endorsed by the Blender Foundation.
