# Recipe test results

Blender 5.2.3 LTS, `-b --factory-startup`, run 2026-12-08 09:44.

| test | result | secs | notes |
|---|---|---|---|
| gltf_export | PASS | 0.8 | {"warnings": ["Crate: negative scale -> inverted normals in engines; apply scale", "Crate/CrateMat: nodes glTF cannot express ['ShaderNodeTexVoronoi'] -> bake them to textures"], "file": {"bytes": 442 |
| keyframes | PASS | 0.7 | {"run": {"object": "Spinner", "action": "Spin", "slot": "OBSpinner", "fcurves": [["rotation_euler", 2, 2]]}, "samples": [1.5708, 3.14159, 4.71239], "legacy_action_fcurves_exists": false, "nla": [{"tra |
| modifier_stack | PASS | 0.7 | {"run": {"object": "Rail", "added": ["Bevel", "Array"], "stack": [["Bevel", "BEVEL"], ["Array", "ARRAY"]], "warnings": [], "evaluated_dimensions": [10.8, 1.0, 1.0]}, "lint": ["'Subsurf' (SUBSURF) is a |
| cli_headless_modifier_stack | PASS | 0.7 | {"object": "Cube", "added": ["Bevel", "Array"], "stack": [["Bevel", "BEVEL"], ["Array", "ARRAY"]], "warnings": [], "evaluated_dimensions": [6.0, 2.0, 2.0]} |
