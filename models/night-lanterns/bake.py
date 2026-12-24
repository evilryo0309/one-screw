"""Bakes the night-lanterns town for the page. What stands still becomes pictures from the game's own camera. What
moves becomes shapes with their own lamps' light on them, and a pool of the light that each one throws on the ground.

blender --background --factory-startup --python models/night-lanterns/bake.py -- <phone|sideways|desktop> pictures
blender --background --factory-startup --python models/night-lanterns/bake.py -- phone light
blender --background --factory-startup --python models/night-lanterns/bake.py -- phone shapes

Each camera has pictures of its own. Light and shapes are the same for all of them. One of the steps `still`, `veil`,
`place`, `pools`, `around`, `town`, `feet` and `pieces` runs alone when it is named.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOOK = HERE.parents[1] / "looks" / "night-lanterns"
OUT = HERE.parent / "out" / "night-lanterns"
OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(LOOK), str(HERE)]
sys.dont_write_bytecode = True

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import harbour  # noqa: E402
import kit  # noqa: E402
from pictures import coded, read, write  # noqa: E402

STEPS = {"pictures": {"still", "veil", "place"}, "light": {"pools", "around"}, "shapes": {"town", "feet", "pieces"}}
view_name, *words = sys.argv[sys.argv.index("--") + 1 :]
wanted = set().union(*(STEPS.get(word, {word}) for word in words))
# a picture takes every edge as it is drawn, and a shape on a phone does not need them all
kit.coarse = wanted <= STEPS["shapes"]
how = json.loads((HERE / "light.json").read_text("utf8"))
view = json.loads((LOOK / "views.json").read_text("utf8"))[view_name]
SEEN = OUT / view_name
SEEN.mkdir(exist_ok=True)
EYE = Vector(view["at"])
"""A house's light below this is not worth a pixel of its picture."""
DARKEST = 0.006
scene = bpy.context.scene

harbour.FOG_FROM = EYE.length + 1.5
harbour.sea()
harbour.sky()
harbour.standing()
harbour.moving()
harbour.stage(view, EYE)
halos = kit.face_camera(EYE)
bpy.context.view_layer.update()

PARTS = harbour.pieces
HOUSES = harbour.waiting


def above(thing):
    while thing:
        yield thing
        thing = thing.parent


def owner(thing, among):
    """The name of the piece or house that a thing belongs to."""
    up = set(above(thing))
    return next((name for name, empty in among.items() if empty in up), None)


def is_under(thing, names):
    return any(up.name.startswith(names) for up in above(thing))


hangs_on = {card: parent for card, parent, *_ in halos}
everything = [thing for thing in bpy.data.objects if thing.type != "EMPTY"]
piece_of = {thing: owner(hangs_on.get(thing, thing), PARTS) for thing in everything}
house_of = {thing: owner(hangs_on.get(thing, thing), HOUSES) for thing in everything}
sea = bpy.data.objects["sea"]
moon = bpy.data.objects["moon"]


def is_card(thing):
    return thing in hangs_on or "beam" in thing


def is_lamp(thing):
    return any("lamp" in slot.material for slot in thing.material_slots)


def is_shape(thing):
    return thing.type in ("MESH", "CURVE") and not is_card(thing)


"""The mist round the one screw leaves its post with it, so the page draws that."""
still = [
    thing
    for thing in everything
    if not piece_of[thing] and not (is_card(thing) and is_under(hangs_on.get(thing, thing), "screw post"))
]


# ---------------------------------------------------------------- the renderer

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
cycles = scene.cycles
cycles.device = "GPU"
cycles.use_adaptive_sampling = True
cycles.adaptive_threshold = 0.01
cycles.use_light_tree = True
cycles.use_denoising = True
cycles.denoiser = "OPENIMAGEDENOISE"
cycles.max_bounces = 5
cycles.diffuse_bounces = 2
cycles.glossy_bounces = 3
cycles.transparent_max_bounces = 48
cycles.sample_clamp_indirect = 3
layer = scene.view_layers[0]
layer.use_pass_diffuse_color = layer.use_pass_normal = layer.use_pass_object_index = True
sea.pass_index = 1
# only the paving says how rough it is, so that the page knows a puddle from a stone
rough = layer.aovs.add()
rough.name, rough.type = "Rough", "VALUE"
paving = bpy.data.materials["paving"].node_tree
tell = paving.nodes.new("ShaderNodeOutputAOV")
tell.aov_name = "Rough"
paving.links.new(paving.nodes["Principled BSDF"].inputs["Roughness"].links[0].from_socket, tell.inputs["Value"])
PUDDLE, STONE = 0.03, 0.19
scene.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
scene.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
scene.render.image_settings.color_depth = "16"

eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
scene.collection.objects.link(eye)
scene.camera = eye
eye.data.clip_end = 300
world = scene.world.node_tree
night = [(socket.links[0].from_socket, socket) for socket in world.nodes["Background"].inputs[:2]]


def show(things):
    shown = set(things)
    for thing in everything:
        thing.hide_render = thing not in shown


def sky(brightness=None):
    """The night's own sky, or one even white."""
    for out, into in night:
        for link in list(into.links):
            world.links.remove(link)
        if brightness is None:
            world.links.new(out, into)
    if brightness is not None:
        night[0][1].default_value = (1, 1, 1, 1)
        night[1][1].default_value = brightness


def look_from_the_game():
    eye.data.type = "PERSP"
    eye.location = EYE
    eye.rotation_euler = (Vector(view["lookAt"]) - EYE).to_track_quat("-Z", "Y").to_euler()
    eye.data.sensor_fit = "VERTICAL"
    eye.data.angle = 2 * math.atan(math.tan(math.radians(view["fov"]) / 2) * view["plate"][1] / view["screen"][1])
    scene.render.resolution_x, scene.render.resolution_y = (round(n * view["sharp"]) for n in view["plate"])


def look_from_above(x, y, across):
    """Over a part of the ground, north at the top."""
    eye.data.type = "ORTHO"
    eye.data.sensor_fit = "HORIZONTAL"
    eye.data.ortho_scale = x[1] - x[0]
    eye.location = (sum(x) / 2, sum(y) / 2, 20)
    eye.rotation_euler = (0, 0, 0)
    scene.render.resolution_x, scene.render.resolution_y = across, round(across * (y[1] - y[0]) / (x[1] - x[0]))


def shoot(name, samples):
    cycles.samples = samples
    scene.render.filepath = str(OUT / f"{name}.exr")
    bpy.ops.render.render(write_still=True)
    print("BAKED", view_name, name, flush=True)
    return read(OUT / f"{name}.exr")


def white(rgb=1.0):
    mat = bpy.data.materials.new("white")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    shader, out = tree.nodes.new("ShaderNodeBsdfDiffuse"), tree.nodes.new("ShaderNodeOutputMaterial")
    shader.inputs[0].default_value = (rgb, rgb, rgb, 1)
    tree.links.new(shader.outputs[0], out.inputs[0])
    return mat


def add_shape(name, data):
    thing = bpy.data.objects.new(name, data)
    scene.collection.objects.link(thing)
    everything.append(thing)
    piece_of[thing] = house_of[thing] = None
    return thing


def sheet(z, rgb=1.0, half=30.0):
    data = bpy.data.meshes.new("sheet")
    data.from_pydata([(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)], [], [(0, 1, 2, 3)])
    data.materials.append(white(rgb))
    return add_shape("sheet", data)


def only_a_catcher(thing):
    """It shows the light that falls on it and changes no light."""
    thing.visible_diffuse = thing.visible_glossy = thing.visible_shadow = False


def kept(folder):
    """What the page has to know besides the pictures. A step adds its own and leaves the rest."""
    file = folder / "settings.json"
    return file, json.loads(file.read_text("utf8")) if file.exists() else {}


(settings_file, settings), (seen_file, seen_from) = kept(OUT), kept(SEEN)

# ---------------------------------------------------------------- what stands still, from the game's camera

if "still" in wanted:
    look_from_the_game()
    show([thing for thing in still if not (house_of[thing] and (thing.type == "LIGHT" or is_card(thing)))])
    for house in HOUSES.values():
        kit.turn_lamps(house, 1e-6)
    passes = shoot("still", 256)
    write(SEEN / "still.png", coded(passes["Combined"], how))
    write(SEEN / "paint.png", np.sqrt(np.clip(passes["Diffuse Color"], 0, 1)))
    rough, normal = passes["Rough"][..., :1], passes["Normal"]
    puddle = np.where(rough > 0, (STONE - rough) / (STONE - PUDDLE), 0)
    land = 1 - passes["Object Index"][..., :1]  # as alpha, because WebP forgets the colours where it is 0
    write(SEEN / "wet.png", np.dstack([puddle, normal[..., :2] * 0.5 + 0.5, land]))

    # the sea as a mirror without a ripple, also where the town stands in front of it: the page adds the ripples
    seen = {thing: thing.visible_camera for thing in still}
    for thing in still:
        thing.visible_camera = thing is sea
    bump = sea.data.materials[0].node_tree
    normal_in = bump.nodes["Principled BSDF"].inputs["Normal"]
    ripple = normal_in.links[0].from_socket
    bump.links.remove(normal_in.links[0])
    write(SEEN / "sea.png", coded(shoot("sea", 96)["Combined"], how))
    bump.links.new(ripple, normal_in)
    for thing, was in seen.items():
        thing.visible_camera = was

    # each house that waits for its cart, alone in the dark
    sky(0)
    for house in HOUSES.values():
        kit.turn_lamps(house, 1e6)
    near = [thing for thing in still if not is_under(hangs_on.get(thing, thing), ("clock house", "screw post", "far house", "rowing boat"))]
    burns = {thing for thing in near if thing.type == "LIGHT" or is_card(thing) or is_lamp(thing)}
    show([thing for thing in near if thing not in burns])
    dark = shoot("dark", 16)["Combined"]
    seen_from["houses"] = {}
    for name in HOUSES:
        show([thing for thing in near if thing not in burns or house_of[thing] == name])
        alone = np.maximum(shoot(name.replace(" ", "-"), 128)["Combined"] - dark, 0)
        h, w = alone.shape[:2]
        bright = alone.max(axis=2) > DARKEST
        rows, columns = np.flatnonzero(bright.any(axis=1)), np.flatnonzero(bright.any(axis=0))
        x0, x1, y0, y1 = int(columns[0]), int(columns[-1]) + 1, int(rows[0]), int(rows[-1]) + 1
        seen_from["houses"][name] = [x0 / w, y0 / h, x1 / w, y1 / h]
        write(SEEN / f"{name.replace(' ', '-')}.png", coded(alone[y0:y1, x0:x1], how))
    sky()

# the lit mist round the still lamps, which also hangs in front of the moving sea
if "veil" in wanted:
    look_from_the_game()
    sky(0)
    show([thing for thing in still if is_card(thing) and not house_of[thing]])
    write(SEEN / "veil.png", coded(shoot("veil", 16)["Combined"], how))
    sky()

if "place" in wanted:
    seen_from.update({key: view[key] for key in ("screen", "plate", "at", "lookAt", "fov")})
    face = harbour.dial.matrix_world
    radius = harbour.DIAL * face.to_scale().x
    way = lambda axis: list(face.to_3x3().col[axis].normalized() * radius)
    seen_from["dial"] = {"middle": list(face.translation), "right": way(0), "up": way(1), "scale": face.to_scale().x}
    seen_from["screw"] = {**harbour.places["screw"], "size": view["post"]["size"]}

# ---------------------------------------------------------------- shapes


def one_mesh(things, to, longest=None):
    """Many objects as one mesh of triangles, seen from `to`. Light sits on corners, so a long face gets more of them."""
    graph = bpy.context.evaluated_depsgraph_get()
    whole = bmesh.new()
    mats = []
    for thing in things:
        data = bpy.data.meshes.new_from_object(thing.evaluated_get(graph), depsgraph=graph)
        data.transform(to @ thing.matrix_world)
        mat = thing.material_slots[0].material
        if mat not in mats:
            mats.append(mat)
        data.polygons.foreach_set("material_index", [mats.index(mat)] * len(data.polygons))
        whole.from_mesh(data)
    bmesh.ops.triangulate(whole, faces=whole.faces)
    for _ in range(4 if longest else 0):
        edges = [edge for edge in whole.edges if edge.calc_length() > longest]
        if not edges:
            break
        bmesh.ops.subdivide_edges(whole, edges=edges, cuts=1)
        bmesh.ops.triangulate(whole, faces=whole.faces)
    data = bpy.data.meshes.new("one")
    whole.to_mesh(data)
    whole.free()
    for mat in mats:
        data.materials.append(mat)
    return data, mats


def turned(vectors):
    """From z up to three.js, where y is up."""
    return np.stack([vectors[:, 0], vectors[:, 2], -vectors[:, 1]], axis=1)


def corners(data):
    points = np.empty(len(data.vertices) * 3, np.float32)
    data.vertices.foreach_get("co", points)
    which = np.empty(len(data.loops), np.int32)
    data.loops.foreach_get("vertex_index", which)
    normals = np.empty(len(data.loops) * 3, np.float32)
    data.corner_normals.foreach_get("vector", normals)
    return turned(points.reshape(-1, 3)[which]), turned(normals.reshape(-1, 3))


def keep(name, **arrays):
    """Raw numbers for pack.mjs, one file per attribute."""
    for part, values in arrays.items():
        (OUT / f"{name}.{part}.bin").write_bytes(np.ascontiguousarray(values).tobytes())
    print("SHAPE", name, len(next(iter(arrays.values()))) // 3, "triangles", flush=True)


bytes_of = lambda values: np.round(np.clip(values, 0, 1) * 255).astype(np.uint8)

if "town" in wanted:
    far = ("clock house", "screw post", "far house", "rowing boat", "window", "key lamp", "walker")
    town = [
        thing
        for thing in still
        if is_shape(thing) and thing is not sea and max(thing.dimensions) > 0.06
        and not is_under(thing, far)
    ]
    data, _ = one_mesh(town, bpy.data.objects["sea"].matrix_world.inverted())
    points, normals = corners(data)
    keep("still", position=points, normal=normals)

"""The parts of the game that have a foot that never moves, under the names that harbour.py builds them by."""
FEET = ("mill", "signal", "bridge")

if "feet" in wanted:
    # seen only as the edge of light round a part under the finger
    shapes = [one_mesh([thing for thing in still if is_shape(thing) and is_under(thing, foot)], Matrix())[0] for foot in FEET]
    points = [corners(data)[0] for data in shapes]
    kind = [np.full((len(each), 1), len(PARTS) + 1 + i, np.uint8) for i, each in enumerate(points)]
    keep("feet", position=np.concatenate(points), kind=np.pad(np.concatenate(kind), ((0, 0), (0, 3))))
    settings["feet"] = list(FEET)

"""The screw's own lamps hang on its head."""
LIT_BY = {"thread": "screw"}
"""The longest edge of a piece, in metres. Long smooth sides show every corner's light."""
LONGEST = {"tram": 0.17}

if "pieces" in wanted:
    settings["pieces"] = list(PARTS)
    for thing in everything:
        if thing.type == "LIGHT":
            thing.light_linking.receiver_collection = None
    cycles.use_denoising = False
    grey = white()
    parts = {key: [] for key in ("position", "normal", "paint", "light", "kind")}
    for index, (name, empty) in enumerate(PARTS.items()):
        home = empty.matrix_world.inverted()
        own = [thing for thing in everything if piece_of[thing] == name]
        solids = [thing for thing in own if is_shape(thing) and not is_lamp(thing)]
        lamps = [thing for thing in own if is_shape(thing) and is_lamp(thing)]
        for things, glows in ((solids, False), (lamps, True)):
            if not things:
                continue
            data, mats = one_mesh(things, home, None if glows else LONGEST.get(name, 0.24))
            points, normals = corners(data)
            faces = np.empty(len(data.polygons), np.int32)
            data.polygons.foreach_get("material_index", faces)
            of = np.repeat(faces, 3)
            table = lambda key: np.array([mat.get(key, 0) for mat in mats], np.float32)[of]
            paint = np.array([tuple(mat["rgb"]) for mat in mats], np.float32)[of]
            light = np.zeros((len(points), 4), np.float32)
            if not glows:
                data.materials.clear()
                data.materials.append(grey)
                thing = add_shape(name + " one", data)
                thing.matrix_world = empty.matrix_world
                data.color_attributes.new("light", "FLOAT_COLOR", "CORNER")
                bpy.context.view_layer.objects.active = thing
                thing.select_set(True)
                ground = sheet(empty.matrix_world.translation.z - 0.002, 0.0)

                def baked(bounces):
                    cycles.samples = 256
                    bpy.ops.object.bake(type="DIFFUSE", pass_filter=bounces, target="VERTEX_COLORS")
                    values = np.empty(len(points) * 4, np.float32)
                    data.color_attributes["light"].data.foreach_get("color", values)
                    return values.reshape(-1, 4)[:, :3]

                sky(0)
                show([thing, *lamps, *(each for each in everything if each.type == "LIGHT" and piece_of[each] == LIT_BY.get(name, name))])
                light[:, :3] = coded(baked({"DIRECT", "INDIRECT"}), how)
                sky(1)
                show([thing, ground] if name in ("tram", "flour", "boat", "crate", "crane") else [thing])
                light[:, 3] = baked({"DIRECT"}).mean(axis=1)
                sky()
                thing.select_set(False)
            glow = table("lamp") if glows else table("floor")
            parts["position"].append(points)
            parts["normal"].append(normals)
            parts["paint"].append(bytes_of(np.column_stack([np.sqrt(paint), table("metal")])))
            parts["light"].append(bytes_of(light))
            kind = np.column_stack([np.full(len(points), index / 255), np.sqrt(glow / how["brightestLamp"]), table("film"), np.full(len(points), float(glows))])
            parts["kind"].append(bytes_of(kind))
    keep("pieces", **{key: np.concatenate(values) for key, values in parts.items()})
    cycles.use_denoising = True

    local = lambda name, at: [round(v, 4) for v in PARTS[name].matrix_world.inverted() @ at]
    settings["halos"] = [
        {"piece": piece_of[card], "at": local(piece_of[card], (parent.matrix_world @ at)), "size": size, "rgb": rgb, "strength": strength}
        for card, parent, at, size, rgb, strength in halos
        if piece_of[card]
    ]
    settings["beams"] = [
        {
            "piece": piece_of[thing],
            "at": local(piece_of[thing], thing.matrix_world.translation),
            "to": local(piece_of[thing], thing.matrix_world @ Vector((1, 0, 0))),
            "shape": list(thing["beam"]),
            "rgb": [round(v, 4) for v in thing.color[:3]],
            "strength": round(thing.color[3], 4),
        }
        for thing in everything
        if "beam" in thing and piece_of[thing]
    ]

# ---------------------------------------------------------------- the light that each piece throws round itself

"""How far each pool reaches, in the piece's own metres, and how high the ground lies over the piece's zero."""
POOLS = {
    "tram": ((-2.6, 5.4), (-4, 4), 0.0),
    "flour": ((-2.6, 4.4), (-3.5, 3.5), 0.0),
    "boat": ((-3, 3), (-3, 3), 0.35),
    "crane": ((-2.6, 4.4), (-3.5, 3.5), 0.0),
    "arm": ((-2.4, 3.6), (-3, 3), -1.88),
    "crate": ((-0.8, 0.8), (-0.8, 0.8), 0.0),
}

if "pools" in wanted:
    tile = 160
    tiles = []
    ramp = np.minimum(np.minimum(np.arange(tile), np.arange(tile)[::-1]) / 14, 1)
    edge = (np.outer(ramp, ramp))[..., None]
    for name, (x, y, z) in POOLS.items():
        at = PARTS[name].matrix_world.translation
        own = [thing for thing in everything if piece_of[thing] == name and not is_card(thing)]
        for thing in own:
            thing.visible_camera = False
        ground = sheet(at.z + z)
        only_a_catcher(ground)
        look_from_above([at.x + v for v in x], [at.y + v for v in y], tile)
        sky(0)
        show([*own, ground])
        shine = shoot("pool", 256)["Combined"] * edge
        sky(1)
        show([thing for thing in own if thing.type != "LIGHT" and not is_lamp(thing)] + [ground])
        shade = 1 - (1 - shoot("shade", 128)["Combined"].mean(axis=2, keepdims=True)) * edge
        sky()
        # nobody sees the light under a cart's own floor, and the cart itself must not pick it up from the plan
        tiles.append(np.dstack([coded(shine * np.clip(shade / 0.5, 0, 1), how), shade]))
        for thing in own:
            thing.visible_camera = thing.type != "LIGHT"
    write(OUT / "pools.png", np.concatenate([np.concatenate(tiles[i : i + 3], axis=1) for i in (0, 3)], axis=0))
    settings["pools"] = {name: {"x": x, "y": y} for name, (x, y, _) in POOLS.items()}

# ---------------------------------------------------------------- what the town looks like from a cart

if "around" in wanted:
    # lamplight at the height of a cart's side, everywhere on the tray: the houses that wait, each in a colour of its own
    rect = settings["field"] = {"x": [-7.2, 5.8], "y": [-4.0, 3.9]}
    ground = sheet(0.5)
    only_a_catcher(ground)
    town = [thing for thing in still if not is_card(thing) and thing is not moon]
    for thing in town:
        thing.visible_camera = False
    look_from_above(rect["x"], rect["y"], 192)
    sky(0)
    show([ground, *(thing for thing in town if not (house_of[thing] and (thing.type == "LIGHT" or is_lamp(thing))))])
    write(OUT / "field.png", coded(shoot("field", 256)["Combined"], how))
    each = []
    for name in HOUSES:
        show([ground, *(thing for thing in town if house_of[thing] == name or not (thing.type == "LIGHT" or is_lamp(thing)))])
        each.append(shoot("field-house", 256)["Combined"].max(axis=2))
    write(OUT / "field-houses.png", coded(np.dstack(each), how))
    sky()
    for thing in town:
        thing.visible_camera = thing.type != "LIGHT"

    # the whole town once round, for the shine on tin and brass
    show(still)
    eye.data.type = "PANO"
    eye.data.panorama_type = "EQUIRECTANGULAR"
    eye.location = (-1.2, 0.3, 0.75)
    eye.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    scene.render.resolution_x, scene.render.resolution_y = 256, 128
    write(OUT / "round.png", coded(shoot("round", 256)["Combined"], how))

settings_file.write_text(json.dumps(settings, indent=1), "utf8")
seen_file.write_text(json.dumps(seen_from, indent=1), "utf8")
