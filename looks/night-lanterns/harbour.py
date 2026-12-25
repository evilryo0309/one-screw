"""The shapes of the night-lanterns town, from town/layout.json. `build.py` draws one picture of it, and
`models/night-lanterns/bake.py` bakes it for the page.
"""
import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

from kit import *  # noqa: F403

ROOT = Path(__file__).resolve().parents[2]
town = json.loads((ROOT / "town" / "layout.json").read_text("utf8"))
"""Where each moving piece stands, as town/placing.ts gives it. A piece that is not in here stands at zero."""
places = {}
"""Seconds on the dial, and where the red jewel sits."""
clock = {"now": 0.0, "crash": None}
SEA = town["canal"]["water"]
FOG_FROM = 32.0

PIECES = ("tram", "flour", "sack", "boat", "crate", "leaf", "chain left", "chain right", "crane", "rope", "hook", "sails", "arm")
PEONY = (1.0, 0.055, 0.36)


"""The empties of all that moves and of the houses that wait for something, by name."""
pieces = {}
waiting = {}
"""How bright a house burns before its cart has come."""
LOW = 0.18


def piece(name):
    """One thing that moves by itself, round its own zero."""
    place = places.get(name, {})
    made = group(name, tuple(place.get("at", (0, 0, 0))), place.get("faces", 0), place.get("lift", 0), place.get("roll", 0))
    made.thing.scale.x = place.get("length", 1)
    pieces[name] = made.thing
    return made


def house(name, at):
    """A house whose lamps say whether its cart has come."""
    made = group(name, at)
    waiting[name] = made.thing
    return made


# ---------------------------------------------------------------- paints

STONE = wet("stone", (0.075, 0.085, 0.115), 0.55)
COPING = wet("coping", (0.17, 0.18, 0.21), 0.42)
PLASTER = wet("plaster", (0.20, 0.185, 0.21), 0.7, film=0.2)
TOWER = wet("mill plaster", (0.36, 0.33, 0.34), 0.7, film=0.2)
PLUM = wet("plum plaster", (0.13, 0.075, 0.115), 0.7, film=0.2)
SAGE = wet("sea plaster", (0.055, 0.125, 0.135), 0.7, film=0.2)
CHALK = wet("chalk", (0.40, 0.38, 0.37), 0.6, film=0.3)
IRON = wet("iron", (0.022, 0.027, 0.038), 0.4, 0.4, 0.8)
STEEL = wet("steel", (0.42, 0.44, 0.48), 0.22, 1.0, 0.0, 0.15)
TIMBER = wet("timber", (0.085, 0.045, 0.026), 0.6)
CRATE = wet("crate wood", (0.30, 0.165, 0.07), 0.6)
TRAM_RED = wet("tram red", (0.50, 0.018, 0.014), 0.3, film=0.8, mottle=0.1, floor=0.16)
CREAM = wet("cream", (0.62, 0.52, 0.36), 0.35, film=0.7, mottle=0.1)
OCHRE = wet("ochre", (0.78, 0.32, 0.030), 0.4, film=0.6, mottle=0.2, floor=0.16)
NAVY = wet("navy", (0.018, 0.045, 0.12), 0.35, film=0.9)
HULL = wet("hull green", (0.010, 0.150, 0.140), 0.3, film=0.8, floor=0.16)
CART = wet("cart peony", (0.62, 0.022, 0.20), 0.32, film=0.8, floor=0.20)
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
ARM_GLASS = pane("arm glass", PEONY, 1.05, 9.0, 0.35)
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
        no_moon(plate(name + " paving", [shape], (-0.05, 0.0), ground, 0.004))
        # inner side of the kerb is on the left of a counter-clockwise outline
        no_moon(sweep(name + " kerb", shape, [(-0.03, -0.09), (0.20, -0.09), (0.20, 0.018), (0.185, 0.03), (-0.015, 0.03), (-0.03, 0.015)], COPING, True))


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
    scene = bpy.context.scene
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
    thing.light_linking.receiver_collection = bpy.data.collections.new("without the moon")
    no_moon(bpy.data.objects["sea"])


def no_moon(thing):
    """From the side its glitter would fill half the sea and lie like snow on the paving."""
    dark = bpy.data.collections["without the moon"]
    dark.objects.link(thing)
    for each in dark.collection_objects:
        each.light_linking.link_state = "EXCLUDE"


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
    with house("bakery", (-5.75, -1.0, 0)):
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
    with house("station", (-2.9, -1.75, 0)):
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
    with house("harbour light", (x, y, 0)):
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
        for flip, long, power in ((0, 8.2, 0.18), (180, 4.0, 0.09)):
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


# ---------------------------------------------------------------- the seven parts that move


def tram():
    with piece("tram"):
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


def flour_cart():
    """Peony pink from end to end, and nothing else in the town is, but the signal arm that sends it off."""
    with piece("flour"):
        for x in (-0.48, 0.48):
            box("truck", mid(0.34, x), mid(0.66), (0.03, 0.16), IRON, 0.02)
        box("frame", mid(1.56), mid(0.92), (0.13, 0.27), IRON, 0.03)
        for y in (-0.445, 0.445):
            box("side", (-0.77, 0.46), mid(0.045, y), (0.25, 0.50), CART, 0.012)
            box("side line", (-0.77, 0.46), mid(0.052, y), (0.47, 0.505), CREAM, 0.004)
            for k in range(7):
                bead((-0.68 + k * 0.175, y * 1.09, 0.40), 0.026, PEONY, 16)
        box("tail", (-0.79, -0.745), mid(0.93), (0.25, 0.50), CART, 0.012)
        for k in range(5):
            bead((-0.80, (k - 2) * 0.19, 0.40), 0.026, PEONY, 16)
        box("dash", (0.44, 0.50), mid(0.93), (0.25, 0.60), CART, 0.015)
        plate("bonnet", [rrect((0.48, 0.79), (-0.40, 0.40), 0.14, 8)], (0.25, 0.50), CART, 0.04, 4)
        # the paper lantern hangs from a bow over the seat, and is the largest lamp on the cart
        bow = [(0, 0.44 * math.cos(a), 0.44 + 0.56 * math.sin(a)) for a in [math.pi * i / 24 for i in range(25)]]
        with group("bow", (0.36, 0, 0)):
            wire("hoop", bow, 0.020, BRASS)
        paper = [(0.05, -0.17), (0.12, -0.145), (0.175, -0.08), (0.195, 0.0), (0.175, 0.08), (0.12, 0.145), (0.05, 0.17)]
        lathe("paper", paper, bulb_paint(PEONY, 9), (0.36, 0, 0.79), 24).visible_shadow = False
        for z in (-0.10, -0.035, 0.035, 0.10):
            r = 0.004 + 0.195 * math.sqrt(max(0, 1 - (z / 0.20) ** 2))
            wire("rib", [(0.36 + r * math.cos(a), r * math.sin(a), 0.79 + z) for a in [TAU * i / 24 for i in range(24)]], 0.006, CART, True)
        for z in (0.615, 0.965):
            drum("ring", 0.055, mid(0.03, z), BRASS, (0.36, 0, 0), 16)
        light((0.36, 0, 0.79), (1.0, 0.20, 0.50), 26, 0.17)
        halo((0.36, 0, 0.79), 0.95, PEONY, 0.9)
        drum("lamp rim", 0.09, (0, 0.05), BRASS, (0.785, 0, 0.36), rot=(0, Q, 0))
        drum("headlamp", 0.072, (0, 0.06), bulb_paint((1.0, 0.62, 0.74), 40), (0.785, 0, 0.36), rot=(0, Q, 0))
        halo((0.85, 0, 0.36), 0.5, PEONY, 1.1)
        light((0.87, 0, 0.36), (1.0, 0.36, 0.58), 60, 0.05, "SPOT", (1, 0, -0.12), 50, 0.7)
        beam((0.84, 0, 0.36), (1, 0, -0.06), 1.6, 0.06, 0.38, (1.0, 0.25, 0.50), 0.30)


def flour_sacks():
    """The flour for the bakery: three sacks in one bundle. It waits on the mill's gallery and drops into the cart."""
    with piece("sack"):
        for x, y, z, turn in ((-0.02, -0.20, 0.115, 6), (0.02, 0.20, 0.115, -7), (0.0, 0.0, 0.325, 84)):
            sack((x, y, z), turn, 1.12)


def sack(at, turn=0.0, k=1.0):
    """A full sack with its corners pinched, and the mill's peony band round its middle."""
    def round_it(name, mat, grown=1.0, half=1.0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
        for v in bm.verts:
            p = v.co * 2
            q = Vector((p.x * math.sqrt(1 - p.y ** 2 / 2 * 0.62), p.y * math.sqrt(1 - p.x ** 2 / 2 * 0.62), p.z * math.sqrt(max(0, 1 - (p.x ** 2 + p.y ** 2) * 0.40))))
            crease = 1 - 0.18 * max(0, abs(p.x) - 0.72) / 0.28 * (1 - abs(p.y) * 0.3)
            ear = 1 + 0.22 * (abs(p.x) * abs(p.y)) ** 8
            v.co = (q.x * 0.255 * k * ear * half, q.y * 0.185 * k * crease * ear * grown, q.z * 0.125 * k * crease * grown)
        thing = finish(bm, name, mat, angle=60)
        thing.location = at
        thing.rotation_euler = (0, 0, math.radians(turn))
    round_it("sack", LINEN)
    round_it("band", CART, 1.03, 0.20)


def boat():
    with piece("boat"):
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
    with piece("crate"):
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
    with piece("leaf"):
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
        halo((span / 2, -0.62, 0.0), 0.95, TEAL, 0.16)
        # a frame of light under the leaf: a flat bridge hides it, and one that is up shows it to every camera
        under, tube = (-0.105, -0.07), bulb_paint(TEAL, 12)
        for side in (-1, 1):
            box("tube", (0.12, span - 0.02), mid(0.055, side * 0.55), under, tube, 0)
        box("tube", (span - 0.075, span - 0.02), mid(1.045), under, tube, 0)
        light((span * 0.6, 0, -0.55), TEAL, 9, kind="AREA", to=(0, 0, 1), size=(1.2, 1.0))
    for name in ("chain left", "chain right"):
        with piece(name):
            wire("chain", [(0, 0, 0), (1, 0, 0)], 0.011, STEEL)


def crane():
    plan = town["crane"]
    points = plan["swing"]["points"][0]
    reach = math.hypot(points[0] - plan["at"][0], points[1] - plan["at"][1])
    high = plan["height"]
    with group("crane", plan["at"]):
        box("plinth", mid(0.90), mid(0.90), (0, 0.12), COPING, 0.02)
    with piece("crane"):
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
        # floodlights at the foot of the mast and along the jib lift the lattice off the blue
        for x, y in ((0.34, -0.34), (0.34, 0.34), (-0.34, -0.34)):
            light((x, y, 0.86), (1.0, 0.66, 0.34), 22, 0.06, "SPOT", (-x * 0.8, -y * 0.8, 1), 60, 1.0)
        light((reach / 2, 0, top - 0.55), (1.0, 0.66, 0.34), 7, kind="AREA", to=(0, 0, 1), size=(reach, 0.15))
        bead((0, 0, high + 0.06), 0.04, RED, 16)
        halo((0, 0, high + 0.06), 0.34, RED, 0.9)
        # the work lamp at the tip looks straight down at whatever the crane is about to touch
        drum("shade", 0.045, (top - 0.17, top - 0.07), IRON, (reach - 0.14, 0, 0), top=0.02)
        bead((reach - 0.14, 0, top - 0.18), 0.038, (0.95, 0.97, 1.0), 30)
        halo((reach - 0.14, 0, top - 0.19), 0.5, (1.0, 0.92, 0.78), 0.9)
        light((reach - 0.14, 0, top - 0.22), (1.0, 0.92, 0.78), 70, 0.04, "SPOT", (0, 0, -1), 42, 0.6)
        beam((reach - 0.14, 0, top - 0.20), (0, 0, -1), top + 0.1, 0.045, 0.62, (1.0, 0.92, 0.78), 0.34)
    with piece("rope"):
        wire("rope", [(0, 0, 0), (1, 0, 0)], 0.009, STEEL)
    with piece("hook"):
        ball("block", 0.06, (0, 0, 0.0), IRON)
        wire("hook", [(0, 0, -0.04)] + [(0.055 * math.sin(a), 0, -0.12 - 0.055 * math.cos(a)) for a in [math.pi * (1 - i / 10 * 1.45) for i in range(11)]], 0.014, STEEL)


def mill():
    plan = town["mill"]
    with group("mill", plan["at"], plan["faces"] + 22.5):
        s = 8
        lathe("foot", [(0, 0), (0.79, 0), (0.77, 0.14), (0, 0.14)], COPING, seg=s)
        lathe("tower", [(0.72, 0.1), (0.665, 0.70), (0.52, 2.55), (0, 2.55)], TOWER, seg=s)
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
    for turn in (-10, -75):
        # floodlights on the gallery lift the tower off the blue
        with group("mill flood", plan["at"], turn):
            light((0.88, 0, 0.92), (1.0, 0.60, 0.30), 34, 0.10, "SPOT", (-0.30, 0, 1), 70, 1.0)
    with group("mill hub", plan["hub"], plan["faces"]):
        wire("axle", [(-0.5, 0, 0), (0.06, 0, 0)], 0.06, IRON)
        light((0.35, 0, 0), WARM, 5, 0.5)
    with piece("sails"):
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


def signal():
    plan = town["signal"]
    with group("signal", plan["at"], plan["faces"]):
        box("foot", mid(0.30), mid(0.30), (0, 0.10), COPING, 0.02)
        for k in range(9):
            box("post", mid(0.105), mid(0.105), (0.10 + k * 0.2222, 0.10 + (k + 1) * 0.2222), CHALK if k % 2 else IRON, 0.004)
        drum("cap", 0.085, (2.09, 2.13), IRON)
        lamp((0, 0, 2.17), PEONY, 4, 0.045, 0.34, 0.8)
    with piece("arm"):
        tip = 1.1
        shape = [(-0.02, -0.105), (tip, -0.125), (tip - 0.10, 0), (tip, 0.125), (-0.02, 0.105)]
        with group("board") as g:
            g.rotation_euler = (Q, 0, 0)
            plate("frame", [shape], mid(0.050), IRON, 0.004)
            inner = [(0.03, -0.078), (tip - 0.055, -0.095), (tip - 0.135, 0), (tip - 0.055, 0.095), (0.03, 0.078)]
            plate("glass", [inner], mid(0.060), ARM_GLASS, 0.001)
            box("stripe", mid(0.075, 0.74), mid(0.19), mid(0.064), bulb_paint((1.0, 0.80, 0.55), 6), 0)
        drum("pivot", 0.10, mid(0.12), BRASS, rot=(Q, 0, 0))
        halo((0.62, 0, 0), 0.85, PEONY, 0.42)
        for y in (-0.12, 0.12):
            light((0.6, y, 0), (1.0, 0.16, 0.46), 9, kind="AREA", to=(0, y, -0.06), size=(1.0, 0.2))


# ---------------------------------------------------------------- small things on the quay and out at sea


def street_lamp(x, y, high=0.86, rgb=WARM, watts=14.0):
    with group("street lamp", (x, y, 0)):
        lathe("post", [(0, 0), (0.055, 0), (0.05, 0.06), (0.024, 0.11), (0.016, high - 0.10), (0.03, high - 0.08), (0, high - 0.08)], IRON, seg=12)
        lathe("glass", [(0, high - 0.08), (0.032, high - 0.08), (0.056, high + 0.03), (0, high + 0.03)], bulb_paint(rgb, 13), seg=6).visible_shadow = False
        lathe("cap", [(0, high + 0.03), (0.075, high + 0.03), (0.03, high + 0.075), (0, high + 0.10)], IRON, seg=6)
        light((0, 0, high - 0.03), rgb, watts, 0.05)
        halo((0, 0, high - 0.02), 0.55, rgb, 0.55)


# one where a way starts, stops or crosses another, and nowhere else: bakery, station, mill, diamond, bridge, beach, plate, landing
STREET_LAMPS = ((-5.0, -3.18), (-2.35, -3.22), (-6.25, 0.55), (0.24, 0.62), (2.38, 1.10), (4.93, 0.55), (-3.55, 3.12), (2.42, -2.95))


def quay_things():
    for x, y in STREET_LAMPS:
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


def on_screen(view, at):
    """The pixel of the game's window on which a point lies."""
    eye, to = Vector(view["at"]), Vector(view["lookAt"])
    ahead = (to - eye).normalized()
    right = ahead.cross(Vector((0, 0, 1))).normalized()
    way = Vector(at) - eye
    w, h = view["screen"]
    zoom = h / 2 / math.tan(math.radians(view["fov"]) / 2) / way.dot(ahead)
    return w / 2 + way.dot(right) * zoom, h / 2 - way.dot(right.cross(ahead)) * zoom


def far_shore(view):
    """The other side of the harbour: gabled houses along one quay in the mist, and a few people still awake. Nobody is
    awake behind the page's own words and buttons."""
    def quiet(at):
        x, y = on_screen(view, at)
        return any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in view["words"])

    def misty(name, rgb):
        n = Nodes(name)
        n.set(base=rgb, rough=0.6)
        n.fog(FOG_FROM, 0.045)
        return n.mat

    walls = [misty(f"far wall {i}", rgb) for i, rgb in enumerate(((0.030, 0.045, 0.085), (0.020, 0.032, 0.066), (0.040, 0.048, 0.080)))]
    slate, kerb, block = misty("far slate", (0.060, 0.085, 0.150)), misty("far kerb", (0.10, 0.12, 0.17)), misty("far quay", (0.018, 0.026, 0.050))
    lit, lantern = glow("far window", (1.0, 0.36, 0.07), 0.42, 1.6), glow("far lantern", (1.0, 0.42, 0.10), 1.3, 3.0)
    rng = random.Random(11)
    r, start = 15.4 - view["shore"]["nearer"], view["shore"]["from"]
    front = arc(0, 0, r - 0.55, math.radians(start), math.radians(222), 80)
    behind = arc(0, 0, r + 2.6, math.radians(222), math.radians(start), 80)
    with group("far house", (0, 0, SEA)):
        plate("quay", [front + behind], (-0.4, 0.24), block, 0)
        sweep("kerb", front, [(-0.03, 0.22), (0.13, 0.22), (0.13, 0.28), (-0.03, 0.28)], kerb)
    a, row = start + 2, 0
    while a < 219:
        wide, high = rng.uniform(1.15, 1.55), rng.uniform(0.85, 1.55)
        deep, peak = 1.7, high + wide * 0.62
        half = math.degrees(wide / 2 / r)
        out, along = (Vector((math.cos(math.radians(a + half + t)), math.sin(math.radians(a + half + t)), 0)) for t in (0, 90))
        with group("far house", tuple(r * out + Vector((0, 0, SEA + 0.24))), a + half + 180):
            verts = [(p, q, z) for z in (0, high) for p in (-deep, 0) for q in (-wide / 2, wide / 2)] + [(-deep, 0, peak), (0, 0, peak)]
            hull("house", verts, [(0, 2, 3, 1), (0, 1, 5, 8, 4), (2, 6, 9, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 8, 9, 6), (5, 7, 9, 8)], rng.choice(walls))
            for s in (-1, 1):
                down = high - 0.06
                verts = [(p, q, z + h) for h in (0.02, 0.08) for p in (-deep, 0.07) for q, z in ((0, peak), (s * (wide / 2 + 0.06), down))]
                hull("roof", verts, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], slate)
            box("chimney", (-0.75, -0.55), mid(0.2, rng.choice((-0.25, 0.25))), (high, peak + 0.22), rng.choice(walls), 0)
            for z in [0.22 + 0.46 * k for k in range(int((high - 0.1) / 0.46))] + [high + 0.05]:
                for q in ((0.0,) if z > high else (-wide / 3.4, 0.0, wide / 3.4)):
                    if rng.random() < 0.26 and not quiet(r * out - q * along + Vector((0, 0, SEA + 0.34 + z))):
                        box("light", (0.0, 0.02), mid(0.12, q), (z, z + 0.20), lit, 0)
            if row % 3 == 1:
                drum("lamp post", 0.018, (0, 0.5), block, (0.42, wide / 2, 0), 8)
                if not quiet((r - 0.42) * out - wide / 2 * along + Vector((0, 0, SEA + 0.76))):
                    ball("lamp", 0.045, (0.42, wide / 2, 0.52), lantern)
        row += 1
        # a street or a canal runs in after every few houses
        a += 2 * half + (math.degrees(0.9 / r) if row % 4 == 0 else 0.15)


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


"""Half the width of the dial's glass, in the clock's own metres."""
DIAL = 1.16
"""The empty of the dial's face. The page finds the dial through it."""
dial = None


def clock_house(at, faces, size, tilt):
    """The dial is the face of a clock house standing in the harbour. Its amber glass is the largest lamp in the town."""
    global dial
    glass = Nodes("dial glass")
    split = glass.new("ShaderNodeSeparateXYZ")
    glass.link(glass.coords(), split.inputs[0])
    x, y = split.outputs[0], split.outputs[1]
    far = glass.math("SQRT", glass.math("ADD", glass.math("MULTIPLY", x, x), glass.math("MULTIPLY", y, y)))
    warm = glass.smooth(far, 0.0, 1.22, (1.0, 0.0))
    # what has already run glows deeper: clockwise from the top to the hand
    turn = glass.math("DIVIDE", glass.math("ARCTAN2", glass.math("MULTIPLY", x, -1.0), glass.math("MULTIPLY", y, -1.0)), TAU)
    past = glass.math("LESS_THAN", glass.math("ADD", turn, 0.5), clock["now"] / 20)
    band = glass.math("MULTIPLY", glass.math("GREATER_THAN", far, 0.80), glass.math("LESS_THAN", far, 0.985))
    heart = glass.mix(warm, (0.62, 0.115, 0.004), (1.42, 0.62, 0.075))
    lit = glass.mix(glass.math("MULTIPLY", past, band), heart, (0.60, 0.030, 0.003))
    stain = glass.smooth(glass.noise(1.7, 3), 0.3, 0.7, (0.85, 1.08))
    glass.set(base=(0.02, 0.01, 0.0), rough=0.12, glow_rgb=lit, glow=glass.math("MULTIPLY", stain, shining(glass, 1.0, 4.2)))
    with group("clock house", (at[0], at[1], SEA), faces) as whole:
        whole.scale = (size, size, size)
        # local -y looks at the player
        r, mid_z = DIAL, 1.50
        with group("face", (0, 0, mid_z)) as g:
            dial = g
            g.rotation_euler = (math.radians(tilt), 0, 0)
            drum("case", r + 0.17, (-0.62, 0.02), IRON, seg=96, bevel=0.05)
            lathe("bezel", [(r + 0.17, -0.05), (r + 0.17, 0.05), (r + 0.11, 0.11), (r + 0.02, 0.09), (r, 0.0)], GILT, seg=128)
            for i in range(72):
                a = TAU * i / 72
                with group("grip", (0, 0, 0), math.degrees(a)):
                    box("tooth", (r + 0.14, r + 0.205), mid(0.052), (-0.13, 0.05), GILT, 0.014)
            plate("dial", [circle(0, 0, r + 0.01, 128)], (0.0, 0.024), glass.mat, 0.002)
            for i in range(100):
                a = Q - TAU * i / 100
                quarter = i % 25 == 0
                five = i % 5 == 0
                r0, r1, w = (0.80, 0.985, 0.052) if quarter else (0.86, 0.985, 0.026) if five else (0.945, 0.985, 0.012)
                with group("mark", (0, 0, 0.02), math.degrees(a)):
                    box("mark", (r0 * r, r1 * r), mid(w), (0, 0.02), IRON, 0.003)
            for r0 in (0.80, 0.985):
                wire("ring", [(r0 * r * math.cos(a), r0 * r * math.sin(a), 0.03) for a in [TAU * i / 128 for i in range(128)]], 0.011, IRON, True)
            for text, a in (("0", 90), ("5", 0), ("10", 270), ("15", 180)):
                number(text, 0.30, 0.045, 0.027, IRON, (0.60 * r * math.cos(math.radians(a)), 0.60 * r * math.sin(math.radians(a))))
            if clock["crash"] is not None:
                # the moment of the accident is a red jewel in the rim
                a = Q - TAU * clock["crash"] / 20
                bead((1.045 * r * math.cos(a), 1.045 * r * math.sin(a), 0.11), 0.065, RED, 18)
                halo((1.045 * r * math.cos(a), 1.045 * r * math.sin(a), 0.14), 0.42, RED, 0.9)
            with group("hand", (0, 0, 0.075), math.degrees(Q - TAU * clock["now"] / 20)) as hand:
                pieces["hand"] = hand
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


"""How far the tip of the screw is under its head, and how high the head lies on the post, in the screw's own metres."""
LONG = 0.94
"""Degrees the screw is turned on its post, so that its slot shows."""
SLOT = 28.6


def screw(at, eye, k=1.0):
    """The one screw. Bare steel under the one cold light in the town. Both its pieces have their zero under the head."""
    with group("screw post", at):
        lathe("post", [(0, -0.6), (0.36, -0.6), (0.33, 0.16), (0.30, 0.20), (0, 0.20)], STONE, seg=32)
        drum("plate", 0.27, (0.20, 0.225), IRON)
        light((0.25, 0.1, 2.6), MOON, 110, 0.10, "SPOT", (-0.08, -0.03, -1), 24, 0.5)
        beam((0.05, 0.02, 2.15), (-0.02, -0.01, -1), 2.0, 0.10, 0.36, MOON, 0.16)
        halo((0, 0, 0.95), 0.75, MOON, 0.18)
    bright = wet("screw steel", (0.74, 0.78, 0.86), 0.17, 1.0, 0.0, 0.08)
    places["screw"] = places["thread"] = {"at": (at[0], at[1], at[2] + 0.22 + LONG * k), "faces": SLOT}
    with piece("thread") as thread:
        thread.scale = (k, k, k)
        core = 0.115
        turns, seg = 6, 28
        bm = bmesh.new()
        rows = []
        steps = turns * seg
        for i in range(steps + 1):
            a = TAU * i / seg
            z = 0.02 + 0.70 * i / steps
            taper = min(1.0, 0.35 + z / 0.26)
            pitch = 0.70 / turns
            rows.append([bm.verts.new((rr * taper * math.cos(a), rr * taper * math.sin(a), z + dz * pitch - LONG)) for rr, dz in ((core, -0.30), (core * 1.72, 0.0), (core * 1.72, 0.06), (core, 0.36))])
        for a, b in zip(rows, rows[1:]):
            for j in range(3):
                bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        finish(bm, "thread", bright, angle=40)
        lathe("core", [(0, -LONG), (core * 0.35, 0.02 - LONG), (core * 0.98, 0.26 - LONG), (core * 0.98, 0), (0, 0)], bright, seg=32)
    with piece("screw") as head:
        head.scale = (k, k, k)
        lathe("under head", [(0, -0.14), (0.12, -0.14), (0.31, -0.02), (0.31, 0.01), (0, 0.01)], bright, seg=48)
        gap = 0.062
        open_at = math.acos(gap / 0.31)
        for s in (0, math.pi):
            plate("head", [arc(0, 0, 0.31, s + Q - open_at, s + Q + open_at, 28)], (0.0, 0.12), bright, 0.03, 4)
        # the floor of the slot is what tells a screw from a rivet when it is seen from straight above
        box("slot", mid(0.60), mid(2 * gap - 0.002), (0.0, 0.022), IRON, 0)
        toward = (Vector(eye) - Vector(at)).normalized()
        turned = Matrix.Rotation(-math.radians(SLOT), 3, "Z")
        only = bpy.data.collections.new("screw only")
        for thing in (*head.children, *thread.children):
            only.objects.link(thing)
        near = Vector((toward.x * 1.3, toward.y * 1.3, 0.55))
        over = Vector((-toward.x * 1.1, -toward.y * 1.1, 1.05))
        for place, way, watts, wide in ((near, Vector((-toward.x, -toward.y, -0.8)), 30, 1.1), (over, -over, 26, 1.4)):
            thing = light(tuple(turned @ place), MOON, watts, 0.25, "AREA", tuple(turned @ way), size=(wide, wide))
            thing.light_linking.receiver_collection = only


def stage(view, eye):
    """What stands round the town has its own place for each camera, so that the dial is large and faces the player."""
    far_shore(view)
    clock = view["clock"]
    clock_house(clock["at"], clock["faces"], clock["size"], clock["tilt"])
    screw((*view["post"]["at"], SEA), eye, view["post"]["size"])
    rowing_boat(*view["boat"], lit=False)


def standing():
    """All that never moves."""
    land()
    ways()
    bakery()
    station()
    boat_house()
    harbour_light(233)
    hotel()
    quay_things()
    key()
    rowing_boat(-8.0, -1.0, 74, lit=False)
    rowing_boat(-3.4, 5.9, 12, 1.6, lit=False)


def before_arrival(served):
    """Only a house whose cart has come burns bright."""
    for name, empty in waiting.items():
        if name not in served:
            turn_lamps(empty, LOW)


def moving():
    """The seven parts. The mill, the crane, the bridge and the signal have a foot that stands."""
    tram()
    flour_cart()
    flour_sacks()
    boat()
    crate()
    bridge()
    crane()
    mill()
    signal()
