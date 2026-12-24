"""A miniature harbour town at night, after rain. Built from town/layout.json and one saved moment.

blender --background --factory-startup --python looks/night-lanterns/build.py -- <phone|desktop> <out.png> [scale] [samples] [x0,y0,x1,y1 | half.png] [raster]
"""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
from develop import develop  # noqa: E402
from kit import *  # noqa: E402,F403

args = sys.argv[sys.argv.index("--") + 1 :]
raster = args[-1] == "raster"
args = args[: len(args) - raster]
view_name, out = args[0], args[1]
scale = float(args[2]) if len(args) > 2 else 1
samples = int(args[3]) if len(args) > 3 else 96
crop = [float(v) for v in args[4].split(",")] if len(args) > 4 and "," in args[4] else None
half = args[4] if len(args) > 4 and not crop else None

town = json.loads((HERE.parent.parent / "town" / "layout.json").read_text("utf8"))
moment = json.loads((HERE / "moment.json").read_text("utf8"))
view = {**town["views"][view_name], **json.loads((HERE / "views.json").read_text("utf8"))[view_name]}
EYE = Vector(view["at"])
NOW = CRASH = 12.72
scene = bpy.context.scene
random.seed(11)
SEA = town["canal"]["water"]
FOG_FROM = (EYE - Vector((0, 0, 0))).length + 1.5

# ---------------------------------------------------------------- paints

STONE = wet("stone", (0.075, 0.085, 0.115), 0.55)
COPING = wet("coping", (0.17, 0.18, 0.21), 0.42)
PLASTER = wet("plaster", (0.20, 0.185, 0.21), 0.7, film=0.2)
PLUM = wet("plum plaster", (0.13, 0.075, 0.115), 0.7, film=0.2)
SAGE = wet("sea plaster", (0.055, 0.125, 0.135), 0.7, film=0.2)
CHALK = wet("chalk", (0.40, 0.38, 0.37), 0.6, film=0.3)
IRON = wet("iron", (0.022, 0.027, 0.038), 0.4, 0.4, 0.8)
STEEL = wet("steel", (0.42, 0.44, 0.48), 0.22, 1.0, 0.0, 0.15)
TIMBER = wet("timber", (0.085, 0.045, 0.026), 0.6)
CRATE = wet("crate wood", (0.30, 0.165, 0.07), 0.6)
TRAM_RED = wet("tram red", (0.50, 0.018, 0.014), 0.3, film=0.8, mottle=0.1, floor=0.16)
CREAM = wet("cream", (0.62, 0.52, 0.36), 0.35, film=0.7, mottle=0.1)
OCHRE = wet("ochre", (0.62, 0.25, 0.020), 0.4, film=0.6, mottle=0.2, floor=0.11)
NAVY = wet("navy", (0.018, 0.045, 0.12), 0.35, film=0.9)
HULL = wet("hull green", (0.010, 0.150, 0.140), 0.3, film=0.8, floor=0.16)
TEAL_PAINT = wet("cart blue", (0.016, 0.120, 0.40), 0.32, film=0.8, floor=0.18)
VERDIGRIS = wet("verdigris", (0.030, 0.26, 0.23), 0.4, 0.1, 0.6, floor=0.16)
LINEN = wet("linen", (0.74, 0.68, 0.57), 0.85, film=0.05, mottle=0.12, floor=0.05)
INK = wet("ink", (0.012, 0.010, 0.010), 0.9, film=0.0, mottle=0.0)
GILT = wet("gilt", (1.0, 0.46, 0.085), 0.36, 0.85, 0.0, 0.2, floor=0.13)
BRASS = wet("brass", (0.92, 0.47, 0.115), 0.34, 1.0, 0.0, 0.25, floor=0.045)
LEAF = wet("leaves", (0.020, 0.060, 0.045), 0.6)
SLATE = slates("slate", (0.036, 0.050, 0.085))
SLATE_WARM = slates("warm slate", (0.075, 0.038, 0.048))
COPPER = wet("copper roof", (0.045, 0.135, 0.125), 0.42, 0.3, 0.6)
WINDOW = pane("window", (1.0, 0.36, 0.055), 1.55, 5.0)
WINDOW_DIM = pane("dim window", (1.0, 0.27, 0.035), 0.55, 2.0)
WINDOW_GOLD = pane("gold window", (1.0, 0.45, 0.095), 1.9, 6.0, 0.35)
CABIN = pane("cabin", (1.0, 0.43, 0.085), 1.0, 5.0, 0.35)
CANVAS = pane("canvas", (1.0, 0.36, 0.070), 0.85, 2.0, 0.75)
RED_GLASS = pane("red glass", (1.0, 0.022, 0.010), 0.95, 9.0, 0.35)
SHADE = glow("passenger", (0.10, 0.018, 0.004), 1.0)

tray, canal, tracks = town["tray"], town["canal"], town["tracks"]


# ---------------------------------------------------------------- sea, stone and sky


def sea():
    n = Nodes("sea")
    long = n.coords((1.0, 1.0, 1.0))
    swell = n.noise(0.9, 2, 0.5, long)
    chop = n.noise(4.2, 3, 0.55, long)
    near = n.bump(chop, 0.20, 0.05, n.bump(swell, 0.25, 0.16))
    n.set(base=(0.0006, 0.004, 0.016), rough=0.045, ior=1.62, normal=near)
    n.fog(FOG_FROM + 8, 0.050)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, SEA)) for x, y in ((-70, -50), (50, -50), (50, 70), (-70, 70))]
    bm.faces.new(vs)
    finish(bm, "sea", n.mat)


def paving():
    """Wet setts with puddles. In the browser: one tiling normal map, one puddle mask, one mirrored picture."""
    n = Nodes("paving")
    wobble = n.new("ShaderNodeVectorMath", operation="ADD")
    n.link(n.coords(turn=0.12), wobble.inputs[0])
    drift = n.new("ShaderNodeVectorMath", operation="SCALE")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.4
    n.link(n.coords(), noise.inputs["Vector"])
    n.link(noise.outputs["Color"], drift.inputs[0])
    drift.inputs[3].default_value = 0.10
    n.link(drift.outputs[0], wobble.inputs[1])
    joint, tint = n.bricks(0.205, 0.135, 0.014, wobble.outputs[0])
    puddle = n.smooth(n.noise(0.62, 3, 0.55), 0.44, 0.53)
    shade = n.mix(tint, (0.018, 0.036, 0.086), (0.042, 0.072, 0.155))
    dry = n.mix(joint, shade, (0.010, 0.013, 0.022))
    base = n.mix(puddle, dry, (0.010, 0.014, 0.025))
    height = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, joint), 1.0), n.math("MULTIPLY", n.noise(16, 3), 0.35))
    flat = n.math("SUBTRACT", 1.0, n.math("MULTIPLY", puddle, 0.93))
    bump = n.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.02
    n.link(n.math("MULTIPLY", flat, 0.38), bump.inputs["Strength"])
    n.link(height, bump.inputs["Height"])
    n.set(base=base, rough=n.smooth(puddle, 0, 1, (0.19, 0.03)), ior=1.9, normal=bump.outputs[0])
    return n.mat


def blocks():
    n = Nodes("quay blocks")
    turned = n.new("ShaderNodeSeparateXYZ")
    n.link(n.coords(), turned.inputs[0])
    flat = n.new("ShaderNodeCombineXYZ")
    n.link(n.math("ADD", turned.outputs[0], turned.outputs[1]), flat.inputs[0])
    n.link(turned.outputs[2], flat.inputs[1])
    joint, tint = n.bricks(0.62, 0.24, 0.018, flat.outputs[0])
    shade = n.mix(tint, (0.040, 0.047, 0.070), (0.095, 0.100, 0.130))
    slime = n.smooth(turned.outputs[2], -0.34, -0.12, (1, 0))
    base = n.mix(n.math("MULTIPLY", slime, 0.75), n.mix(joint, shade, (0.010, 0.012, 0.02)), (0.008, 0.022, 0.022))
    n.set(base=base, rough=0.5, coat=0.6, coat_rough=0.15,
          normal=n.bump(n.math("ADD", n.math("SUBTRACT", 1.0, joint), n.math("MULTIPLY", n.noise(9, 4), 0.5)), 0.5, 0.03))
    return n.mat


def land():
    x0, x1 = tray["x"]
    y0, y1 = tray["y"]
    c0, c1 = canal["x"]
    r = tray["corner"]
    west = arc(x0 + r, y0 + r, r, 2 * Q, 3 * Q, 10) + [(c0, y0), (c0, y1)] + arc(x0 + r, y1 - r, r, Q, 2 * Q, 10)
    east = [(c1, y1), (c1, y0)] + arc(x1 - r, y0 + r, r, -Q, 0, 10) + arc(x1 - r, y1 - r, r, 0, Q, 10)
    ground, wall = paving(), blocks()
    for name, shape in (("west", west), ("east", east)):
        plate(name + " quay", [shape], (-0.9, -0.03), wall, 0.01)
        plate(name + " paving", [shape], (-0.05, 0.0), ground, 0.004)
        # inner side of the kerb is on the left of a counter-clockwise outline
        sweep(name + " kerb", shape, [(-0.03, -0.09), (0.20, -0.09), (0.20, 0.018), (0.185, 0.03), (-0.015, 0.03), (-0.03, 0.015)], COPING, True)


def ways():
    bed = Nodes("way")
    joint, tint = bed.bricks(0.30, 0.225, 0.012, bed.coords(kind="UV"), 0.5)
    shade = bed.mix(tint, (0.082, 0.092, 0.125), (0.135, 0.145, 0.180))
    bump = bed.bump(bed.math("SUBTRACT", 1.0, joint), 0.35, 0.012)
    bed.set(base=bed.mix(joint, shade, (0.02, 0.022, 0.032)), rough=bed.smooth(bed.noise(1.1, 3), 0.42, 0.6, (0.32, 0.09)), ior=1.75, normal=bump)
    for level, (name, track) in enumerate(tracks.items()):
        points = [tuple(p) for p in track["points"]]
        if name == "tram":
            parts = [[p for p in points if p[0] > 2.0], [p for p in points if p[0] < 0.62]]
        else:
            parts = [points]
        for part in parts:
            ribbon(name + " bed", part, 0.92, 0.006 + level * 0.003, bed.mat)
            for side in (-0.3, 0.3):
                sweep(name + " groove", part, [(side - 0.055, 0.0), (side + 0.055, 0.0), (side + 0.055, 0.012 + level * 0.003), (side - 0.055, 0.012 + level * 0.003)], IRON)
                sweep(name + " rail", part, [(side - 0.026, 0.0), (side + 0.026, 0.0), (side + 0.026, 0.026), (side + 0.012, 0.034), (side - 0.012, 0.034), (side - 0.026, 0.026)], STEEL)


def ribbon(name, points, width, z, mat):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rows, far = [], 0.0
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        d = (Vector(b[:2]) - Vector(a[:2])).normalized()
        if i:
            far += (Vector(p[:2]) - Vector(points[i - 1][:2])).length
        rows.append((far, [bm.verts.new((p[0] - d.y * s, p[1] + d.x * s, z + i * 1e-5)) for s in (-width / 2, width / 2)]))
    for (fa, a), (fb, b) in zip(rows, rows[1:]):
        face = bm.faces.new((a[0], b[0], b[1], a[1]))
        for loop, at in zip(face.loops, ((fa, 0), (fb, 0), (fb, width), (fa, width))):
            loop[uv].uv = at
    data = bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    return add(name, data, mat)


def sky():
    scene.world = bpy.data.worlds.new("night")
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    back = tree.nodes["Background"]
    coord = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(coord.outputs["Generated"], split.inputs[0])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    tree.links.new(split.outputs[2], ramp.inputs[0])
    for at, rgb in ((0.0, (0.022, 0.075, 0.21)), (0.45, (0.017, 0.062, 0.215)), (1.0, (0.007, 0.028, 0.125))):
        stop = ramp.color_ramp.elements.new(at) if at not in (0.0, 1.0) else ramp.color_ramp.elements[0 if at == 0 else -1]
        stop.color = (*rgb, 1)
    cloud = tree.nodes.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 2.3
    cloud.inputs["Detail"].default_value = 5
    tree.links.new(coord.outputs["Generated"], cloud.inputs["Vector"])
    bright = tree.nodes.new("ShaderNodeMapRange")
    tree.links.new(cloud.outputs["Fac"], bright.inputs[0])
    for i, v in zip((1, 2, 3, 4), (0.36, 0.68, 0.55, 2.1)):
        bright.inputs[i].default_value = v
    tree.links.new(ramp.outputs[0], back.inputs[0])
    tree.links.new(bright.outputs[0], back.inputs[1])
    moon = bpy.data.lights.new("moon", "SUN")
    moon.color = MOON
    moon.energy = 0.36
    moon.angle = math.radians(2.0)
    thing = add("moon", moon)
    # high at the far left corner, so roofs and rails get a cold edge in both views
    thing.rotation_euler = Vector((0.62, -0.52, -0.72)).to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------- houses

SIDES = {"+x": (0, 1, 1, 0), "-x": (0, -1, -1, 0), "+y": (-1, 0, 0, 1), "-y": (1, 0, 0, -1)}


def window(side, out_at, u, v, w, h, mat=None, bars=(1, 1), arch=False, frame=IRON, sill=True, spill=0.0):
    """A lit window on one wall. `u` runs to the right as you look at the wall, `v` is its lower edge."""
    angle = {"+x": 0, "+y": 90, "-x": 180, "-y": -90}[side]
    with group("window", faces=angle):
        a, b = -w / 2, w / 2
        shape = ([(a, 0), (b, 0), (b, h - w / 2)] + arc(0, h - w / 2, w / 2, 0, math.pi, 10)[1:]) if arch else [(a, 0), (b, 0), (b, h), (a, h)]
        with group("upright", (out_at, u, v)) as g:
            g.rotation_euler = (Q, 0, Q)
            f = 0.022
            grown = [((p[0]) * (1 + 2 * f / w), -f + p[1] * (1 + 2 * f / h)) for p in shape]
            plate("frame", [grown], (-0.01, 0.012), frame, 0.004)
            plate("glass", [shape], (0.0, 0.017), mat or WINDOW, 0.002)
            for i in range(1, bars[0] + 1):
                x = a + w * i / (bars[0] + 1)
                box("bar", mid(0.013, x), (0, h), (0.012, 0.026), frame, 0)
            for i in range(1, bars[1] + 1):
                box("bar", (a, b), mid(0.013, h * i / (bars[1] + 1)), (0.012, 0.026), frame, 0)
            if sill:
                box("sill", (a - 0.035, b + 0.035), (-0.05, -0.02), (0, 0.055), COPING, 0.006)
        if spill:
            light((out_at + 0.06, u, v + h * 0.55), WARM, spill, kind="AREA", to=(1, 0, -0.55), size=(w, h * 0.8))


def roof(length, depth, eave, peak, mat, over=0.07, thick=0.045, gap=0.0):
    """A steep roof whose ridge runs along x."""
    rise, run = peak - eave, depth / 2
    slope = math.atan2(rise, run)
    long = math.hypot(rise, run) + over
    for side in (-1, 1):
        with group("slope", (0, 0, peak), 0 if side < 0 else 180) as g:
            with group("tilt") as t:
                t.rotation_euler = (slope, 0, 0)
                box("slates", (-length / 2 - over, length / 2 + over), (-long, 0.0), (0, thick), mat, 0.008)
    wire("ridge", [(-length / 2 - over, 0, peak + thick * 1.1), (length / 2 + over, 0, peak + thick * 1.1)], 0.028, IRON)


def gable(length, depth, eave, peak, mat):
    """A house body with its ridge along x."""
    x, y = length / 2, depth / 2
    verts = [(a, b, 0) for a in (-x, x) for b in (-y, y)] + [(a, b, eave) for a in (-x, x) for b in (-y, y)] + [(-x, 0, peak), (x, 0, peak)]
    hull("house", verts, [(0, 2, 3, 1), (0, 1, 5, 8, 4), (2, 6, 9, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 8, 9, 6), (5, 7, 9, 8)], mat, 0.01)


def dormer(x, y, z, w=0.2, h=0.2, mat=None):
    with group("dormer", (x, y, z), -90):
        box("cheeks", (-0.16, 0.05), mid(w), (-0.05, h), IRON, 0.006)
        window("+x", 0.05, 0, 0.02, w * 0.72, h * 0.8, mat, (1, 0), sill=False)
        box("lid", (-0.18, 0.09), mid(w + 0.08), (h, h + 0.03), IRON, 0.008)


def lantern_box(at, rgb=WARM, watts=3.0, size=0.07, spread=0.4):
    """A small square lantern on a bracket."""
    x, y, z = at
    with group("lantern", at):
        box("glass", mid(size), mid(size), mid(size * 1.3), bulb_paint(rgb, 14), 0.004).visible_shadow = False
        box("cap", mid(size * 1.5), mid(size * 1.5), (size * 0.65, size * 0.95), IRON, 0.004, 0.4)
        light((0, 0, 0), rgb, watts, size * 0.6)
        halo((0, 0, 0), spread, rgb, 0.8)


def bakery():
    """Two narrow houses with one shop front. The oven is the warmest thing on land."""
    with group("bakery", (-5.75, -1.0, 0)):
        for y, wall, slate, eave, peak in ((-0.43, PLASTER, SLATE_WARM, 0.90, 1.50), (0.43, PLUM, SLATE, 0.76, 1.36)):
            with group("half", (0, y, 0)):
                gable(1.04, 0.80, eave, peak, wall)
                roof(1.04, 0.80, eave, peak, slate)
                window("+x", 0.52, 0, 0.93 if y < 0 else 0.80, 0.17, 0.27, WINDOW, (1, 1), True)
                window("-x", 0.52, 0, 0.80, 0.17, 0.25, WINDOW_DIM)
        window("+x", 0.52, -0.52, 0.10, 0.46, 0.44, WINDOW_GOLD, (3, 1), spill=5)
        window("+x", 0.52, 0.52, 0.10, 0.40, 0.42, WINDOW_GOLD, (2, 1), spill=4)
        window("+x", 0.52, 0.0, 0.0, 0.26, 0.50, WINDOW_GOLD, (0, 0), True, sill=False, spill=3)
        window("-y", 0.83, -0.26, 0.46, 0.18, 0.27, WINDOW, spill=1.2)
        window("-y", 0.83, 0.24, 0.46, 0.18, 0.27, WINDOW, spill=1.2)
        window("-y", 0.83, 0.02, 0.0, 0.22, 0.34, WINDOW_DIM, (0, 0), True, sill=False)
        for i, y in enumerate([k * 0.155 - 0.775 for k in range(11)]):
            with group("awning", (0.53, y, 0.66)) as g:
                g.rotation_euler = (0, 0.50, 0)
                box("stripe", (0, 0.30), mid(0.153), (0, 0.022), CREAM if i % 2 else TRAM_RED, 0.004)
        with group("chimney", (-0.22, -0.18, 0)):
            box("stack", mid(0.20), mid(0.20), (0.9, 1.62), STONE, 0.012)
            box("pot", mid(0.15), mid(0.15), (1.62, 1.68), bulb_paint(AMBER, 5), 0.01)
            halo((0, 0, 1.74), 0.34, AMBER, 0.5)
        lantern_box((0.68, 0.0, 0.82), WARM, 4)


def station():
    """A glass hall: a lantern the size of a house."""
    with group("station", (-2.9, -1.75, 0)):
        box("plinth", mid(1.0), mid(0.7), (0, 0.10), COPING, 0.015)
        box("hall", mid(0.90), mid(0.60), (0.10, 0.70), WINDOW_GOLD, 0.0)
        for x in (-0.45, -0.225, 0, 0.225, 0.45):
            for y in (-0.30, 0.30):
                box("rib", mid(0.030, x), mid(0.030, y), (0.10, 0.72), COPPER, 0.004)
        for y in (-0.15, 0.0, 0.15):
            for x in (-0.45, 0.45):
                box("rib", mid(0.030, x), mid(0.030, y), (0.10, 0.72), COPPER, 0.004)
        for z in (0.26, 0.55):
            for y in (-0.302, 0.302):
                box("rail", mid(0.92), mid(0.022, y), mid(0.024, z), COPPER, 0)
            for x in (-0.452, 0.452):
                box("rail", mid(0.022, x), mid(0.62), mid(0.024, z), COPPER, 0)
        a, b, c, d = 0.56, 0.41, 0.30, 0.15
        hull("roof", [(-a, -b, 0.71), (a, -b, 0.71), (a, b, 0.71), (-a, b, 0.71), (-c, -d, 0.88), (c, -d, 0.88), (c, d, 0.88), (-c, d, 0.88)],
             [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], COPPER, 0.01)
        box("skylight", mid(0.56), mid(0.27), (0.88, 0.955), WINDOW_GOLD, 0.0)
        for x in (-0.28, -0.14, 0, 0.14, 0.28):
            box("rib", mid(0.02, x), mid(0.28), (0.88, 0.96), COPPER, 0)
        box("lid", mid(0.64), mid(0.34), (0.955, 0.985), COPPER, 0.008)
        light((0, -0.42, 0.42), GOLD, 5, kind="AREA", to=(0, -1, -0.6), size=(0.9, 0.5))
        light((0, 0.42, 0.42), GOLD, 6, kind="AREA", to=(0, 1, -0.6), size=(0.9, 0.5))
        light((0.56, 0, 0.42), GOLD, 4, kind="AREA", to=(1, 0, -0.6), size=(0.6, 0.5))
        halo((0, 0, 0.62), 1.25, WARM, 0.28)


def boat_house():
    with group("boat house", (2.95, 2.95, 0), -90):
        gable(0.78, 0.96, 0.55, 1.0, SAGE)
        roof(0.78, 0.96, 0.55, 1.0, SLATE)
        window("+x", 0.39, 0, 0.0, 0.52, 0.56, WINDOW_GOLD, (3, 1), True, sill=False, spill=6)
        window("+y", 0.48, 0.0, 0.18, 0.26, 0.22, WINDOW, spill=1.5)
        window("-y", 0.48, 0.0, 0.18, 0.26, 0.22, WINDOW, spill=1.5)


def harbour_light(turn):
    x, y = 0.1, -3.0
    with group("harbour light", (x, y, 0)):
        lathe("tower", [(0, 0), (0.25, 0), (0.25, 0.09), (0.215, 0.11), (0.20, 0.30), (0.172, 0.86), (0.172, 0.90), (0, 0.90)], CHALK)
        lathe("band", [(0.2025, 0.32), (0.2045, 0.33), (0.1905, 0.56), (0.188, 0.57)], NAVY)
        lathe("gallery", [(0, 0.88), (0.235, 0.90), (0.25, 0.92), (0.25, 0.945), (0, 0.945)], IRON)
        wire("rail", [(0.238 * math.cos(a), 0.238 * math.sin(a), 1.03) for a in [TAU * i / 40 for i in range(40)]], 0.007, IRON, True)
        for i in range(10):
            a = TAU * i / 10
            wire("post", [(0.238 * math.cos(a), 0.238 * math.sin(a), 0.94), (0.238 * math.cos(a), 0.238 * math.sin(a), 1.03)], 0.005, IRON)
        drum("glass", 0.115, (0.945, 1.20), bulb_paint((1.0, 0.80, 0.50), 12)).visible_shadow = False
        for i in range(8):
            a = TAU * i / 8
            wire("bar", [(0.12 * math.cos(a), 0.12 * math.sin(a), 0.94), (0.12 * math.cos(a), 0.12 * math.sin(a), 1.21)], 0.007, IRON)
        lathe("cap", [(0, 1.20), (0.175, 1.20), (0.165, 1.225), (0.07, 1.33), (0.03, 1.36), (0, 1.40)], COPPER)
        light((0, 0, 1.08), (1.0, 0.72, 0.40), 9, 0.08)
        halo((0, 0, 1.08), 1.0, (1.0, 0.70, 0.38), 1.1)
        window("-y", 0.202, 0, 0.0, 0.13, 0.24, WINDOW, (0, 0), True, sill=False)
        window("+x", 0.185, 0, 0.40, 0.08, 0.12, WINDOW, (0, 0), sill=False)
        window("-y", 0.180, 0, 0.62, 0.08, 0.12, WINDOW, (0, 0), sill=False)
        for flip, long, power in ((0, 8.2, 0.30), (180, 4.0, 0.16)):
            a = math.radians(turn + flip)
            way = (math.cos(a), math.sin(a), -0.045)
            beam((0.10 * way[0], 0.10 * way[1], 1.08), way, long, 0.07, long * 0.095, (1.0, 0.86, 0.66), power)
            light((0.14 * way[0], 0.14 * way[1], 1.08), (1.0, 0.80, 0.52), 160, 0.05, "SPOT", (way[0], way[1], -0.12), 13, 0.8)


def hotel():
    """Three rows of lit rooms, and the terrace where nobody sits after rain."""
    with group("hotel", (4.2, -2.65, 0)):
        x, y = 0.56, 0.51
        box("body", mid(2 * x), mid(2 * y), (0, 0.80), PLASTER, 0.012)
        box("base", mid(2 * x + 0.05), mid(2 * y + 0.05), (0, 0.07), COPING, 0.01)
        box("belt", mid(2 * x + 0.05), mid(2 * y + 0.05), (0.375, 0.405), COPING, 0.006)
        box("cornice", mid(2 * x + 0.12), mid(2 * y + 0.12), (0.775, 0.83), COPING, 0.012)
        a, b, c, d = x + 0.045, y + 0.045, x - 0.12, y - 0.12
        hull("mansard", [(-a, -b, 0.825), (a, -b, 0.825), (a, b, 0.825), (-a, b, 0.825), (-c, -d, 1.15), (c, -d, 1.15), (c, d, 1.15), (-c, d, 1.15)],
             [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], SLATE_WARM, 0.012)
        box("roof edge", mid(2 * c + 0.05), mid(2 * d + 0.05), (1.14, 1.175), IRON, 0.008)
        dark = {("-y", 1, 0.47), ("+x", 0, 0.47), ("+x", 2, 0.12)}
        for side, wide, reach in (("-y", 2 * x, y), ("+x", 2 * y, x), ("-x", 2 * y, x), ("+y", 2 * x, y)):
            for i in range(4):
                u = (i - 1.5) * wide / 4.25
                for v in (0.12, 0.47):
                    if v == 0.12 and i == 2 and side == "-y":
                        window(side, reach, u - 0.12, 0.0, 0.26, 0.34, WINDOW_GOLD, (1, 0), True, sill=False, spill=3)
                        continue
                    if v == 0.12 and i == 1 and side == "-y":
                        continue
                    window(side, reach, u, v, 0.135, 0.22, WINDOW_DIM if (side, i, v) in dark else WINDOW, (1, 1), spill=0.5 if side in ("-y", "+x") else 0)
            for i in range(3):
                with group("dormers", faces={"+x": 0, "+y": 90, "-x": 180, "-y": -90}[side]):
                    with group("one", (reach - 0.035, (i - 1) * wide / 3.4, 0.86)):
                        box("cheeks", (-0.14, 0.035), mid(0.16), (0, 0.19), IRON, 0.004)
                        window("+x", 0.035, 0, 0.02, 0.11, 0.15, WINDOW if i != 1 else WINDOW_DIM, (1, 0), sill=False)
                        box("lid", (-0.16, 0.06), mid(0.20), (0.19, 0.212), IRON, 0.004)
        # a new moon in glass tube is the hotel's sign
        with group("moon sign", (0.0, -0.1, 1.17), -35) as g:
            curve = arc(0, 0.17, 0.155, math.radians(50), math.radians(310), 30) + arc(0.075, 0.17, 0.125, math.radians(292), math.radians(68), 30)
            wire("tube", [(0, p, q) for p, q in curve], 0.013, bulb_paint((1.0, 0.30, 0.34), 16), True)
            wire("prop", [(-0.02, 0, 0), (-0.02, 0, 0.05)], 0.01, IRON)
            halo((0, 0, 0.17), 0.55, (1.0, 0.26, 0.30), 0.55)
            light((0.1, 0, 0.17), (1.0, 0.30, 0.34), 1.2, 0.1)


# ---------------------------------------------------------------- the seven parts that move


def tram():
    place = moment["tram"]
    with group("tram", place["at"], place["faces"]):
        for x in (-0.62, 0.62):
            box("truck", mid(0.42, x), mid(0.68), (0.03, 0.17), IRON, 0.02)
        plate("skirt", [rrect((-0.98, 0.98), (-0.47, 0.47), 0.26, 10)], (0.10, 0.20), IRON, 0.02)
        plate("body", [rrect((-0.98, 0.98), (-0.48, 0.48), 0.27, 10)], (0.17, 0.50), TRAM_RED, 0.03, 4)
        plate("line", [rrect((-0.99, 0.99), (-0.49, 0.49), 0.28, 10)], (0.46, 0.50), CREAM, 0.01)
        plate("glass", [rrect((-0.95, 0.95), (-0.45, 0.45), 0.25, 10)], (0.48, 0.80), CABIN, 0.002)
        outline = rrect((-0.965, 0.965), (-0.465, 0.465), 0.26, 10)
        for x in (-0.70, -0.42, -0.14, 0.14, 0.42, 0.70):
            for y in (-0.462, 0.462):
                box("pillar", mid(0.045, x), mid(0.03, y), (0.48, 0.82), TRAM_RED, 0.006)
        for x in (-0.955, 0.955):
            for y in (-0.16, 0.16):
                box("pillar", mid(0.03, x), mid(0.035, y), (0.48, 0.82), TRAM_RED, 0.006)
        for x, side in ((-0.56, -1), (-0.28, 1), (0.02, -1), (0.27, 1), (0.55, -1), (-0.55, 1), (-0.30, -1)):
            y = side * 0.452
            ball("head", 0.056, (x, y, 0.655), SHADE)
            box("coat", mid(0.13, x), mid(0.012, y), (0.48, 0.61), SHADE, 0.0, 0.7)
        plate("cornice", [rrect((-1.0, 1.0), (-0.5, 0.5), 0.29, 10)], (0.80, 0.86), CREAM, 0.02, 3)
        plate("roof", [rrect((-0.95, 0.95), (-0.45, 0.45), 0.26, 10)], (0.85, 0.94), TRAM_RED, 0.04, 4)
        plate("clerestory", [rrect((-0.68, 0.68), (-0.20, 0.20), 0.12, 8)], (0.93, 1.04), WINDOW_GOLD, 0.002)
        for x in (-0.48, -0.24, 0, 0.24, 0.48):
            box("rib", mid(0.03, x), mid(0.41), (0.93, 1.045), TRAM_RED, 0)
        plate("top", [rrect((-0.73, 0.73), (-0.25, 0.25), 0.15, 8)], (1.035, 1.10), TRAM_RED, 0.03, 4)
        # a string of bulbs round the roof
        n = len(outline)
        total = [0.0]
        for i in range(n):
            total.append(total[-1] + (Vector(outline[(i + 1) % n]) - Vector(outline[i])).length)
        for k in range(26):
            want = total[-1] * k / 26
            i = next(j for j in range(n) if total[j + 1] >= want)
            t = (want - total[i]) / max(total[i + 1] - total[i], 1e-6)
            p = Vector(outline[i]).lerp(Vector(outline[(i + 1) % n]), t)
            bead((p.x * 1.02, p.y * 1.02, 0.875), 0.019, GOLD, 16)
        for x in (-1, 1):
            drum("lamp rim", 0.105, (0, 0.05), BRASS, (x * 0.965, 0, 0.36), rot=(0, x * Q, 0))
        drum("headlamp", 0.085, (0, 0.065), bulb_paint((1.0, 0.86, 0.62), 40), (0.965, 0, 0.36), rot=(0, Q, 0))
        drum("tail lamp", 0.05, (0, 0.062), bulb_paint(RED, 9), (-0.965, 0, 0.36), rot=(0, -Q, 0))
        halo((1.03, 0, 0.36), 0.75, GOLD, 1.5)
        halo((-1.03, 0, 0.36), 0.3, RED, 0.8)
        light((1.06, 0, 0.36), (1.0, 0.82, 0.55), 70, 0.05, "SPOT", (1, 0, -0.10), 48, 0.7)
        beam((1.02, 0, 0.36), (1, 0, -0.05), 1.9, 0.07, 0.42, (1.0, 0.70, 0.36), 0.26)
        for side in (-1, 1):
            light((0, side * 0.56, 0.62), GOLD, 7, kind="AREA", to=(0, side, -0.7), size=(1.8, 0.3))
        halo((0, 0, 0.75), 1.45, WARM, 0.20)


def flour_cart():
    place = moment["flour"]
    with group("flour cart", place["at"], place["faces"]):
        for x in (-0.48, 0.48):
            box("truck", mid(0.34, x), mid(0.66), (0.03, 0.16), IRON, 0.02)
        box("frame", mid(1.56), mid(0.92), (0.13, 0.27), NAVY, 0.03)
        for y in (-0.445, 0.445):
            box("side", (-0.77, 0.46), mid(0.045, y), (0.25, 0.46), TEAL_PAINT, 0.012)
            box("side line", (-0.77, 0.46), mid(0.052, y), (0.43, 0.465), CREAM, 0.004)
        box("tail", (-0.79, -0.745), mid(0.93), (0.25, 0.46), TEAL_PAINT, 0.012)
        box("dash", (0.44, 0.50), mid(0.93), (0.25, 0.56), TEAL_PAINT, 0.015)
        plate("bonnet", [rrect((0.48, 0.79), (-0.34, 0.34), 0.12, 8)], (0.25, 0.46), TEAL_PAINT, 0.04, 4)
        for x, y, z, turn, k in ((-0.50, -0.20, 0.38, 8, 1), (-0.52, 0.21, 0.38, -6, 1), (0.02, -0.21, 0.38, -4, 1), (0.0, 0.21, 0.38, 7, 1), (-0.27, 0.0, 0.60, 84, 1.0)):
            sack((x, y, z), turn, k)
        # the cart's lantern hangs from a bow over the sacks
        bow = [(0, 0.44 * math.cos(a), 0.42 + 0.56 * math.sin(a)) for a in [math.pi * i / 24 for i in range(25)]]
        with group("bow", (0.30, 0, 0)):
            wire("hoop", bow, 0.020, BRASS)
        lantern_box((0.30, 0, 0.88), GOLD, 11, 0.105, 0.85)
        drum("lamp rim", 0.09, (0, 0.05), BRASS, (0.785, 0, 0.35), rot=(0, Q, 0))
        drum("headlamp", 0.072, (0, 0.06), bulb_paint((1.0, 0.86, 0.62), 40), (0.785, 0, 0.35), rot=(0, Q, 0))
        halo((0.85, 0, 0.35), 0.6, GOLD, 1.3)
        light((0.87, 0, 0.35), (1.0, 0.82, 0.55), 45, 0.05, "SPOT", (1, 0, -0.12), 50, 0.7)
        beam((0.84, 0, 0.35), (1, 0, -0.06), 1.6, 0.06, 0.38, (1.0, 0.70, 0.36), 0.26)


def sack(at, turn=0.0, k=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
    for v in bm.verts:
        p = v.co * 2
        q = Vector((p.x * math.sqrt(1 - p.y ** 2 / 2 * 0.62), p.y * math.sqrt(1 - p.x ** 2 / 2 * 0.62), p.z * math.sqrt(max(0, 1 - (p.x ** 2 + p.y ** 2) * 0.40))))
        crease = 1 - 0.18 * max(0, abs(p.x) - 0.72) / 0.28 * (1 - abs(p.y) * 0.3)
        v.co = (q.x * 0.255 * k, q.y * 0.185 * k * crease, q.z * 0.125 * k * crease)
    thing = finish(bm, "sack", LINEN, angle=60)
    thing.location = at
    thing.rotation_euler = (0, 0, math.radians(turn))


def boat():
    place = moment["boat"]
    with group("boat", place["at"], place["faces"]):
        bm = bmesh.new()
        rows = []
        cuts = 22
        for i in range(cuts + 1):
            t = i / cuts
            x = -0.88 + 1.77 * t
            bow = max(0.0, (t - 0.45) / 0.55)
            stern = max(0.0, (0.16 - t) / 0.16)
            half = 0.475 * (1 - bow ** 2.5) * (1 - 0.22 * stern ** 2) + 0.004
            deck = 0.30 + 0.17 * bow ** 2 + 0.05 * stern
            keel = -0.20 + 0.12 * bow ** 3
            rows.append([bm.verts.new((x + 0.02 * bow * s, y * half, z)) for s, y, z in
                         ((0, 0, keel), (0, 0.62, -0.10), (0.3, 0.90, 0.08), (1, 1.0, deck), (1, 0.90, deck), (1, 0.84, 0.20), (1, 0, 0.20))])
        for a, b in zip(rows, rows[1:]):
            for j in range(6):
                bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        bm.faces.new(rows[0])
        bmesh.ops.mirror(bm, geom=bm.faces[:] + bm.edges[:] + bm.verts[:], axis="Y", merge_dist=0.002)
        finish(bm, "hull", HULL, angle=40)
        for side in (-1, 1):
            rail = []
            for i in range(cuts + 1):
                t = i / cuts
                bow, stern = max(0.0, (t - 0.45) / 0.55), max(0.0, (0.16 - t) / 0.16)
                rail.append((-0.88 + 1.77 * t + 0.02 * bow, side * (0.475 * (1 - bow ** 2.5) * (1 - 0.22 * stern ** 2) + 0.0), 0.31 + 0.17 * bow ** 2 + 0.05 * stern))
            wire("gunwale", rail, 0.024, CREAM)
        box("deck", (-0.78, 0.55), mid(0.72), (0.17, 0.215), TIMBER, 0.01)
        with group("wheelhouse", (0.14, 0, 0.21)):
            box("house", mid(0.40), mid(0.50), (0, 0.46), CREAM, 0.015)
            for side, reach, wide in (("+x", 0.20, 0.40), ("+y", 0.25, 0.30), ("-y", 0.25, 0.30), ("-x", 0.20, 0.36)):
                window(side, reach, 0, 0.20, wide, 0.19, WINDOW_GOLD, (1, 0), frame=TIMBER, sill=False, spill=2.0)
            box("lid", mid(0.52), mid(0.62), (0.46, 0.51), OCHRE, 0.018)
        drum("funnel", 0.075, (0.70, 0.93), OCHRE, (0.02, 0, 0), top=0.082)
        drum("funnel ring", 0.086, (0.86, 0.90), IRON, (0.02, 0, 0))
        wire("mast", [(0.42, 0, 0.2), (0.40, 0, 1.16)], 0.018, TIMBER)
        lamp((0.40, 0, 1.17), (0.80, 0.95, 1.0), 3, 0.036, 0.42, 1.0)
        wire("stay", [(0.40, 0, 1.13), (0.87, 0, 0.50)], 0.005, IRON)
        wire("stay", [(0.40, 0, 1.13), (-0.84, 0, 0.36)], 0.005, IRON)
        for i in range(1, 6):
            t = i / 6
            bead((0.40 + 0.47 * t, 0, 1.13 - 0.63 * t - 0.03), 0.017, GOLD, 16)
        lamp((0.36, 0.30, 0.60), RED, 1.2, 0.030, 0.26, 0.9, 16)
        lamp((0.36, -0.30, 0.60), (0.05, 1.0, 0.35), 1.2, 0.030, 0.26, 0.8, 10)


def crate():
    with group("crate", moment["crane"]["crate"]):
        h = 0.285
        box("box", mid(0.53), mid(0.53), (0.02, 0.48), CRATE, 0.008)
        for x in (-h + 0.03, h - 0.03):
            for y in (-h + 0.03, h - 0.03):
                box("post", mid(0.07, x), mid(0.07, y), (0, 0.50), CREAM, 0.006)
        for z in (0.03, 0.47):
            for s in (-h + 0.02, h - 0.02):
                box("rail", mid(0.56), mid(0.04, s), mid(0.06, z), CREAM, 0.005)
                box("rail", mid(0.04, s), mid(0.56), mid(0.06, z), CREAM, 0.005)
        box("lid cross", mid(0.56), mid(0.07), (0.465, 0.50), CREAM, 0.005)


def bridge():
    plan = town["bridge"]
    hx, hy, _ = plan["hinge"]
    wide, across, high = plan["frame"]
    span = 1.5
    with group("bridge", (hx, hy, 0)):
        for side in (-1, 1):
            y = side * across / 2
            box("post", mid(0.17), mid(0.14, y), (0, high - 0.30), VERDIGRIS, 0.014)
            box("foot", mid(0.26), mid(0.20, y), (0, 0.14), COPING, 0.014)
            for z in (0.45, 0.85, 1.22):
                box("band", mid(0.19), mid(0.155, y), mid(0.035, z), BRASS, 0.005)
            lamp((0, y, high - 0.05), TEAL, 5, 0.062, 0.6, 1.0, 12)
            drum("cup", 0.05, (high - 0.30, high - 0.11), IRON, (0, y, 0), top=0.075)
        box("beam", mid(0.13), mid(across), (high - 0.40, high - 0.27), VERDIGRIS, 0.014)
        for k in range(5):
            bead((0.075, (k - 2) * 0.22, high - 0.335), 0.021, TEAL, 12)
            bead((-0.075, (k - 2) * 0.22, high - 0.335), 0.021, TEAL, 12)
        with group("leaf", (0, 0, 0), 0, moment["bridge"]):
            box("deck", (0.02, span - 0.01), mid(1.12), (-0.055, 0.012), TIMBER, 0.006)
            for i in range(11):
                box("plank", mid(0.115, 0.075 + i * 0.135), mid(1.10), (0.008, 0.016), TIMBER, 0.003)
            for y in (-0.3, 0.3):
                box("rail", (0.0, span), mid(0.052, y), (0.01, 0.034), STEEL, 0.004)
            for side in (-1, 1):
                box("edge", (0.0, span), mid(0.055, side * 0.575), (-0.075, 0.055), VERDIGRIS, 0.010)
                for i in range(9):
                    bead((0.09 + i * 0.165, side * 0.606, 0.0), 0.022, TEAL, 13)
                light((span / 2, side * 0.68, 0.02), TEAL, 2.2, kind="AREA", to=(0, side, -0.8), size=(1.4, 0.05))
        for side in (-1, 1):
            tilt = math.radians(moment["bridge"])
            a = Vector((-0.02, side * (across / 2 + 0.08), high - 0.14))
            b = Vector((math.cos(tilt) * span * 0.93, side * 0.6, math.sin(tilt) * span * 0.93 + 0.04))
            wire("chain", [a, b], 0.011, STEEL)
        halo((span / 2, -0.62, 0.0), 0.95, TEAL, 0.16)


def crane():
    plan = town["crane"]
    points = plan["swing"]["points"][0]
    reach = math.hypot(points[0] - plan["at"][0], points[1] - plan["at"][1])
    high = plan["height"]
    with group("crane", plan["at"]):
        box("plinth", mid(0.90), mid(0.90), (0, 0.12), COPING, 0.02)
    with group("crane turning", plan["at"], moment["crane"]["faces"]):
        drum("ring", 0.40, (0.12, 0.20), IRON)
        box("cab", (-0.40, 0.36), mid(0.70), (0.20, 0.74), OCHRE, 0.03)
        box("cab roof", (-0.44, 0.42), mid(0.78), (0.74, 0.80), IRON, 0.02)
        window("+x", 0.36, 0, 0.36, 0.52, 0.26, WINDOW_GOLD, (1, 0), sill=False, spill=3)
        window("-y", 0.35, 0.05, 0.36, 0.46, 0.26, WINDOW_GOLD, (1, 0), sill=False, spill=2)
        window("+y", 0.35, -0.05, 0.36, 0.46, 0.26, WINDOW_GOLD, (1, 0), sill=False)
        for x in (-0.16, 0.16):
            for y in (-0.16, 0.16):
                wire("leg", [(x, y, 0.78), (x * 0.62, y * 0.62, high - 0.06)], 0.024, OCHRE)
        for k in range(5):
            z0, z1 = 0.82 + k * 0.32, 0.82 + (k + 1) * 0.32
            w0, w1 = 0.16 * (1 - 0.38 * k / 5), 0.16 * (1 - 0.38 * (k + 1) / 5)
            for a, b in (((-w0, -w0), (w1, -w1)), ((w0, -w0), (w1, w1)), ((w0, w0), (-w1, w1)), ((-w0, w0), (-w1, -w1))):
                wire("brace", [(*a, z0), (*b, z1)], 0.012, OCHRE)
        top = high - 0.09
        for y in (-0.085, 0.085):
            wire("jib rail", [(-0.58, y, top - 0.06), (reach + 0.08, y * 0.55, top - 0.02)], 0.022, OCHRE)
        wire("jib top", [(-0.58, 0, top + 0.09), (reach + 0.04, 0, top + 0.05)], 0.022, OCHRE)
        n = 15
        for k in range(n):
            x0, x1 = -0.55 + (reach + 0.55) * k / n, -0.55 + (reach + 0.55) * (k + 1) / n
            for y in (-0.075, 0.075):
                wire("web", [(x0, y, top - 0.06), ((x0 + x1) / 2, 0, top + 0.08), (x1, y, top - 0.05)], 0.009, OCHRE)
        box("weight", (-0.66, -0.34), mid(0.34), (top - 0.26, top - 0.04), IRON, 0.02)
        for k in range(9):
            bead((0.18 + k * (reach - 0.25) / 8.5, 0, top - 0.105), 0.021, GOLD, 16)
        bead((0, 0, high + 0.06), 0.04, RED, 16)
        halo((0, 0, high + 0.06), 0.34, RED, 0.9)
        # the work lamp at the tip looks straight down at whatever the crane is about to touch
        drum("shade", 0.045, (top - 0.17, top - 0.07), IRON, (reach - 0.14, 0, 0), top=0.02)
        bead((reach - 0.14, 0, top - 0.18), 0.038, (0.95, 0.97, 1.0), 30)
        halo((reach - 0.14, 0, top - 0.19), 0.5, (1.0, 0.92, 0.78), 0.9)
        light((reach - 0.14, 0, top - 0.22), (1.0, 0.92, 0.78), 70, 0.04, "SPOT", (0, 0, -1), 42, 0.6)
        beam((reach - 0.14, 0, top - 0.20), (0, 0, -1), top + 0.1, 0.045, 0.62, (1.0, 0.92, 0.78), 0.34)
        wire("rope", [(reach, 0, top - 0.04), (reach, 0, 2.0)], 0.009, STEEL)
        ball("block", 0.055, (reach, 0, 1.98), IRON)
        wire("hook", [(reach, 0, 1.94)] + [(reach + 0.055 * math.sin(a), 0, 1.86 - 0.055 * math.cos(a) + 0.0) for a in [math.pi * (1 - i / 10 * 1.45) for i in range(11)]], 0.014, STEEL)


def mill():
    plan = town["mill"]
    with group("mill", plan["at"], plan["faces"] + 22.5):
        s = 8
        lathe("foot", [(0, 0), (0.79, 0), (0.77, 0.14), (0, 0.14)], COPING, seg=s)
        lathe("tower", [(0.72, 0.1), (0.665, 0.70), (0.52, 2.55), (0, 2.55)], PLASTER, seg=s)
        lathe("skirt", [(0.60, 0.70), (0.90, 0.74), (0.90, 0.79), (0.60, 0.80)], TIMBER, seg=s)
        for k in range(s):
            a, b = TAU * k / s, TAU * (k + 1) / s
            wire("rail", [(0.87 * math.cos(a), 0.87 * math.sin(a), 0.99), (0.87 * math.cos(b), 0.87 * math.sin(b), 0.99)], 0.014, TIMBER)
            wire("post", [(0.87 * math.cos(a), 0.87 * math.sin(a), 0.79), (0.87 * math.cos(a), 0.87 * math.sin(a), 0.99)], 0.014, TIMBER)
        lathe("collar", [(0.50, 2.50), (0.60, 2.54), (0.60, 2.60), (0.4, 2.62)], TIMBER, seg=s)
        lathe("cap", [(0.55, 2.58), (0.50, 2.78), (0.36, 2.95), (0.18, 3.04), (0.05, 3.07), (0, 3.12)], COPPER, seg=s * 2)
    for turn, v, size, mat in ((plan["faces"], 1.02, (0.20, 0.32), WINDOW), (plan["faces"] - 45, 1.15, (0.18, 0.28), WINDOW), (plan["faces"] + 45, 1.15, (0.18, 0.28), WINDOW),
                               (plan["faces"] - 45, 1.88, (0.14, 0.22), WINDOW), (plan["faces"] + 45, 1.88, (0.14, 0.22), WINDOW_DIM)):
        with group("mill window", plan["at"], turn):
            slant = 0.70 - 0.0905 * (v + size[1] / 2 - 0.1)
            window("+x", slant * math.cos(math.radians(22.5)) + 0.012, 0, v, size[0], size[1], mat, (1, 1), True, spill=1.2)
    for turn in (plan["faces"], plan["faces"] + 45, plan["faces"] - 45):
        with group("mill door", plan["at"], turn):
            if turn == plan["faces"]:
                window("+x", 0.655, 0, 0.12, 0.34, 0.50, WINDOW_GOLD, (1, 0), True, sill=False, spill=4)
            else:
                window("+x", 0.645, 0, 0.26, 0.16, 0.24, WINDOW, spill=1.5)
    hub = plan["hub"]
    with group("sails", hub, plan["faces"]):
        wire("axle", [(-0.5, 0, 0), (0.06, 0, 0)], 0.06, IRON)
        with group("sails turning", roll=moment["mill"]["turned"]):
            for q in range(4):
                with group("sail", roll=q * 90):
                    box("spar", mid(0.05), (0.05, 1.35), mid(0.055), TIMBER, 0.006)
                    box("canvas", mid(0.010), (0.27, 1.31), (0.03, 0.33), CANVAS, 0)
                    for y in (0.27, 0.53, 0.79, 1.05, 1.31):
                        box("lath", mid(0.03), mid(0.024, y), (0, 0.345), TIMBER, 0)
                    box("edge", mid(0.03), (0.26, 1.325), mid(0.026, 0.335), TIMBER, 0)
                    box("lath", mid(0.03), (0.26, 1.325), mid(0.014, 0.18), TIMBER, 0)
                    for k in range(5):
                        bead((0.035, 0.32 + k * 0.255, 0.0), 0.021, GOLD, 16)
                    halo((0, 0.82, 0.17), 0.62, WARM, 0.13)
            drum("boss", 0.10, (0, 0.09), BRASS, rot=(0, Q, 0))
            bead((0.11, 0, 0), 0.045, AMBER, 14)
        halo((0.12, 0, 0), 0.35, AMBER, 0.6)
        light((0.35, 0, 0), WARM, 5, 0.5)


def signal():
    plan = town["signal"]
    with group("signal", plan["at"], plan["faces"]):
        box("foot", mid(0.30), mid(0.30), (0, 0.10), COPING, 0.02)
        for k in range(9):
            box("post", mid(0.105), mid(0.105), (0.10 + k * 0.2222, 0.10 + (k + 1) * 0.2222), CHALK if k % 2 else IRON, 0.004)
        drum("cap", 0.085, (2.09, 2.13), IRON)
        lamp((0, 0, 2.17), GOLD, 5, 0.045, 0.42, 0.9)
        with group("arm", (0, -0.1, plan["height"] - 0.32), 0, moment["signal"]):
            tip = 1.1
            shape = [(-0.02, -0.105), (tip, -0.125), (tip - 0.10, 0), (tip, 0.125), (-0.02, 0.105)]
            with group("board") as g:
                g.rotation_euler = (Q, 0, 0)
                plate("frame", [shape], mid(0.050), IRON, 0.004)
                inner = [(0.03, -0.078), (tip - 0.055, -0.095), (tip - 0.135, 0), (tip - 0.055, 0.095), (0.03, 0.078)]
                plate("glass", [inner], mid(0.060), RED_GLASS, 0.001)
                box("stripe", mid(0.075, 0.74), mid(0.19), mid(0.064), bulb_paint((1.0, 0.80, 0.55), 6), 0)
            drum("pivot", 0.10, mid(0.12), BRASS, rot=(Q, 0, 0))
            halo((0.62, 0, 0), 0.85, RED, 0.34)
            for y in (-0.12, 0.12):
                light((0.6, y, 0), RED, 5, kind="AREA", to=(0, y, -0.06), size=(1.0, 0.2))


# ---------------------------------------------------------------- small things on the quay and out at sea


def street_lamp(x, y, high=0.86, rgb=WARM, watts=14.0):
    with group("street lamp", (x, y, 0)):
        lathe("post", [(0, 0), (0.055, 0), (0.05, 0.06), (0.024, 0.11), (0.016, high - 0.10), (0.03, high - 0.08), (0, high - 0.08)], IRON, seg=12)
        lathe("glass", [(0, high - 0.08), (0.032, high - 0.08), (0.056, high + 0.03), (0, high + 0.03)], bulb_paint(rgb, 13), seg=6).visible_shadow = False
        lathe("cap", [(0, high + 0.03), (0.075, high + 0.03), (0.03, high + 0.075), (0, high + 0.10)], IRON, seg=6)
        light((0, 0, high - 0.03), rgb, watts, 0.05)
        halo((0, 0, high - 0.02), 0.55, rgb, 0.55)


def quay_things():
    for x, y in ((-5.0, -3.18), (-2.35, -3.22), (-6.25, 0.55), (0.24, 0.62), (-3.0, 0.32), (2.36, -2.55), (2.38, 1.10), (4.93, 0.55), (-3.55, 3.12)):
        street_lamp(x, y)
    for x, y in ((0.38, -2.2), (0.38, 1.4), (2.22, -1.75), (2.22, 1.0), (2.22, 2.6)):
        lathe("bollard", [(0, 0), (0.075, 0), (0.05, 0.06), (0.05, 0.13), (0.085, 0.16), (0.07, 0.20), (0, 0.21)], IRON, (x, y, 0), 16)
    for x, y, r, h in ((-0.42, 2.55, 0.12, 0.27), (-0.20, 2.80, 0.12, 0.27), (-0.16, 2.48, 0.11, 0.25), (3.05, 1.95, 0.11, 0.25)):
        lathe("barrel", [(0, 0), (r * 0.82, 0), (r, h / 2), (r * 0.82, h), (r * 0.7, h), (r * 0.7, h - 0.02), (0, h - 0.02)], TIMBER, (x, y, 0), 20)
    for x, y, a, s in ((3.0, 0.75, 20, 0.30), (3.32, 0.92, -12, 0.24), (3.05, 0.42, 45, 0.2)):
        with group("goods", (x, y, 0), a):
            box("box", mid(s), mid(s), (0, s * 0.8), CRATE, 0.008)
    for x, y, a, coat, rgb in ((-3.35, -0.05, 30, NAVY, OCHRE), (-2.35, 0.55, -60, IRON, TRAM_RED), (3.45, -1.62, 200, PLUM, VERDIGRIS)):
        with group("walker", (x, y, 0), a):
            lathe("coat", [(0, 0), (0.07, 0), (0.055, 0.12), (0.035, 0.20), (0, 0.21)], coat, seg=14)
            lathe("umbrella", [(0, 0.245), (0.15, 0.235), (0.14, 0.265), (0.08, 0.315), (0, 0.335)], rgb, seg=8)


def rowing_boat(x, y, faces, long=1.5, rgb=WARM, watts=5, lit=True):
    with group("rowing boat", (x, y, SEA), faces):
        k = long / 2
        shape = [(k * math.cos(a) if math.cos(a) < 0 else k * 1.12 * math.cos(a), 0.30 * long / 1.5 * math.sin(a) * (1 - 0.25 * max(0, math.cos(a)))) for a in [TAU * i / 40 for i in range(40)]]
        inner = [(p * 0.86, q * 0.80) for p, q in shape]
        plate("sides", [shape, inner], (-0.05, 0.16), TIMBER, 0.02)
        plate("floor", [inner], (-0.05, 0.03), TIMBER, 0.002)
        for p in (-0.32, 0.12):
            box("seat", mid(0.13, p * long), mid(0.44 * long / 1.5), (0.09, 0.12), CRATE, 0.006)
        if lit:
            wire("pole", [(-k * 0.80, 0, 0.1), (-k * 0.86, 0, 0.60)], 0.014, IRON)
            lantern_box((-k * 0.86, 0, 0.64), rgb, watts, 0.075, 0.6)


def buoy(x, y, rgb):
    with group("buoy", (x, y, SEA)) as g:
        g.rotation_euler = (0.08, -0.06, 0)
        lathe("float", [(0, -0.1), (0.24, -0.08), (0.27, 0.03), (0.20, 0.10), (0.05, 0.42), (0, 0.42)], IRON, seg=20)
        lamp((0, 0, 0.47), rgb, 5, 0.045, 0.5, 1.0, 16)


def far_shore():
    """The other side of the harbour: dark houses in the mist, a few people still awake."""
    n = Nodes("far houses")
    n.set(base=(0.012, 0.022, 0.045), rough=0.6)
    n.fog(FOG_FROM, 0.045)
    lit = glow("far window", (1.0, 0.36, 0.07), 0.42, 1.6)
    rng = random.Random(5)
    for centre in ((0.0, 0.0),):
        a = 52.0
        while a < 208:
            wide = rng.uniform(1.0, 1.9)
            r = 15.6 + 1.2 * math.sin(a * 0.11)
            if 113 < a < 119 or 160 < a < 163:
                a += 3
                continue
            high, deep = rng.uniform(0.7, 1.7), 1.6
            with group("far house", (centre[0] + r * math.cos(math.radians(a)), centre[1] + r * math.sin(math.radians(a)), SEA), a + 180):
                box("quay", (-deep, 0.5), mid(wide + 0.5), (-0.4, 0.28), n.mat, 0)
                verts = [(p, q, 0.25) for p in (-deep, 0) for q in (-wide / 2, wide / 2)] + [(p, q, 0.25 + high) for p in (-deep, 0) for q in (-wide / 2, wide / 2)]
                verts += [(-deep, 0, 0.25 + high + wide * 0.45), (0, 0, 0.25 + high + wide * 0.45)]
                hull("house", verts, [(0, 2, 3, 1), (0, 1, 5, 8, 4), (2, 6, 9, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 8, 9, 6), (5, 7, 9, 8)], n.mat)
                for z in [0.5 + 0.48 * k for k in range(int(high / 0.45))]:
                    for q in [(k + 0.5) * wide / 3 - wide / 2 for k in range(3)]:
                        if rng.random() < 0.30:
                            box("light", (0.0, 0.02), mid(0.10, q), (z, z + 0.16), lit, 0)
            a += math.degrees((wide + rng.uniform(0.02, 0.2)) / r)


def key():
    """The key that winds the town. It stands in the harbour, and the water draws its lower half."""
    x, y, _ = town["key"]["at"]
    with group("key", (x, y, 0.03), 0, 0, 42):
        drum("collar", 0.17, (-0.02, 0.10), BRASS, rot=(0, Q, 0))
        drum("shaft", 0.075, (0, 0.42), BRASS, rot=(0, Q, 0))
        for s in (-1, 1):
            ring = [(0.60 + 0.25 * math.cos(a), s * 0.34 + 0.29 * math.sin(a), 0) for a in [TAU * i / 48 for i in range(48)]]
            thing = wire("bow", ring, 0.075, BRASS, True, 6)
        ball("heart", 0.12, (0.50, 0, 0), BRASS)
    with group("key lamp", (x, y + 0.02, 0)):
        wire("arm", [(-0.10, 0, 0.0), (-0.10, 0, 0.52), (0.0, 0, 0.60), (0.24, 0, 0.60)], 0.016, IRON)
        lantern_box((0.24, 0, 0.50), WARM, 7, 0.08, 0.42)


# ---------------------------------------------------------------- the clock house, with the dial and the one screw


def clock_house(at, faces):
    """The dial is the face of a clock house standing in the harbour. Its amber glass is the largest lamp in the town."""
    glass = Nodes("dial glass")
    split = glass.new("ShaderNodeSeparateXYZ")
    glass.link(glass.coords(), split.inputs[0])
    x, y = split.outputs[0], split.outputs[1]
    far = glass.math("SQRT", glass.math("ADD", glass.math("MULTIPLY", x, x), glass.math("MULTIPLY", y, y)))
    warm = glass.smooth(far, 0.0, 1.22, (1.0, 0.0))
    # what has already run glows deeper: clockwise from the top to the hand
    turn = glass.math("DIVIDE", glass.math("ARCTAN2", glass.math("MULTIPLY", x, -1.0), glass.math("MULTIPLY", y, -1.0)), TAU)
    past = glass.math("LESS_THAN", glass.math("ADD", turn, 0.5), NOW / 20)
    band = glass.math("MULTIPLY", glass.math("GREATER_THAN", far, 0.80), glass.math("LESS_THAN", far, 0.985))
    heart = glass.mix(warm, (0.62, 0.115, 0.004), (1.42, 0.62, 0.075))
    lit = glass.mix(glass.math("MULTIPLY", past, band), heart, (0.60, 0.030, 0.003))
    stain = glass.smooth(glass.noise(1.7, 3), 0.3, 0.7, (0.85, 1.08))
    glass.set(base=(0.02, 0.01, 0.0), rough=0.12, glow_rgb=lit, glow=glass.math("MULTIPLY", stain, shining(glass, 1.0, 4.2)))
    with group("clock house", (at[0], at[1], SEA), faces):
        # local -y looks at the player
        r, mid_z = 1.16, 1.50
        with group("face", (0, 0, mid_z)) as g:
            g.rotation_euler = (math.radians(74), 0, 0)
            drum("case", r + 0.17, (-0.62, 0.02), IRON, seg=96, bevel=0.05)
            lathe("bezel", [(r + 0.17, -0.05), (r + 0.17, 0.05), (r + 0.11, 0.11), (r + 0.02, 0.09), (r, 0.0)], GILT, seg=128)
            for i in range(72):
                a = TAU * i / 72
                with group("grip", (0, 0, 0), math.degrees(a)):
                    box("tooth", (r + 0.14, r + 0.205), mid(0.052), (-0.13, 0.05), GILT, 0.014)
            plate("dial", [circle(0, 0, r + 0.01, 128)], (0.0, 0.024), glass.mat, 0.002)
            for i in range(100):
                a = Q - TAU * i / 100
                whole = i % 25 == 0
                five = i % 5 == 0
                r0, r1, w = (0.80, 0.985, 0.052) if whole else (0.86, 0.985, 0.026) if five else (0.945, 0.985, 0.012)
                with group("mark", (0, 0, 0.02), math.degrees(a)):
                    box("mark", (r0 * r, r1 * r), mid(w), (0, 0.02), IRON, 0.003)
            for r0 in (0.80, 0.985):
                wire("ring", [(r0 * r * math.cos(a), r0 * r * math.sin(a), 0.03) for a in [TAU * i / 128 for i in range(128)]], 0.011, IRON, True)
            for text, a in (("0", 90), ("5", 0), ("10", 270), ("15", 180)):
                number(text, 0.30, 0.045, 0.027, IRON, (0.60 * r * math.cos(math.radians(a)), 0.60 * r * math.sin(math.radians(a))))
            # the moment of the accident is a red jewel in the rim
            a = Q - TAU * CRASH / 20
            bead((1.045 * r * math.cos(a), 1.045 * r * math.sin(a), 0.11), 0.065, RED, 18)
            halo((1.045 * r * math.cos(a), 1.045 * r * math.sin(a), 0.14), 0.42, RED, 0.9)
            with group("hand", (0, 0, 0.075), math.degrees(Q - TAU * NOW / 20)):
                plate("hand", [[(-0.30, -0.035), (0.50, -0.035), (0.62, -0.085), (0.90, 0.0), (0.62, 0.085), (0.50, 0.035), (-0.30, 0.035)]], (0, 0.035), INK, 0.008)
                plate("tail", [circle(-0.34, 0, 0.10, 32)], (0, 0.035), INK, 0.008)
                drum("pin", 0.075, (0.0, 0.07), BRASS)
            light((0, 0, 0.30), AMBER, 26, kind="AREA", to=(0, 0, 1), size=(1.9, 1.9))
            halo((0, 0, -0.75), 3.0, AMBER, 0.34)
            for a in (0.5, 2.6, 4.7):
                light((1.9 * math.cos(a), 1.9 * math.sin(a), 0.9), WARM, 9, 0.3).visible_glossy = False
        with group("pier", (0, 0.34, 0)):
            lathe("pier", [(0, -0.6), (1.28, -0.6), (1.24, 0.02), (1.28, 0.03), (1.28, 0.11), (1.22, 0.14), (0.90, 0.14), (0.86, 0.26), (0, 0.26)], COPING, seg=32)
        for s in (-1, 1):
            drum("lamp foot", 0.05, (0.13, 0.20), IRON, at=(s * 1.02, -0.36, 0))
            lamp((s * 1.02, -0.36, 0.25), WARM, 2.5, 0.062, 0.34)
    return None


def screw(at, k=1.0, lean=(0.0, 0.0)):
    """The one screw. Bare steel under the one cold light in the town."""
    with group("screw post", at):
        lathe("post", [(0, -0.6), (0.36, -0.6), (0.33, 0.16), (0.30, 0.20), (0, 0.20)], STONE, seg=32)
        drum("plate", 0.27, (0.20, 0.225), IRON)
        with group("the screw", (0, 0, 0.22)) as g:
            g.rotation_euler = (*lean, 0.5)
            g.scale = (k, k, k)
            bright = wet("screw steel", (0.74, 0.78, 0.86), 0.17, 1.0, 0.0, 0.08)
            core, long = 0.115, 0.70
            turns, seg = 6, 28
            bm = bmesh.new()
            rows = []
            steps = turns * seg
            for i in range(steps + 1):
                a = TAU * i / seg
                z = 0.02 + long * i / steps
                taper = min(1.0, 0.35 + z / 0.26)
                pitch = long / turns
                rows.append([bm.verts.new((rr * taper * math.cos(a), rr * taper * math.sin(a), z + dz * pitch)) for rr, dz in ((core, -0.30), (core * 1.72, 0.0), (core * 1.72, 0.06), (core, 0.36))])
            for a, b in zip(rows, rows[1:]):
                for j in range(3):
                    bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
            finish(bm, "thread", bright, angle=40)
            lathe("core", [(0, 0.0), (core * 0.35, 0.02), (core * 0.98, 0.26), (core * 0.98, 0.86), (0, 0.86)], bright, seg=32)
            lathe("under head", [(0, 0.80), (0.12, 0.80), (0.31, 0.92), (0.31, 0.95), (0, 0.95)], bright, seg=48)
            gap = 0.055
            open_at = math.acos(gap / 0.31)
            for s in (0, math.pi):
                plate("head", [arc(0, 0, 0.31, s + Q - open_at, s + Q + open_at, 28)], (0.94, 1.06), bright, 0.03, 4)
        light((0.25, 0.1, 2.6), MOON, 110, 0.10, "SPOT", (-0.08, -0.03, -1), 24, 0.5)
        toward = (EYE - Vector(at)).normalized()
        only = bpy.data.collections.new("screw only")
        for thing in g.children:
            only.objects.link(thing)
        light(tuple(Vector((toward.x * 1.3, toward.y * 1.3, 1.6))), MOON, 30, 0.25, "AREA", (-toward.x, -toward.y, -0.8), size=(1.1, 1.1)).light_linking.receiver_collection = only
        over = Vector((-toward.x * 1.1, -toward.y * 1.1, 2.1))
        light(tuple(over), MOON, 26, 0.25, "AREA", tuple(Vector((0, 0, 0.9)) - over), size=(1.4, 1.4)).light_linking.receiver_collection = only
        beam((0.08, 0.03, 3.1), (-0.02, -0.01, -1), 2.95, 0.10, 0.40, MOON, 0.16)
        halo((0, 0, 0.95), 0.75, MOON, 0.18)


def accident():
    """The first spark. Two carts have just touched on the diamond."""
    at = Vector((-0.74, -0.38, 0.72))
    # the page draws this star over everything, so here it stands in front of the tram
    for turn, long in ((0.35, 1.7), (0.35 + Q, 1.15), (1.15, 0.85), (1.15 + Q, 0.7)):
        card("streak", at, EYE, long, 0.55, (1.0, 0.70, 0.34), 55, "streak", turn, 2.7)
    card("flash", at, EYE, 1.5, 1.5, (1.0, 0.56, 0.18), 4.0, "halo", 0, 2.7)
    light(tuple(at + Vector((0.0, -0.18, 0.20))), (1.0, 0.70, 0.36), 26, 0.06).visible_glossy = False
    rng = random.Random(3)
    for _ in range(30):
        way = Vector((rng.uniform(-1, 0.6), rng.uniform(-0.8, 0.8), rng.uniform(0.0, 1.0))).normalized() * rng.uniform(0.25, 0.85)
        bead(tuple(at + way), rng.uniform(0.008, 0.017), (1.0, 0.55, 0.16), 26)
    for _ in range(9):
        way = Vector((rng.uniform(-0.5, 0.2), rng.uniform(0.0, 0.9), rng.uniform(0.0, 0.6)))
        card("flour", at + way, EYE, 0.8, 0.8, (0.95, 0.80, 0.62), 0.35, "halo", 0, 0.5)


sea()
land()
ways()
sky()
bakery()
station()
boat_house()
harbour_light(233)
hotel()
tram()
flour_cart()
boat()
crate()
bridge()
crane()
mill()
signal()
quay_things()
key()
far_shore()
buoy(2.7, -4.5, (0.05, 1.0, 0.40))
buoy(3.4, 5.6, RED)
rowing_boat(-8.0, -1.0, 74)
rowing_boat(-8.3, 1.9, 100, 1.3, lit=False)
rowing_boat(-3.4, 5.9, 12, 1.6)
rowing_boat(6.6, 3.3, 130, 1.5)

if view_name == "phone":
    clock_house((11.6, 0.55), 93)
    screw((11.55, -1.55, SEA))
else:
    clock_house((7.25, -1.35), 7)
    screw((7.20, -3.45, SEA))
accident()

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
