"""Photographs the living island.

blender --background --factory-startup --python shoot.py -- <phone|desktop> <out.png> [scale] [samples] [moment.json]
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
bpy.ops.wm.read_factory_settings(use_empty=True)
import air  # noqa: E402
import grade  # noqa: E402
import kit  # noqa: E402
import land  # noqa: E402
import light  # noqa: E402
import town  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1 :]
view_name, out = args[0], Path(args[1]).resolve()
scale = float(args[2]) if len(args) > 2 else 1
samples = int(args[3]) if len(args) > 3 else 96
moment = json.loads(Path(args[4] if len(args) > 4 else HERE / "moment.json").read_text("utf8"))
NOW = float(moment.get("at_seconds", 12.72))
start = time.time()
scene = bpy.context.scene

view = {**land.TOWN["views"][view_name], **json.loads((HERE / "views.json").read_text("utf8"))[view_name]}
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.location = view["at"]
camera.rotation_euler = (Vector(view["lookAt"]) - Vector(view["at"])).to_track_quat("-Z", "Y").to_euler()
camera.data.sensor_fit = "VERTICAL"
camera.data.angle = math.radians(view["fov"])
camera.data.clip_end = 900
scene.camera = camera
light.hour(scene, 1.25)

bpy.context.view_layer.update()
W, H = view["screen"]


def under(px, py, z):
    """The place at height z behind one point of the screen, and how many metres a pixel is there."""
    t = math.tan(math.radians(view["fov"]) / 2)
    ray = camera.matrix_world.to_3x3() @ Vector(((px / W * 2 - 1) * t * W / H, (1 - py / H * 2) * t, -1))
    eye = camera.matrix_world.translation
    k = (z - eye.z) / ray.z
    return eye + ray * k, 2 * t * k / H


sky = json.loads((HERE / "sky.json").read_text("utf8"))[view_name]
shades = [(*under(*c["px"], land.SEA)[0][:2], *c["wide"], c["dark"]) for c in sky["shadows"]]

p = town.P()
b = moment["boat"]
land.ground()
land.sea(wake=[(b["at"][0], b["at"][1] + 0.75, 0.10, 0.55)], shades=shades)
land.rocks()
land.grass()
rng = np.random.default_rng(31)
trees = [
    (-7.55, -2.75, 0.30, 0.34, 0.62, 0), (-7.15, -3.1, 0.24, 0.24, 0.62, 0), (-7.5, -0.15, 0.27, 0.28, 0.6, 0), (-7.0, 0.35, 0.31, 0.34, 0.6, 0),
    (-6.75, 0.75, 0.22, 0.20, 0.6, 0), (-7.35, 3.1, 0.27, 0.30, 0.62, 0), (-6.95, 3.42, 0.20, 0.20, 0.62, 0), (-8.6, 0.0, 0.20, 0.18, 0.6, 0),
    (-6.75, -2.6, 0.26, 0.26, 0.65, 0), (-6.45, -2.35, 0.18, 0.18, 0.65, 0), (3.45, -2.55, 0.17, 0.12, 0.8, 1), (3.55, -3.05, 0.14, 0.08, 0.8, 1),
    (3.75, 3.35, 0.20, 0.20, 0.7, 0), (4.85, 3.35, 0.18, 0.16, 0.7, 0), (-3.35, -0.10, 0.13, 0.06, 0.8, 1), (-6.65, -0.35, 0.20, 0.16, 0.75, 1),
    (-5.05, 3.35, 0.17, 0.12, 0.75, 1),
]
scrub = []
sx, sy = rng.uniform(-11.0, 6.2, 2600), rng.uniform(-3.7, 3.8, 2600)
sz, f = land.height_at(sx, sy)
e, _ = land.height_at(sx + 0.05, sy)
n, _ = land.height_at(sx, sy + 0.05)
good = (f["inland"] > 0.25) & (f["clear"] > 0.22) & (f["sand"] < 0.4) & (np.abs(sx - 1.3) > 1.2) & (land.wheat(sx, sy) < 0.1)
good &= (kit.fbm(sx * 1.4 + 90, sy * 1.4, 3, 66) > 0.53) & (np.hypot(e - sz, n - sz) / 0.05 < 1.1)
for x, y, z in list(zip(sx[good], sy[good], sz[good]))[:150]:
    scrub.append((x, y, z - 0.02, rng.uniform(0.05, 0.12), 0.0, 0.8, 2 if rng.random() < 0.45 else 1))
land.bushes([(x, y, land.height_at([x], [y])[0][0], r, up, flat, kind) for x, y, r, up, flat, kind in trees] + scrub)

town.ways(p)
town.quays(p)
town.bakery(p)
town.station(p)
town.boat_house(p)
town.light(p)
town.hotel(p)
town.tram(p, moment["tram"]["at"], moment["tram"]["faces"])
town.flour_cart(p, moment["flour"]["at"], moment["flour"]["faces"])
town.boat(p, b["at"], b["faces"], None)
hook = moment["crane"]["crate"]
town.crate(p, hook)
town.crane(p, moment["crane"]["faces"], hook, holding=abs(b["at"][1] - 2.1) < 0.01)
town.bridge(p, moment["bridge"])
town.mill(p, moment["mill"]["turned"])
town.signal(p, moment["signal"])
town.dial(p, NOW, light.SUN)
town.key(p)

air.people([(-2.35, -1.22), (-3.35, -1.24), (-2.72, -1.2), (0.25, 1.35), (0.2, 0.3), (5.05, -1.25), (5.45, -1.62), (2.75, 0.55), (-5.0, -1.45), (4.95, 1.0), (5.15, 1.12), (3.05, -1.75)])
air.sheep([(-7.55, -1.15), (-7.25, -0.7), (-7.65, -0.55), (-7.1, -1.35), (-7.9, -1.5), (-7.35, 1.55), (-7.0, 1.85), (3.15, 1.05), (3.0, 1.45), (-3.4, 3.3)])
air.gulls([
    (0.9, -4.6, 1.6, 200, 18, 0.8), (-0.4, -4.4, 2.1, 170, -12, 1.0), (7.4, 1.9, 1.5, 215, 20, 0.9), (8.0, 2.5, 1.9, 190, 8, 0.5), (6.9, 0.9, 1.2, 235, 14, 1.0), (7.5, -2.7, 1.2, 150, -18, 1.0),
    (-9.9, 2.0, 2.2, 240, 10, 0.8), (-10.6, 0.2, 2.6, 260, -8, 0.7), (-3.6, 4.6, 2.0, 100, 14, 1.0), (9.5, -3.3, 1.4, 120, 10, 0.9), (1.3, 4.9, 2.4, 80, -14, 0.8), (-9.0, -3.6, 1.8, 300, 14, 0.9),
])
air.cloud_shadows(light.SUN, shades)
for c in sky["clouds"]:
    where, metres = under(*c["px"], c["high"])
    air.sprite("cloud", f"{view_name}-{c['cloud']}.png", where, c["wide"] * metres, camera, 4.0, c.get("turn", 0.0), c.get("fade", 1.0))

for k, (along, wide, fade) in enumerate(((0.10, 0.45, 0.85), (0.42, 0.75, 0.65), (0.90, 1.20, 0.42))):
    air.sprite("smoke", f"{view_name}-wisp.png", (-5.97 + 0.8 * along, -1.42 - 0.5 * along, 1.92 + 0.42 * along), wide, camera, 4.0, 200 * k, fade)

light.fast(scene, samples)
scene.render.resolution_x, scene.render.resolution_y = round(W * scale), round(H * scale)
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.image_settings.color_depth = "32"
raw = out.with_suffix(".exr")
scene.render.filepath = str(raw)
built = time.time()
tris = sum(len(o.data.loops) - 2 * len(o.data.polygons) for o in scene.objects if o.type == "MESH")
bpy.ops.render.render(write_still=True)
print(f"SHOT built {built - start:.0f} s, rendered {time.time() - built:.0f} s, {tris} triangles, {len(scene.objects)} things")
grade.develop(raw, out, view, light.SUN, scale)
