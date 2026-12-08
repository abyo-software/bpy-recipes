---
name: blender-lowpoly-asset
description: Model a clean low-poly or stylized game asset in Blender: low-segment blockout, flat or Smooth by Angle shading, decimate, palette texture or vertex colours, pivot and scale, polycount and topology report.
---

# Low-poly game asset

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/lowpoly_asset.py").read())
block("Barrel", "cylinder", size=(0.6, 0.6, 0.9), segments=8)    # metres, in mesh data, base on origin
shade("Barrel", "angle", angle=40)        # or "flat"; use_modifier=True adds the Smooth by Angle modifier
palette_from_materials(["Barrel"], mode="TEXTURE")              # or "VERTEX"; one material per asset
set_pivot("Barrel", "BOTTOM_CENTER")      # bakes rotation + scale; CENTER, MIN_CORNER (modular kits)
__result__ = report(["Barrel"], kind="prop")                    # tris, topology, budget warnings
```
Also `decimate(obj, "PLANAR" | "COLLAPSE" | "UNSUBDIV", ...)` (tris before/after, new non-manifold edges) and `triangulate(obj)`. Artist workflow: block out with one temporary material per colour, then `palette_from_materials` turns them into one palette material (one draw call), shared across a whole kit if you pass all its objects.

## Polycount (rough conventions)
- Engines count triangles: a quad is 2, an n-gon n−2. Budgets are per project and per frame, shared by everything on screen. Meta's internal ranges for a whole Quest frame, for example, are 750k–1M triangles on Quest 2 and 1.3–1.8M on Quest 3 ([Meta: Unity performance](https://developers.meta.com/horizon/documentation/unity/unity-perf/)).
- Per asset there is no standard. Rules of thumb for stylized low-poly: a small prop is hundreds of triangles, an environment piece hundreds to a couple of thousand, a playable character low thousands. `report()` warns above 1,000 / 2,000 / 5,000 (`BUDGETS`) as a "look again" mark; the project's budget wins.
- Spend triangles on the silhouette. Flat interior detail can go into the palette instead.

## Gotchas
- Cylinders 6–12 sides, spheres about 8×4 to 12×6. Put size in the mesh (`block()` does) so scale stays 1.
- Blender 4.1+ removed `mesh.use_auto_smooth`. Use `mesh.set_sharp_from_angle()` (writes `sharp_edge`, exports as is) or the "Smooth by Angle" Geometry Nodes modifier (Essentials asset, exported only when modifiers are applied, as `blender-gltf-export` does). In 5.2 its Angle is set through `mod.properties.inputs.<id>.value`. The recipe handles 4.0 to 5.x.
- Flat shading splits every vertex per face in the engine. Smooth by angle keeps curved parts smooth and splits only hard edges.
- Decimate COLLAPSE triangulates, smears colour and UV borders and can break the silhouette; it suits organic shapes. PLANAR merges near-coplanar faces into n-gons; keep `delimit` MATERIAL/UV/SEAM so colour regions survive. UNSUBDIV only works on grid (subdivided) topology. Compare `tris_before/after` and look at the result.
- Keep quads in the .blend (edge loops stay editable). glTF stores triangles, so the exporter triangulates anyway. Add Triangulate last only to control diagonals (concave quads, deforming joints).
- Palette texture: Closest interpolation (exports as a NEAREST sampler), UVs well inside each cell (the recipe uses the middle half), image packed or saved, colours stored sRGB.
- Vertex colours: CORNER domain for hard per-face colour. The material must read them with a Color Attribute node, or glTF's default `export_vertex_color="MATERIAL"` drops them. `blender-gltf-export` then says "no UV map"; that is fine for a vertex-colour-only asset.
- 1 Blender unit = 1 m = 1 unit in glTF, Unity and Godot. Origin at bottom centre for props and characters, at a grid corner for modular pieces. Face the front to −Y; the glTF exporter turns it into +Z, glTF's forward.

## Verify
`report()`: `non_manifold_edges` (includes open borders; compare with `boundary_edges` for open shapes), `loose_edges`, `loose_verts`, `zero_area_faces` all 0; scale 1, `rotation_applied`, `pivot_at_bottom`; one material; `total_tris` under budget. Then export and read back with `blender-gltf-export`.
Whether it looks good still needs a person: render a preview (`blender-camera-framing`, `blender-three-point-light`) and show it to the user.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/lowpoly_asset.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
