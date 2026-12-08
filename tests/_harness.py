"""Shared helpers for the recipe tests. Runs inside Blender (blender -b --factory-startup --python test_x.py).

load() executes a recipe the same way Blender MCP Pro's execute_python does:
exec(code, namespace) with a fresh dict namespace (so __name__ != "__main__").
"""
import json
import os
import sys
import traceback

import bpy

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "bpy-recipes", "skills")
OUT = os.path.join(REPO, "tests", "_out")
os.makedirs(OUT, exist_ok=True)

_reasons, _measured = [], {}


def load(skill, script):
    path = os.path.join(ROOT, skill, "scripts", script)
    ns = {"bpy": bpy, "__builtins__": __builtins__}
    with open(path, encoding="utf-8") as f:
        exec(compile(f.read(), path, "exec"), ns)
    return ns


def empty_scene():
    bpy.ops.wm.read_homefile(use_empty=True)


def need(cond, msg):
    if not cond:
        _reasons.append(msg)
    return bool(cond)


def near(a, b, tol):
    return a is not None and abs(a - b) <= tol


def measure(key, value):
    _measured[key] = value


def main(fn):
    name = os.path.splitext(os.path.basename(sys.argv[sys.argv.index("--python") + 1]))[0] if "--python" in sys.argv else "test"
    try:
        fn()
    except Exception:
        _reasons.append("EXCEPTION: " + traceback.format_exc(limit=6))
    print("TEST_RESULT:", json.dumps({"test": name, "pass": not _reasons, "reasons": _reasons,
                                      "measured": _measured, "blender": bpy.app.version_string}, default=str))
    sys.stdout.flush()
