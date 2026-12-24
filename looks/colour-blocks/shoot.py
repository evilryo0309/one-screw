"""Draws the town in flat paint.

blender --background --factory-startup --python shoot.py -- <camera> <out.png> [scale] [x0,y0,x1,y1]
"""
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
bpy.ops.wm.read_factory_settings(use_empty=True)
import lens  # noqa: E402
import town  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1 :]
view = lens.CAMERAS[args[0]]
scale = float(args[2]) if len(args) > 2 else 1
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("none")
town.town(view)

right, up, back = (Vector(axis) for axis in lens.axes(view))
data = bpy.data.cameras.new("camera")
data.type = "ORTHO"
data.sensor_fit = "VERTICAL"
data.ortho_scale = view["screen"][1] / view["pixelsPerMetre"]
data.clip_end = 400
camera = bpy.data.objects.new("camera", data)
camera.matrix_world = Matrix.Translation(Vector(lens.middle(view)) + back * 100) @ Matrix((right, up, back)).transposed().to_4x4()
scene.collection.objects.link(camera)
scene.camera = camera

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
scene.cycles.samples = 64
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 0
scene.cycles.filter_width = 1.0
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = view["screen"]
scene.render.resolution_percentage = round(100 * scale)
if len(args) > 3:
    x0, y0, x1, y1 = (float(value) for value in args[3].split(","))
    w, h = view["screen"]
    scene.render.use_border = scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x0 / w, x1 / w
    scene.render.border_min_y, scene.render.border_max_y = 1 - y1 / h, 1 - y0 / h
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = str(Path(args[1]).resolve())
bpy.ops.render.render(write_still=True)
print("SHOT", scene.render.filepath)
