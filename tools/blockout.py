"""Plain boxes at the places in town/layout.json, to judge the plan before any model is made.

blender --background --factory-startup --python tools/blockout.py -- <moment.json> <phone|desktop> <out.jpg>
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


def box(name, x, y, z, material, at=(0, 0, 0), faces=0.0, tilt=0.0):
    thing = mesh(name, [(a, b, c) for a in x for b in y for c in z], BOX, material)
    thing.location = at
    thing.rotation_euler = (0, -math.radians(tilt), math.radians(faces))
    return thing


def mid(size):
    return (-size / 2, size / 2)


def ribbon(name, points, offset, width, z, material):
    verts = []
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        d = (Vector(b[:2]) - Vector(a[:2])).normalized()
        n = Vector((-d.y, d.x))
        for side in (offset - width / 2, offset + width / 2):
            verts.append((p[0] + n.x * side, p[1] + n.y * side, z))
    count = len(points) - 1
    mesh(name, verts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(count)], material)


tray, canal = town["tray"], town["canal"]
deep = (tray["z"][0], 0)
box("west bank", (tray["x"][0], canal["x"][0]), tray["y"], deep, GRASS)
box("east bank", (canal["x"][1], tray["x"][1]), tray["y"], deep, GRASS)
box("water", canal["x"], tray["y"], (tray["z"][0], canal["water"]), WATER)
box("table", (-60, 60), (-60, 60), (-1.1, tray["z"][0]), WOOD)
key = town["key"]
box("key", (0, key["size"][0]), mid(key["size"][1]), mid(key["size"][2]), YELLOW, key["at"], key["faces"])
for level, (name, track) in enumerate(town["tracks"].items()):
    ribbon(name + " bed", track["points"], 0, 0.9, 0.01 + level * 0.005, CREAM)
    for side in (-0.3, 0.3):
        ribbon(name + " rail", track["points"], side, 0.08, 0.05, STEEL)
for b in town["buildings"]:
    l, w, h = b["size"]
    box(b["id"], mid(l), mid(w), (0, h), CREAM, b["at"], b["faces"])
    box(b["id"] + " roof", mid(l * 1.15), mid(w * 1.15), (h, h + 0.2), ROOF, b["at"], b["faces"])

for name, material in (("tram", RED), ("flour", YELLOW), ("boat", BLUE)):
    l, w, h = town["movers"][name]["size"]
    stands = moment[name]
    box(name, mid(l), mid(w), (0, h * 0.6), material, stands["at"], stands["faces"])
    box(name + " top", mid(l * 0.7), mid(w * 0.8), (h * 0.6, h), WHITE, stands["at"], stands["faces"])

bridge = town["bridge"]
span = bridge["deck"]["x"][1] - bridge["deck"]["x"][0]
wide = bridge["deck"]["y"][1] - bridge["deck"]["y"][0]
box("leaf", (0, span), mid(wide), (-0.06, 0.03), IRON, bridge["hinge"], 0, moment["bridge"])
fx, fy, fz = bridge["frame"]
for side in (-1, 1):
    box("post", mid(fx), (side * fy / 2 - 0.07, side * fy / 2 + 0.07), (0, fz), IRON, bridge["hinge"])
box("beam", mid(fx * 0.9), mid(fy), (fz - 0.16, fz - 0.01), IRON, bridge["hinge"])

crane = town["crane"]
box("crane mast", mid(crane["base"] * 0.5), mid(crane["base"] * 0.5), (0, crane["height"]), GREEN, crane["at"])
box("crane cab", mid(crane["base"]), mid(crane["base"]), (0, 0.8), GREEN, crane["at"])
arm = math.dist(crane["swing"]["points"][0][:2], crane["at"][:2])
top = crane["height"]
box("crane arm", (-0.6, arm + 0.1), mid(0.2), (top - 0.19, top + 0.01), GREEN, crane["at"], moment["crane"]["faces"])
crate = moment["crane"]["crate"]
cl, cw, ch = crane["crate"]["size"]
box("crate", mid(cl), mid(cw), (0, ch), WOOD, crate, moment["crane"]["faces"])
if crate[2] > crane["crate"]["landsAt"]:
    box("rope", mid(0.04), mid(0.04), (ch, top - 0.2 - crate[2]), STEEL, crate)

mill = town["mill"]
box("mill", mid(mill["base"]), mid(mill["base"]), (0, mill["height"]), WHITE, mill["at"], mill["faces"])
box("mill cap", mid(1.1), mid(1.1), (mill["height"], mill["height"] + 0.5), ROOF, mill["at"], mill["faces"])
for quarter in range(4):
    sail = box("sail", mid(0.05), (0.15, mill["sails"]), (0, 0.35), RED, mill["hub"])
    sail.rotation_euler = (math.radians(moment["mill"]["turned"] + 90 * quarter), 0, math.radians(mill["faces"]))

signal = town["signal"]
box("signal post", mid(0.16), mid(0.16), (0, signal["height"]), WHITE, signal["at"], signal["faces"])
arm_at = (signal["at"][0], signal["at"][1], signal["height"] - 0.35)
box("signal arm", (0, signal["arm"]), mid(0.06), mid(0.25), RED, arm_at, signal["faces"], moment["signal"])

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
