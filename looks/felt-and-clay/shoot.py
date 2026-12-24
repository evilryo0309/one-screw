"""Photographs the set.

blender --background --factory-startup --python shoot.py -- <phone|desktop> <out.png> [scale] [samples] [moment.json] [x0,y0,x1,y1]

Test Exclusion: a throwaway sketch in Blender. Its proof is the picture it makes.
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
sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
import town  # noqa: E402
import stage  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1 :]
view_name, out = args[0], args[1]
scale = float(args[2]) if len(args) > 2 else 1
samples = int(args[3]) if len(args) > 3 else 64
moment = json.loads(Path(args[4] if len(args) > 4 and args[4] != "-" else HERE / "moment.json").read_text("utf8"))
began = time.time()
scene = bpy.context.scene

view = {**town.TOWN["views"][view_name], **json.loads((HERE / "views.json").read_text("utf8"))[view_name]}
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.location = view["at"]
camera.rotation_euler = (Vector(view["lookAt"]) - Vector(view["at"])).to_track_quat("-Z", "Y").to_euler()
camera.data.sensor_fit = "VERTICAL"
camera.data.angle = math.radians(view["fov"])
camera.data.clip_end = 400
camera.data.dof.use_dof = True
camera.data.dof.focus_distance = (Vector(view["lookAt"]) - Vector(view["at"])).length * 0.97
camera.data.dof.aperture_fstop = 0.35
scene.camera = camera
bpy.context.view_layer.update()

town.town(moment)
stage.stage(view_name, view, camera)

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
scene.cycles.device = "GPU"
scene.cycles.samples = samples
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.015
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 2
scene.cycles.sample_clamp_indirect = 4
scene.render.resolution_x, scene.render.resolution_y = view["screen"]
scene.render.resolution_percentage = round(scale * 100)
if len(args) > 5:
    x0, y0, x1, y1 = map(float, args[5].split(","))
    w, h = view["screen"]
    r = scene.render
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / w, x1 / w, 1 - y1 / h, 1 - y0 / h
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = stage.EXPOSURE
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(Path(out).resolve())
built = time.time()
bpy.ops.render.render(write_still=True)
corners = sum(len(o.data.polygons) * 2 for o in scene.objects if o.type == "MESH")
hairs = sum(len(o.data.curves) for o in scene.objects if o.type == "CURVES")
print(f"SHOT {out} built {built - began:.0f} s, drawn {time.time() - built:.0f} s, {corners} triangles, {hairs} fibres")
