"""Draws one picture of the harbour town at night, after rain.

node looks/night-lanterns/print-places.ts "the second lift" 12.72 > looks/night-lanterns/moment.json
blender --background --factory-startup --python looks/night-lanterns/build.py -- <phone|desktop> <moment.json> <out.png> [scale] [samples] [x0,y0,x1,y1 | half.png] [raster]
"""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import harbour  # noqa: E402
from develop import develop  # noqa: E402
from kit import bead, card, face_camera, halo, light  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1 :]
raster = args[-1] == "raster"
args = args[: len(args) - raster]
view_name, moment_file, out = args[:3]
scale = float(args[3]) if len(args) > 3 else 1
samples = int(args[4]) if len(args) > 4 else 96
crop = [float(v) for v in args[5].split(",")] if len(args) > 5 and "," in args[5] else None
half = args[5] if len(args) > 5 and not crop else None

moment = json.loads(Path(moment_file).read_text("utf8"))
view = {**harbour.town["views"][view_name], **json.loads((HERE / "views.json").read_text("utf8"))[view_name]}
EYE = Vector(view["at"])
scene = bpy.context.scene
random.seed(11)
harbour.places.update(moment["places"])
harbour.clock.update(now=moment["seconds"], crash=moment.get("crashSeconds"))
harbour.FOG_FROM = EYE.length + 1.5


def accident(x, y):
    """The first spark, small enough to see both things that touched, and a ring of light on the stones round them."""
    at = Vector((x, y, 0.62))
    for turn, long in ((0.35, 0.9), (0.35 + math.pi / 2, 0.62)):
        card("streak", at, EYE, long, 0.4, (1.0, 0.70, 0.34), 40, "streak", turn, 2.7)
    halo(tuple(at), 0.34, (1.0, 0.56, 0.18), 3.0)
    light(tuple(at + Vector((0.0, 0.0, 0.25))), (1.0, 0.70, 0.36), 40, 0.06).visible_glossy = False
    rng = random.Random(3)
    for _ in range(30):
        way = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.0, 1.0))).normalized() * rng.uniform(0.35, 1.0)
        bead(tuple(at + way), rng.uniform(0.008, 0.017), (1.0, 0.55, 0.16), 26)


harbour.sky()
harbour.sea()
harbour.standing()
harbour.before_arrival(moment["served"])
harbour.moving()
harbour.far_shore(2.9 if view_name == "phone" else 0)
if view_name == "phone":
    harbour.clock_house((10.2, 0.62), 92, 1.2, 62)
    harbour.screw((10.6, -1.75, harbour.SEA), EYE, 1.15)
else:
    harbour.clock_house((7.25, -1.35), 7)
    harbour.screw((7.20, -3.45, harbour.SEA), EYE)
if "crash" in moment:
    accident(*moment["crash"]["at"])

camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.location = EYE
camera.rotation_euler = (Vector(view["lookAt"]) - EYE).to_track_quat("-Z", "Y").to_euler()
camera.data.sensor_fit = "VERTICAL"
camera.data.angle = math.radians(view["fov"])
camera.data.clip_end = 300
scene.camera = camera
face_camera(EYE)

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
scene.cycles.device = "GPU"
scene.cycles.samples = samples
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
scene.cycles.use_light_tree = True
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 3
scene.cycles.transparent_max_bounces = 48
scene.cycles.sample_clamp_indirect = 3
if raster:
    # no traced light: about what a page gets before it adds its own mirror pass
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_raytracing = False
W, H = view["screen"]
r = scene.render
r.resolution_x, r.resolution_y = round(W * scale), round(H * scale)
r.image_settings.file_format = "OPEN_EXR"
r.image_settings.color_depth = "16"
if crop:
    x0, y0, x1, y1 = crop
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = x0 / W, x1 / W
    r.border_min_y, r.border_max_y = 1 - y1 / H, 1 - y0 / H
light_file = str(HERE / "work" / f"{Path(out).stem}.exr")
r.filepath = light_file
bpy.ops.render.render(write_still=True)
corner = (round(crop[0] * scale), round((H - crop[3]) * scale)) if crop else (0, 0)
develop(light_file, str(Path(out).resolve()), (r.resolution_x, r.resolution_y), corner, str(Path(half).resolve()) if half else None)
print("SHOT", out, len(bpy.data.objects), "objects", len(bpy.data.lights), "lights")
