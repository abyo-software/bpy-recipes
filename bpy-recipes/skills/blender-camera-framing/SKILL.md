---
name: blender-camera-framing
description: Place and aim a Blender camera so chosen objects fill the frame at a given lens and resolution, optionally tracking the subject, and prove every corner is in view.
---

# Camera framing

## Steps
```python
exec(open(r"${CLAUDE_SKILL_DIR}/scripts/camera_frame.py").read())
__result__ = run(camera="ShotCam", targets=["Statue"], lens=50,
                 direction=[0, -1, 0.25], margin=1.1, resolution=[1920, 1080])
```
`direction` points from the subject toward the camera (`[0,-1,0.25]` = front, slightly above). `run()` aims, dollies with `camera_fit_coords`, applies the margin, extends `clip_end` if needed, sets the scene camera and returns `inside`, the normalized x/y range and `fill`.

## Gotchas
- Cameras and lights look down their local **−Z** with +Y up: `direction.to_track_quat('-Z', 'Y')`.
- Use the **evaluated** bounding box (modifiers change size) in world space.
- Set resolution before fitting; portrait vs landscape changes the distance. `sensor_fit=AUTO` fits the longer side.
- Fill ratio: margin 1.1 leaves ~5% each side. Large margins make the subject tiny.
- `clip_end` too small cuts away a distant subject; `clip_start` too large clips close ones.
- A Track To constraint overrides the rotation you set; add it after framing.

## Verify
`world_to_camera_view(scene, cam, p)` for all 8 bbox corners: every x,y in 0..1 and z > 0.

## Where the code runs
- **A Blender tool that runs Python is connected** (an MCP tool such as `execute_python` / `execute_blender_code`): send the snippet above (if the tool returns printed output rather than `__result__`, `print()` the result). The path must be readable by the Blender process, so Blender and Claude Code must share a disk.
- **No such tool**: run Blender headless from the shell: `blender -b in.blend --python "${CLAUDE_SKILL_DIR}/scripts/camera_frame.py" -- '<the run() arguments as JSON>'`. The script prints `RESULT: {...}`. Add `"_save": "out.blend"` to the JSON to keep the changed scene. Ask the user where `blender` is if it is not on PATH.
- Never overwrite the user's .blend unless they asked; save to a new file.
