"""Photographs the tin town.

blender --background --factory-startup --python shoot.py -- <phone|desktop> <out.png> [scale] [samples] [x0,y0,x1,y1]
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
bpy.ops.wm.read_factory_settings(use_empty=True)
import tin  # noqa: E402
import town  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1 :]
view_name, out = args[0], args[1]
scale = float(args[2]) if len(args) > 2 else 1
samples = int(args[3]) if len(args) > 3 else 64
scene = bpy.context.scene
town.town()

view = town.TOWN["views"][view_name]
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.location = view["at"]
camera.rotation_euler = (Vector(view["lookAt"]) - Vector(view["at"])).to_track_quat("-Z", "Y").to_euler()
camera.data.sensor_fit = "VERTICAL"
camera.data.angle = math.radians(view["fov"])
camera.data.clip_end = 400
scene.camera = camera
bpy.context.view_layer.update()
TABLE = town.TOWN["tray"]["z"][0]
W, H = view["screen"]


def on_table(px, py, z=TABLE):
    """The place on the table under one screen pixel."""
    t = math.tan(math.radians(view["fov"]) / 2)
    ray = camera.matrix_world.to_3x3() @ Vector(((px / W * 2 - 1) * t * W / H, (1 - py / H * 2) * t, -1))
    eye = camera.matrix_world.translation
    return eye + ray * ((z - eye.z) / ray.z)


def table():
    mat = bpy.data.materials.new("table")
    mat.use_nodes = True
    nt = mat.node_tree
    shader = nt.nodes["Principled BSDF"]
    where = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    apart = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(where, apart.inputs[0])
    m = lambda op, *v: tin._math_free(nt, op, *v)
    wide = 3.4
    row = m("DIVIDE", apart.outputs["Y"], wide)
    plank = m("FLOOR", row)
    white = nt.nodes.new("ShaderNodeTexWhiteNoise")
    white.noise_dimensions = "1D"
    nt.links.new(plank, white.inputs["W"])
    lot = white.outputs["Value"]
    # each board is cut from its own place in the log
    join = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(m("MULTIPLY_ADD", apart.outputs["X"], 0.034, m("MULTIPLY", lot, 50.0)), join.inputs["X"])
    nt.links.new(m("MULTIPLY_ADD", apart.outputs["Y"], 0.95, m("MULTIPLY", lot, 31.0)), join.inputs["Y"])

    def noise(scale, detail, vector, stretch=(1, 1, 1), warp=0.0):
        place = nt.nodes.new("ShaderNodeMapping")
        place.inputs["Scale"].default_value = stretch
        nt.links.new(vector, place.inputs["Vector"])
        node = nt.nodes.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Distortion"].default_value = warp
        nt.links.new(place.outputs[0], node.inputs["Vector"])
        return node.outputs[0]

    field = noise(0.55, 2, join.outputs[0], warp=0.4)
    # each year ends in a thin dark line, which is what makes wood read as wood
    year = m("FRACT", m("MULTIPLY", field, 15.0))
    late = m("MULTIPLY", tin._ramp(nt, year, 0.25, 0.93), m("SUBTRACT", 1.0, tin._ramp(nt, year, 0.94, 1.0)))
    rings = m("SUBTRACT", 1.0, late)
    fibre = tin._ramp(nt, noise(6, 6, join.outputs[0], (2.4, 11, 1)), 0.32, 0.70)
    pores = tin._ramp(nt, noise(9, 3, join.outputs[0], (3.2, 14, 1)), 0.60, 0.70)
    colour = tin._mix(nt, rings, (0.205, 0.100, 0.043), (0.36, 0.196, 0.094))
    colour = tin._mix(nt, tin._math(nt, "MULTIPLY", fibre, 0.50), colour, (0.42, 0.245, 0.125))
    colour = tin._mix(nt, tin._math(nt, "MULTIPLY", pores, 0.65), colour, (0.045, 0.022, 0.011))
    colour = tin._mix(nt, m("MULTIPLY", lot, 0.38), colour, (0.095, 0.050, 0.027))
    gap = m("ABSOLUTE", m("SUBTRACT", m("FRACT", row), 0.5))
    seam = tin._ramp(nt, gap, 0.4925, 0.4985)
    colour = tin._mix(nt, tin._math(nt, "MULTIPLY", seam, 0.85), colour, (0.02, 0.009, 0.004))
    nt.links.new(colour, shader.inputs["Base Color"])
    smear = noise(0.35, 5, where)
    nt.links.new(m("MULTIPLY_ADD", smear, 0.28, 0.26), shader.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    nt.links.new(m("MULTIPLY_ADD", seam, -0.05, m("MULTIPLY_ADD", pores, -0.006, m("MULTIPLY", rings, 0.008))), bump.inputs["Height"])
    nt.links.new(bump.outputs[0], shader.inputs["Normal"])
    data = bpy.data.meshes.new("table")
    data.from_pydata([(-70, -70, 0), (70, -70, 0), (70, 70, 0), (-70, 70, 0)], [], [(0, 1, 2, 3)])
    data.materials.append(mat)
    top = bpy.data.objects.new("table", data)
    top.location = (0, 0, TABLE)
    top.rotation_euler = (0, 0, math.radians(TABLE_TURN))
    scene.collection.objects.link(top)


TABLE_TURN = 12


def the_dial(at, size, faces):
    """The time dial: a tin clock face in a brass rim, and one brass hand to drag."""
    body = tin.group("dial", at, faces)
    body.scale = (size, size, size)
    red, brass = town.enamel(town.RED, 1.3), tin.BRASS()
    face = town.printed("dial", 0.35, emboss=0.012)
    n = 96
    tin.loft("dial case", [(0, tin.ring(1.10, n)), (0.05, tin.ring(1.15, n)), (0.20, tin.ring(1.15, n)), (0.25, tin.ring(1.10, n))], red, caps=(None, None), smooth=60).parent = body
    tin.loft("dial rim", [(0.22, tin.ring(1.12, n)), (0.285, tin.ring(1.11, n)), (0.31, tin.ring(1.06, n)), (0.29, tin.ring(1.005, n)), (0.235, tin.ring(0.985, n))], brass, caps=(None, None), smooth=70).parent = body
    plate = tin.loft("dial face", [(0.20, tin.ring(1.0, n)), (0.24, tin.ring(0.995, n))], face, caps=(None, face))
    plate.parent = body
    a = 90 - 360 * 9.34 / 20
    hand = tin.group("hand", (0, 0, 0.30), a, parent=body)
    tin.cut("hand", [(-0.22, -0.045), (0.55, -0.032), (0.55, 0.032), (-0.22, 0.045)], [], 0.03, town.enamel(town.INK, 1.0), 0.008).parent = hand
    knob = tin.loft("knob", [(0.0, tin.ring(0.15, 48)), (0.05, tin.ring(0.165, 48)), (0.12, tin.ring(0.165, 48)), (0.16, tin.ring(0.14, 48)), (0.165, tin.ring(0.09, 48))], amber(), caps=(None, amber()), smooth=60)
    knob.location = (0.57, 0, 0)
    knob.parent = hand
    tin.wire("knob ring", [(*p, 0.05) for p in tin.ring(0.17, 40)], 0.02, brass, closed=True).parent = knob
    cap = tin.loft("cap", [(0, tin.ring(0.10, 32)), (0.05, tin.ring(0.10, 32)), (0.075, tin.ring(0.06, 32))], brass, caps=(None, brass), smooth=60)
    cap.parent = hand


def amber():
    mat = bpy.data.materials.get("amber") or bpy.data.materials.new("amber")
    mat.use_nodes = True
    s = mat.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value = (0.92, 0.36, 0.004, 1)
    s.inputs["Roughness"].default_value = 0.12
    s.inputs["Emission Color"].default_value = (1, 0.33, 0.01, 1)
    s.inputs["Emission Strength"].default_value = 0.0
    s.inputs["Coat Weight"].default_value = 1
    return mat


def the_screw(at, size, faces):
    """The one screw, lying on the table: a slotted brass head and a real thread."""
    import bmesh
    lie = tin.group("screw", at, faces)
    lie.scale = (size, size, size)
    brass = tin.BRASS()
    bm = bmesh.new()
    turns, per, r0, r1, pitch = 9, 28, 0.125, 0.175, 0.105
    rows = []
    for i in range(turns * per + 1):
        a = 2 * math.pi * i / per
        x = i / per * pitch
        fade = min(1, (turns * pitch - x) / 0.22 + 0.12)
        rows.append([bm.verts.new((x + dx, math.cos(a) * r * fade, math.sin(a) * r * fade)) for dx, r in ((0, r0), (pitch * 0.42, r1), (pitch * 0.56, r1), (pitch * 0.999, r0))])
    for p, q in zip(rows, rows[1:]):
        for k in range(3):
            bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts = [tin.thing("thread", bm, brass, 40)]
    shank = tin.drum("shank", 0.128, -0.35, 0.92, brass, 32, 0.03)
    shank.rotation_euler = (0, math.radians(90), 0)
    parts.append(shank)
    for s in (-1, 1):  # two half domes leave the slot between them
        half = [(math.cos(t) , math.sin(t)) for t in (math.asin(0.13) + (math.pi - 2 * math.asin(0.13)) * i / 24 for i in range(25))]
        rows = [(z, [(x * r, s * max(y * r, 0.045)) for x, y in (half if s > 0 else half[::-1])]) for z, r in ((0, 0.34), (0.05, 0.36), (0.12, 0.33), (0.19, 0.24), (0.225, 0.12))]
        dome = tin.loft("head", rows, brass, caps=(brass, brass), smooth=50)
        dome.rotation_euler = (0, math.radians(-90), 0)
        dome.location = (-0.33, 0, 0)
        parts.append(dome)
    plug = tin.drum("slot floor", 0.33, 0, 0.07, brass, 40)
    plug.rotation_euler = (0, math.radians(-90), 0)
    plug.location = (-0.33, 0, 0)
    parts.append(plug)
    roll = tin.group("roll", (0, 0, 0.24), parent=lie)
    roll.rotation_euler = (math.radians(35), math.radians(7), 0)
    for p in parts:
        p.parent = roll


def lamp(name, at, look, size, watts, colour):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.energy = watts
    data.color = colour
    made = bpy.data.objects.new(name, data)
    made.location = at
    made.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(made)
    return made


SUN_AZ, SUN_EL = -78, 43


def light():
    a, e = math.radians(SUN_AZ), math.radians(SUN_EL)
    toward = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = 5.0
    data.angle = math.radians(1.5)
    data.color = (1.0, 0.94, 0.84)
    sun = bpy.data.objects.new("sun", data)
    sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun)
    # the window the sun comes through: its bars fall on the table, not on the town
    far = 30
    mid = Vector((-0.4, 0.2, 0)) + toward * far
    side = Vector((-toward.y, toward.x, 0)).normalized()
    up = toward.cross(side).normalized()
    black = bpy.data.materials.new("window frame")
    black.use_nodes = True
    black.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)

    def bar(u0, u1, v0, v1):
        data = bpy.data.meshes.new("bar")
        data.from_pydata([tuple(mid + side * u + up * v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], [], [(0, 1, 2, 3)])
        data.materials.append(black)
        made = bpy.data.objects.new("bar", data)
        made.visible_camera = False
        made.visible_glossy = False
        scene.collection.objects.link(made)

    pane_w, pane_h, t = 13.2, 10.4, 0.55
    for i in (-1, 1):
        bar(i * pane_w / 2 - t, i * pane_w / 2 + t, -40, 40)
        bar(-60, 60, i * pane_h / 2 - t, i * pane_h / 2 + t)
    bar(pane_w * 1.5, 80, -60, 60)
    bar(-80, -pane_w * 1.5, -60, 60)
    bar(-80, 80, pane_h * 1.5, 60)
    lamp("window sky", Vector((0, 0, 0)) + Vector((toward.x, toward.y, 0.75)).normalized() * 40, (0, 0, 0), (34, 24), 4600, (0.72, 0.84, 1.0))
    lamp("room", (26, 22, 24), (0, 0, 0), (30, 20), 1300, (1.0, 0.94, 0.86))
    # a second window that the lacquer mirrors toward the camera; it lights nothing
    eye = Vector(view["at"]) - Vector((0.6, -0.4, 0))
    away = Vector((-eye.x, -eye.y, eye.z)).normalized()
    for u in (-1, 1):
        for v in (-1, 1):
            side = Vector((-away.y, away.x, 0)).normalized()
            spot = away * 40 + side * (u * 4.2 - 3) + away.cross(side).normalized() * -(v * 5.2 + 3)
            glint = lamp("glint", spot, (0, 0, 0), (7.4, 9.4), 280, (0.93, 0.97, 1.0))
            glint.visible_diffuse = False
            glint.visible_camera = False
    world = bpy.data.worlds.new("room")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    back = nt.nodes["Background"]
    where = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    apart = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(where, apart.inputs[0])
    nt.links.new(tin._mix(nt, tin._ramp(nt, apart.outputs["Z"], -0.1, 0.9), (0.30, 0.19, 0.12), (0.62, 0.60, 0.58)), back.inputs[0])
    back.inputs[1].default_value = 0.34


table()
light()
if view_name == "phone":
    spot = on_table(195, 752)
    the_dial(spot, 1.62, 90)
    lie = on_table(330, 668)
    the_screw(lie, 0.85, 60)
else:
    spot = on_table(1158, 652)
    the_dial(spot, 0.92, 24)
    lie = on_table(1130, 330)
    the_screw(lie, 0.95, -40)

middle = Vector((0.6, -0.4, 0.4))
camera.data.dof.use_dof = True
camera.data.dof.focus_distance = (camera.matrix_world.inverted() @ middle).z * -1
camera.data.dof.aperture_fstop = 0.24 if view_name == "desktop" else 0.42
camera.data.dof.aperture_blades = 0

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            break
    except TypeError:
        continue
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.cycles.sample_clamp_indirect = 4
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.view_settings.exposure = -0.05
scene.render.resolution_x, scene.render.resolution_y = round(W * scale), round(H * scale)
scene.render.image_settings.file_format = "PNG"
if len(args) > 4:  # a detail: x0,y0,x1,y1 in the screen's own pixels
    x0, y0, x1, y1 = (float(v) for v in args[4].split(","))
    scene.render.use_border = scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x0 / W, x1 / W
    scene.render.border_min_y, scene.render.border_max_y = 1 - y1 / H, 1 - y0 / H
scene.render.filepath = str(Path(out).resolve())
bpy.ops.render.render(write_still=True)
print("SHOT", out, scene.cycles.device)
