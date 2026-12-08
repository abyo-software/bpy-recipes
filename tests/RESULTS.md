# Recipe test results

Blender 5.2.3 LTS, `-b --factory-startup`, run 2026-12-08 13:18.

| test | result | secs | notes |
|---|---|---|---|
| armature_skinning | PASS | 0.7 | {"run": {"armature": "Rig", "bones": ["upper", "lower", "hand"], "bind": "nearest", "ik": "IK"}, "ik_tip": [1.5, -0.0, 3.0], "deformed_max_x": 2.068} |
| camera_light | PASS | 0.6 | {"camera": {"camera": "ShotCam", "location": [0.0, -8.314, 3.551], "lens": 50.0, "inside": true, "x_range": [0.41, 0.59], "y_range": [0.047, 0.956], "fill": 0.909}, "wide": {"camera": "Cam2", "locatio |
| curve_array | PASS | 0.6 | {"run": {"object": "Link", "stack": [["CurveArray", "ARRAY"], ["FollowCurve", "CURVE"]], "curve_length": 10.2386, "copies": 19, "evaluated_dimensions": [10.0555, 1.0862, 0.2]}} |
| gltf_export | PASS | 0.8 | {"warnings": ["Crate: negative scale -> inverted normals in engines; apply scale", "Crate/CrateMat: nodes glTF cannot express ['ShaderNodeTexVoronoi'] -> bake them to textures"], "file": {"bytes": 442 |
| gn_scatter | PASS | 0.7 | {"poisson": {"object": "Ground", "modifier": "Scatter", "node_group": "Scatter_Ground", "method": "POISSON", "instances": 212}, "sphere": {"object": "Hill", "modifier": "Scatter", "node_group": "Scatt |
| keyframes | PASS | 0.7 | {"run": {"object": "Spinner", "action": "Spin", "slot": "OBSpinner", "fcurves": [["rotation_euler", 2, 2]]}, "samples": [1.5708, 3.14159, 4.71239], "legacy_action_fcurves_exists": false, "nla": [{"tra |
| lowpoly_asset | PASS | 0.9 | {"barrel": {"tris": 28, "faces": 10, "dimensions": [0.6, 0.6, 0.9], "non_manifold_edges": 0}, "shade_attr": {"object": "Barrel", "shading": "angle", "via": "sharp_edge", "sharp_edges": 16}, "shade_mod |
| modifier_stack | PASS | 0.6 | {"run": {"object": "Rail", "added": ["Bevel", "Array"], "stack": [["Bevel", "BEVEL"], ["Array", "ARRAY"]], "warnings": [], "evaluated_dimensions": [10.8, 1.0, 1.0]}, "lint": ["'Subsurf' (SUBSURF) is a |
| precise_modeling | PASS | 0.7 | {"report": {"name": "Plate", "size_mm": [40.0, 20.0, 4.0], "center_mm": [0.0, 0.0, 0.0], "volume_mm3": 3087.085, "area_mm2": 2098.91, "non_manifold_edges": 0, "watertight": true, "verts": 136, "faces" |
| rig_doctor | PASS | 0.6 | {"before_kinds": ["constraint_no_target", "ik_chain_zero", "mesh_without_armature_modifier", "non_standard_side_names"], "actions": {"renamed": {"arm_Left": "arm.L", "hand_Left": "hand.L", "arm_Right" |
| shader_nodes | PASS | 0.7 | {"links": [["Principled BSDF", "BSDF", "Material Output", "Surface"], ["Noise", "Factor", "Range", "Value"], ["Range", "Result", "Principled BSDF", "Roughness"]], "bad_socket_error": "\"socket 'Rough' |
| uv_bake | PASS | 0.7 | {"run": {"object": "Rock", "type": "AO", "image": "Rock_AO", "saved": "<repo>\\tests\\_out\\rock_ao.png", "uv": {"uv": "UVMap", "in_0_1": true, "uv_area": 0.2863, "zero_area_faces": 0, "faces": 320},  |
| cli_headless_modifier_stack | PASS | 0.6 | {"object": "Cube", "added": ["Bevel", "Array"], "stack": [["Bevel", "BEVEL"], ["Array", "ARRAY"]], "warnings": [], "evaluated_dimensions": [6.0, 2.0, 2.0]} |
