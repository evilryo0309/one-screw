"""Plain boxes at the places in town/layout.json, to judge the plan before any model is made.
The moment comes from tools/print-moment.ts.

blender --background --factory-startup --python tools/blockout.py -- <moment.json> <phone|sideways|desktop> <out.jpg>
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

moment_file, view_name, out = sys.argv[sys.argv.index("--") + 1 :]
town = json.loads((Path(__file__).parent.parent / "town" / "layout.json").read_text("utf8"))
moment = json.loads(Path(moment_file).read_text("utf8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
paints = {}


def paint(name, rgb):
    if name not in paints:
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*rgb, 1)
        shader.inputs["Roughness"].default_value = 0.5
        paints[name] = material
    return paints[name]


CREAM = paint("cream", (0.8, 0.72, 0.55))
RED = paint("red", (0.6, 0.04, 0.03))
IRON = paint("iron", (0.1, 0.22, 0.24))
BLUE = paint("blue", (0.05, 0.2, 0.5))
YELLOW = paint("yellow", (0.85, 0.5, 0.05))
GREEN = paint("green", (0.12, 0.3, 0.12))
GRASS = paint("grass", (0.35, 0.45, 0.2))
WATER = paint("water", (0.08, 0.35, 0.45))
STEEL = paint("steel", (0.25, 0.25, 0.27))
WHITE = paint("white", (0.85, 0.85, 0.85))
ROOF = paint("roof", (0.45, 0.15, 0.08))
WOOD = paint("wood", (0.3, 0.17, 0.09))


def mesh(name, verts, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(material)
    thing = bpy.data.objects.new(name, data)
    scene.collection.objects.link(thing)
    return thing


BOX = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(name, x, y, z, material, at=(0, 0, 0), faces=0.0, lift=0.0, roll=0.0):
    thing = mesh(name, [(a, b, c) for a in x for b in y for c in z], BOX, material)
    thing.location = at
    thing.rotation_euler = (math.radians(roll), -math.radians(lift), math.radians(faces))
    return thing


def ribbon(name, points, offset, width, z, material):
    verts = []
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        d = (Vector(b[:2]) - Vector(a[:2])).normalized()
        n = Vector((-d.y, d.x))
        for side in (offset - width / 2, offset + width / 2):
            # a hair higher at each step, because the ring crosses its own start
            verts.append((p[0] + n.x * side, p[1] + n.y * side, z + i * 2e-5))
    count = len(points) - 1
    mesh(name, verts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(count)], material)


tray, canal = town["tray"], town["canal"]
deep = (tray["z"][0], 0)
box("west bank", (tray["x"][0], canal["x"][0]), tray["y"], deep, GRASS)
box("east bank", (canal["x"][1], tray["x"][1]), tray["y"], deep, GRASS)
box("water", canal["x"], tray["y"], (tray["z"][0], canal["water"]), WATER)
box("table", (-60, 60), (-60, 60), (-1.1, tray["z"][0]), WOOD)
for level, (name, track) in enumerate(town["tracks"].items()):
    ribbon(name + " bed", track["points"], 0, 0.9, 0.01 + level * 0.005, CREAM)
    for side in (-0.3, 0.3):
        ribbon(name + " rail", track["points"], side, 0.08, 0.05, STEEL)
PAINTS = {
    "tram": RED, "flour": YELLOW, "boat": BLUE, "leaf": IRON, "post": IRON, "beam": IRON,
    "mast": GREEN, "cab": GREEN, "jib": GREEN, "crate": WOOD, "rope": STEEL,
    "tower": WHITE, "cap": ROOF, "sail": RED, "signal post": WHITE, "arm": RED, "key": YELLOW,
}


def paint_of(piece):
    if piece in PAINTS:
        return PAINTS[piece]
    if piece.endswith(" top"):
        return WHITE
    return ROOF if piece.endswith(" roof") else CREAM


# The same boxes that town/judge-view.ts measures.
for b in moment["boxes"]:
    box(b["piece"], b["x"], b["y"], b["z"], paint_of(b["piece"]), b["at"], b["faces"], b["lift"], b["roll"])

view = town["views"][view_name]
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.location = view["at"]
camera.rotation_euler = (Vector(view["lookAt"]) - Vector(view["at"])).to_track_quat("-Z", "Y").to_euler()
camera.data.sensor_fit = "VERTICAL"
camera.data.angle = math.radians(view["fov"])
camera.data.clip_end = 300
scene.camera = camera
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4
sun.data.angle = math.radians(3)
sun.rotation_euler = (math.radians(38), math.radians(22), math.radians(0))
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("sky")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1)

scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = view["screen"]
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 88
scene.render.filepath = str(Path(out).resolve())
bpy.ops.render.render(write_still=True)
