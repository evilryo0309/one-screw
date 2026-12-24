"""Bakes one group of the town to flat pictures, and writes its meshes.

blender --background --factory-startup --python bake.py -- <ground|fixed|moving|table>

Writes to models/out: <group>.glb with one UV set, and <group>-colour, -metal, -normal and -light PNGs. The table
has only its light, and with it come the wood it is made of and the room round it.
"""
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
bpy.ops.wm.read_factory_settings(use_empty=True)
import room  # noqa: E402
import tin  # noqa: E402
import town  # noqa: E402
import wood  # noqa: E402

GROUP = sys.argv[sys.argv.index("--") + 1]
OUT = HERE / "out"
LIGHT = json.loads((HERE / "light.json").read_text("utf8"))
TRAY = town.TOWN["tray"]
SIZE = {"ground": (2560, 1480), "fixed": (2048, 2048), "moving": (2048, 2048), "table": (1024, 1024)}[GROUP]
LIGHT_SIZE = {"ground": (1280, 740), "fixed": (1024, 1024), "moving": (1024, 1024), "table": (1024, 1024)}[GROUP]
# what a part stands on or hangs over while its corners are shaded
LIFT = {"leaf": 2, "hook": 2, "rod": 2, "sails": 3, "arm": 2, "hand": 0.4, "mark": 0.4}
# how bright the sunlit ground looks from a moving part
SUNNY = (1.25, 1.2, 1.0)
scene = bpy.context.scene
began = time.time()


def say(*words):
    print(f"[{GROUP} {time.time() - began:5.1f}s]", *words, flush=True)


# ------------------------------------------------------------------ the room
def world(average=False):
    """average=True spreads the room evenly round the compass, for parts that turn."""
    made = bpy.data.worlds.new("room")
    scene.world = made
    made.use_nodes = True
    nt = made.node_tree
    sky = bpy.data.images.new("room", room.W, room.H, float_buffer=True)
    sky.colorspace_settings.name = "Non-Color"
    pixels = np.ones((room.H, room.W, 4), np.float32)
    seen = room.picture()
    pixels[..., :3] = seen.mean(axis=1, keepdims=True) if average else seen
    sky.pixels.foreach_set(pixels.ravel())
    node = nt.nodes.new("ShaderNodeTexEnvironment")
    node.image = sky
    nt.links.new(node.outputs[0], nt.nodes["Background"].inputs[0])
    return nt.nodes["Background"].inputs[1]


def sun():
    s = LIGHT["sun"]
    a, e = math.radians(s["azimuth"]), math.radians(s["elevation"])
    toward = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    data = bpy.data.lights.new("sun", "SUN")
    data.energy, data.angle, data.color = s["strength"], math.radians(1.5), s["colour"]
    made = bpy.data.objects.new("sun", data)
    made.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(made)
    return made


def plain(name, z, half, grey):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*grey, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    data = bpy.data.meshes.new(name)
    data.from_pydata([(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)], [], [(0, 1, 2, 3)])
    data.materials.append(mat)
    made = bpy.data.objects.new(name, data)
    scene.collection.objects.link(made)
    return made


# ------------------------------------------------------------------ meshes
def meshes_under(root):
    found = [root] if root.type == "MESH" else []
    return found + [m for child in root.children for m in meshes_under(child)]


def mark(objects, part):
    """Remember on every face which part it belongs to and how finely it is drawn."""
    for made in objects:
        data = made.data
        for name, kind, value in (("part", "INT", part), ("dense", "FLOAT", made.get("dense", 1.0))):
            data.attributes.new(name, kind, "FACE").data.foreach_set("value", [value] * len(data.polygons))
        strip = "atlas" in data.uv_layers
        data.attributes.new("strip", "INT", "FACE").data.foreach_set("value", [int(strip)] * len(data.polygons))
        for name in ("print", "atlas"):
            if name not in data.uv_layers:
                data.uv_layers.new(name=name)


def join(objects, name):
    bpy.context.view_layer.update()
    base = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    scene.collection.objects.link(base)
    for data in {o.data for o in objects if o.data.users > 1}:
        for o in [o for o in objects if o.data is data]:
            o.data = data.copy()
    bpy.ops.object.select_all(action="DESELECT")
    for o in (*objects, base):
        o.select_set(True)
    bpy.context.view_layer.objects.active = base
    with bpy.context.temp_override(active_object=base, object=base, selected_editable_objects=[base, *objects], selected_objects=[base, *objects]):
        bpy.ops.object.join()
    return base


def read(data, name, kind=np.float32):
    values = np.zeros(len(data.polygons), kind)
    data.attributes[name].data.foreach_get("value", values)
    return values


def away(data, turning):
    """The faces no camera sees: they get a small place in the atlas."""
    normals, middles = np.zeros((2, len(data.polygons), 3), np.float32)
    data.polygons.foreach_get("normal", normals.ravel())
    data.polygons.foreach_get("center", middles.ravel())
    if turning is not None:
        return np.isin(read(data, "part", np.int32), turning) & (normals[:, 2] < -0.7)
    eyes = [np.array(view["at"]) for view in town.TOWN["views"].values()]
    return np.all([((eye - middles) * normals).sum(1) < -0.4 for eye in eyes], axis=0)


def unwrap(made, turning=None):
    """One atlas for the whole group: even scale in metres, times how finely each part is drawn."""
    data = made.data
    hidden = away(data, turning)
    data.uv_layers.active = data.uv_layers["atlas"]
    strips = read(data, "strip", np.int32)
    keep = np.zeros(len(data.loops) * 2, np.float32)
    data.uv_layers["atlas"].uv.foreach_get("vector", keep)
    kinds = [k for k in ((strips == 0) & ~hidden, (strips == 0) & hidden) if k.any()]
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    uv = keep.reshape(-1, 2).copy()
    count = np.zeros(len(data.polygons), np.int32)
    data.polygons.foreach_get("loop_total", count)
    of_face = np.repeat(np.arange(len(count)), count)
    area3 = np.zeros(len(count), np.float32)
    data.polygons.foreach_get("area", area3)
    start = np.concatenate([[0], np.cumsum(count)[:-1]])
    ahead = np.arange(len(uv)) + 1
    ahead[start + count - 1] = start
    size = lambda uv: np.abs(np.bincount(of_face, uv[:, 0] * uv[ahead, 1] - uv[ahead, 0] * uv[:, 1])) / 2
    for kind in kinds:
        data.polygons.foreach_set("select", kind)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        laid = np.zeros(len(data.loops) * 2, np.float32)
        data.uv_layers["atlas"].uv.foreach_get("vector", laid)
        laid = laid.reshape(-1, 2)
        metre = math.sqrt(area3[kind].sum() / size(laid)[kind].sum())
        uv = np.where(kind[of_face][:, None], laid * metre, uv)
    fine = read(data, "dense") * np.where(hidden, 0.25, 1)
    uv = uv * fine[of_face][:, None]
    data.uv_layers["atlas"].uv.foreach_set("vector", uv.ravel().astype(np.float32))
    total = float((area3 * fine ** 2).sum())
    data.polygons.foreach_set("select", np.ones(len(count), bool))
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="FRACTION", margin=0.0022, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    data.uv_layers["atlas"].uv.foreach_get("vector", (after := np.zeros(len(data.loops) * 2, np.float32)))
    used = float(size(after.reshape(-1, 2)).sum())
    say(f"atlas {used * 100:.0f}% full, {SIZE[0] * math.sqrt(used / total):.0f} pixels to a metre")


# ------------------------------------------------------------------ baking
def blank(size):
    image = bpy.data.images.new("bake", *size, float_buffer=True, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    return image


def bake(made, kind, size, samples, margin, **more):
    image = blank(size)
    for material in materials(made):
        nt = material.node_tree
        node = nt.nodes.get("bake") or nt.nodes.new("ShaderNodeTexImage")
        node.name = "bake"
        node.image = image
        nt.nodes.active = node
    scene.cycles.samples = samples
    bpy.ops.object.select_all(action="DESELECT")
    made.select_set(True)
    bpy.context.view_layer.objects.active = made
    bpy.ops.object.bake(type=kind, uv_layer="atlas", margin=margin, margin_type="EXTEND", use_clear=True, **more)
    pixels = np.zeros(size[0] * size[1] * 4, np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    say(kind, "baked at", size)
    return pixels.reshape(size[1], size[0], 4)[..., :3]


def materials(made):
    return [slot.material for slot in made.material_slots if slot.material]


def show(made, wanted):
    """Let every material give off one of its own values, so it can be baked as light."""
    for material in materials(made):
        nt = material.node_tree
        shader, out = nt.nodes["Principled BSDF"], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        if wanted is None:
            nt.links.new(shader.outputs[0], out.inputs[0])
            continue
        glow = nt.nodes.get("glow") or nt.nodes.new("ShaderNodeEmission")
        glow.name = "glow"
        nt.links.new(glow.outputs[0], out.inputs[0])

        def value(name, into):
            socket = shader.inputs[name]
            if socket.is_linked:
                nt.links.new(socket.links[0].from_socket, into)
            else:
                into.default_value = socket.default_value

        if wanted == "colour":
            value("Base Color", glow.inputs[0])
        else:
            both = nt.nodes.get("both") or nt.nodes.new("ShaderNodeCombineColor")
            both.name = "both"
            value("Roughness", both.inputs[1])
            value("Metallic", both.inputs[2])
            nt.links.new(both.outputs[0], glow.inputs[0])


def matt(made):
    """For the light alone: no metal and no pressed shapes, so every place takes light."""
    for material in materials(made):
        nt = material.node_tree
        for name in ("Metallic", "Normal", "Coat Weight"):
            for link in list(nt.nodes["Principled BSDF"].inputs[name].links):
                nt.links.remove(link)
        nt.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0
        nt.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0


def save(name, values):
    h, w = values.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    pixels = np.ones((h, w, 4), np.float32)
    pixels[..., :3] = np.clip(values, 0, 1)
    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw = str(OUT / f"{name}.png")
    image.file_format = "PNG"
    image.save()


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def cycles():
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 5
    scene.cycles.sample_clamp_indirect = 6


def write(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        for layer in [n for n in o.data.uv_layers.keys() if n != "atlas"]:
            o.data.uv_layers.remove(o.data.uv_layers[layer])
        for name in ("part", "dense", "strip"):
            if name in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[name])
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{GROUP}.glb"), use_selection=True, export_materials="NONE", export_animations=False, export_apply=False)
    say("wrote", [(o.name, len(o.data.polygons)) for o in objects])


def split(made, parts, homes):
    """Each moving part gets its own mesh back, round its own pivot."""
    out = []
    for i, root in enumerate(parts):
        bm = bmesh.new()
        bm.from_mesh(made.data)
        layer = bm.faces.layers.int["part"]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[layer] != i], context="FACES")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(-homes[i]), verts=bm.verts)
        data = bpy.data.meshes.new(root)
        bm.to_mesh(data)
        bm.free()
        one = bpy.data.objects.new(root, data)
        scene.collection.objects.link(one)
        out.append(one)
    return out


def surface(made):
    """Colour, metal and pressed shapes."""
    show(made, "colour")
    save(f"{GROUP}-colour", srgb(bake(made, "EMIT", SIZE, 48, 8)))
    show(made, "metal")
    save(f"{GROUP}-metal", bake(made, "EMIT", SIZE, 24, 8))
    show(made, None)
    shape = bake(made, "NORMAL", SIZE, 24, 8, normal_space="TANGENT")
    save(f"{GROUP}-normal", shape)
    turned = shape[..., 2] < 0.45
    say(f"{int(turned.sum())} pixels look inwards")
    if turned.sum() > 500:
        uv = made.data.uv_layers["atlas"].uv
        parts = read(made.data, "part", np.int32)
        from collections import Counter
        bad = Counter()
        for p in made.data.polygons:
            mid = sum((uv[i].vector for i in p.loop_indices), Vector((0, 0))) / len(p.loop_indices)
            if turned[min(int(mid.y * SIZE[1]), SIZE[1] - 1), min(int(mid.x * SIZE[0]), SIZE[0] - 1)]:
                bad[(int(parts[p.index]), made.data.materials[p.material_index].name)] += 1
        say(bad)
    matt(made)


def stored(lit):
    """Light in eight bits: the square root keeps the dark steps small."""
    return np.sqrt(np.clip(lit / LIGHT["brightest"], 0, 1))


def daylight(made, sky, lamp):
    """What comes from the room, and what the sun throws back off other things. The page adds the sun itself."""
    samples = 700
    lamp.hide_render = True
    lit = bake(made, "DIFFUSE", LIGHT_SIZE, samples, 4, pass_filter={"DIRECT", "INDIRECT"})
    lamp.hide_render, sky.default_value = False, 0
    lit = lit + bake(made, "DIFFUSE", LIGHT_SIZE, samples, 4, pass_filter={"INDIRECT"})
    say(f"light: mean {lit.mean():.2f}, 99% under {np.percentile(lit, 99):.2f}")
    save(f"{GROUP}-light", stored(lit))


cycles()
OUT.mkdir(exist_ok=True)
if GROUP == "moving":
    homes, names = [], []
    for i, build in enumerate(town.MOVING):
        before = set(scene.objects)
        build()
        root = next(o for o in scene.objects if o not in before and o.parent is None)
        home = Vector((i % 4 * 9, i // 4 * 9, LIFT.get(build.__name__, 0.02)))
        mark(meshes_under(root), i)
        root.location = home
        homes.append(home)
        names.append(build.__name__)
    made = join([o for o in scene.objects if o.type == "MESH"], "moving")
    floor = plain("floor", 0, 200, (0.5, 0.5, 0.5))
    unwrap(made, [names.index(n) for n in ("tram", "flour", "sack", "boat", "crate", "crane", "dial", "hand", "screw")])
    surface(made)
    floor.hide_render = True
    glow = plain("sunny ground", 0, 200, (0, 0, 0))
    shader = glow.data.materials[0].node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (*SUNNY, 1)
    shader.inputs["Emission Strength"].default_value = 1
    world(average=True)
    save("moving-light", stored(bake(made, "DIFFUSE", LIGHT_SIZE, 600, 4, pass_filter={"DIRECT", "INDIRECT"})))
    whole = made
    parts = split(made, names, homes)
    bpy.data.objects.remove(whole)
    for o, name in zip(parts, names):
        if name in bpy.data.objects:
            bpy.data.objects[name].name = "used " + name
        o.name = name
    write(parts)
else:
    tops = town.tray()
    for build in town.STANDING:
        build()
    rest = [o for o in scene.objects if o.type == "MESH" and o not in tops]
    mark(tops, 0)
    mark(rest, 0)
    ground, fixed = join(tops, "ground"), join(rest, "fixed")
    table = plain("table", TRAY["z"][0], 60, (0.62, 0.58, 0.52))
    sky, lamp = world(), sun()
    if GROUP == "ground":
        uv = ground.data.uv_layers["atlas"].uv
        for loop, spot in zip(ground.data.loops, uv):
            p = ground.data.vertices[loop.vertex_index].co
            spot.vector = [(p[k] - TRAY["xy"[k]][0]) / (TRAY["xy"[k]][1] - TRAY["xy"[k]][0]) for k in (0, 1)]
        ground.data.uv_layers.active = ground.data.uv_layers["atlas"]
        surface(ground)
        matt(fixed)
        daylight(ground, sky, lamp)
        write([ground])
    elif GROUP == "fixed":
        unwrap(fixed)
        surface(fixed)
        matt(ground)
        daylight(fixed, sky, lamp)
        write([fixed])
    else:
        (x, y), side = LIGHT["table"]["from"], LIGHT["table"]["size"]
        sheet = plain("sheet", TRAY["z"][0], 1, (0.62, 0.58, 0.52))
        for v, (a, b) in zip(sheet.data.vertices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            v.co.x, v.co.y = x + a * side, y + b * side
        sheet.data.uv_layers.new(name="atlas")
        for loop, spot in zip(sheet.data.loops, sheet.data.uv_layers["atlas"].uv):
            p = sheet.data.vertices[loop.vertex_index].co
            spot.vector = ((p.x - x) / side, (p.y - y) / side)
        bpy.data.objects.remove(table)
        matt(ground)
        matt(fixed)
        daylight(sheet, sky, lamp)
        save("wood", wood.picture())
        save("room", np.sqrt(np.clip(room.picture(mirrored=True) / room.BRIGHTEST, 0, 1)))
say("done")
