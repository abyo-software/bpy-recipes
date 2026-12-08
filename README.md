# bpy-recipes

A free Claude plugin with 12 Agent Skills for Blender. Each skill runs a tested bpy recipe that checks its own result. The plugin is in [`bpy-recipes/`](bpy-recipes/); its [README](bpy-recipes/README.md) has install steps, examples and troubleshooting.

```
/plugin marketplace add abyo-software/bpy-recipes
/plugin install bpy-recipes@bpy-recipes
```

- `bpy-recipes/` — the plugin (`.claude-plugin/plugin.json`, `skills/`, README, LICENSE, PRIVACY).
- `tests/` — one Blender test per recipe: `python tests/run_all.py --blender "<path to blender>"`.

License: MIT.
