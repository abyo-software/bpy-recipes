"""Draw bpy-recipes/.claude-plugin/icon.png (1024 px): an isometric wireframe cube with a check mark.
No Blender logo or other trademark. Re-run to regenerate."""
import os
from PIL import Image, ImageDraw

S, K = 1024, 4                      # draw at 4x, then downsample for smooth edges
W = S * K
img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([0, 0, W - 1, W - 1], radius=int(W * 0.2), fill=(28, 33, 43, 255))

cx, cy, r = W * 0.46, W * 0.50, W * 0.27
def P(x, y, z):                     # isometric projection
    return (cx + (x - y) * r * 0.866, cy + (x + y) * r * 0.5 - z * r)
v = {k: P(*k) for k in [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]}
v = {k: (x, y - r * 0.5 + r * 0.5) for k, (x, y) in v.items()}
top = [v[(0, 0, 1)], v[(1, 0, 1)], v[(1, 1, 1)], v[(0, 1, 1)]]
left = [v[(0, 1, 0)], v[(1, 1, 0)], v[(1, 1, 1)], v[(0, 1, 1)]]
right = [v[(1, 0, 0)], v[(1, 1, 0)], v[(1, 1, 1)], v[(1, 0, 1)]]
d.polygon(top, fill=(240, 140, 50, 255))
d.polygon(left, fill=(200, 105, 35, 255))
d.polygon(right, fill=(160, 80, 25, 255))
lw = int(W * 0.012)
for face in (top, left, right):
    d.line(face + [face[0]], fill=(255, 230, 200, 255), width=lw, joint="curve")

# check mark badge, lower right
bx, by, br = W * 0.74, W * 0.74, W * 0.15
d.ellipse([bx - br, by - br, bx + br, by + br], fill=(60, 190, 110, 255), outline=(28, 33, 43, 255), width=int(W * 0.02))
d.line([(bx - br * 0.48, by + br * 0.02), (bx - br * 0.1, by + br * 0.4), (bx + br * 0.52, by - br * 0.38)],
       fill=(255, 255, 255, 255), width=int(W * 0.03), joint="curve")

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bpy-recipes", ".claude-plugin", "icon.png")
img.resize((S, S), Image.LANCZOS).save(out, optimize=True)
print(out, os.path.getsize(out))
