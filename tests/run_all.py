"""Run every recipe test in its own factory-startup Blender and write tests/RESULTS.md.

    python tests/run_all.py [--blender PATH]   (default: $BLENDER, then blender on PATH) [--only gn_scatter,keyframes]

Each Blender is started with -b --factory-startup (user prefs/addons untouched) and exits
by itself when the script ends; a test that hangs is killed after --timeout seconds.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(HERE), "bpy-recipes", "skills")
DEFAULT_BLENDER = os.environ.get("BLENDER") or shutil.which("blender") or r"D:\Program Files\Blender Foundation\Blender 5.2\blender.exe"


def run_one(blender, script, timeout, extra_args=()):
    t0 = time.time()
    cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", script, *extra_args]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        out = p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or "") if isinstance(e.stdout, str) else ""
        return {"pass": False, "reasons": [f"timeout after {timeout}s (process killed)"], "secs": timeout}, out
    line = next((l for l in out.splitlines() if l.startswith("TEST_RESULT:") or l.startswith("RESULT:")), None)
    if line is None:
        return {"pass": False, "reasons": ["no result line", out[-1500:]], "secs": round(time.time() - t0, 1)}, out
    if line.startswith("RESULT:"):
        return {"pass": True, "reasons": [], "measured": json.loads(line[7:]), "secs": round(time.time() - t0, 1)}, out
    res = json.loads(line[len("TEST_RESULT:"):])
    res["secs"] = round(time.time() - t0, 1)
    return res, out


def cli_smoke(blender, timeout):
    """The headless path a user without an MCP server would take: blender -b --python recipe.py -- '<json>'.
    Factory startup has a 2 m Cube; Bevel then Array (3 copies, offset 1.0) must evaluate to 6 m in X."""
    script = os.path.join(ROOT, "blender-modifier-stack", "scripts", "modifier_stack.py")
    args = {"object": "Cube", "stack": [
        {"type": "BEVEL", "params": {"width": 0.05, "segments": 2, "limit_method": "ANGLE"}},
        {"type": "ARRAY", "params": {"count": 3, "relative_offset_displace": [1.0, 0, 0]}}]}
    res, out = run_one(blender, script, timeout, ["--", json.dumps(args)])
    if res.get("pass"):
        rep = res["measured"]
        dims = rep["evaluated_dimensions"]
        ok = abs(dims[0] - 6.0) < 1e-3 and abs(dims[1] - 2.0) < 1e-3 and not rep["warnings"]
        res = {"pass": ok, "reasons": [] if ok else [f"unexpected report {rep}"], "measured": rep, "secs": res["secs"]}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", default=DEFAULT_BLENDER)
    ap.add_argument("--only", default="")
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args()
    os.makedirs(os.path.join(HERE, "_out"), exist_ok=True)
    tests = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    if a.only:
        keep = {f"test_{x}.py" for x in a.only.split(",")}
        tests = [t for t in tests if os.path.basename(t) in keep]
    rows = []
    for t in tests:
        name = os.path.basename(t)[5:-3]
        res, out = run_one(a.blender, t, a.timeout)
        with open(os.path.join(HERE, "_out", f"{name}.log"), "w", encoding="utf-8") as f:
            f.write(out)
        rows.append((name, res))
        print(f"{'PASS' if res['pass'] else 'FAIL'}  {name}  ({res.get('secs')}s)  {'; '.join(res['reasons'])[:300]}")
    if not a.only:
        res = cli_smoke(a.blender, a.timeout)
        rows.append(("cli_headless_modifier_stack", res))
        print(f"{'PASS' if res['pass'] else 'FAIL'}  cli_headless_modifier_stack  {'; '.join(res['reasons'])[:300]}")
        ver = next((r.get("blender") for _, r in rows if r.get("blender")), "?")
        with open(os.path.join(HERE, "RESULTS.md"), "w", encoding="utf-8") as f:
            f.write(f"# Recipe test results\n\nBlender {ver}, `-b --factory-startup`, run {time.strftime('%Y-%m-%d %H:%M')}.\n\n")
            f.write("| test | result | secs | notes |\n|---|---|---|---|\n")
            for n, r in rows:
                note = "; ".join(r["reasons"])[:200].replace("|", "/").replace("\n", " ") or json.dumps(r.get("measured", {}), default=str).replace(json.dumps(os.path.dirname(HERE))[1:-1], "<repo>")[:200].replace("|", "/")
                f.write(f"| {n} | {'PASS' if r['pass'] else 'FAIL'} | {r.get('secs', '')} | {note} |\n")
        with open(os.path.join(HERE, "_out", "results.json"), "w", encoding="utf-8") as f:
            json.dump(dict(rows), f, indent=1, default=str)
    print(f"\n{sum(r['pass'] for _, r in rows)}/{len(rows)} passed")


if __name__ == "__main__":
    main()
