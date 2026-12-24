"""The town on the island: seven moving parts, five houses, the dial, the screw and the key."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import kit
import land
import trim
from kit import bar, box, group, loft, mesh, outline, paint, quads, ring, tube

TOWN = land.TOWN


def P():
    """Every paint in one place. Most of them have had years of salt, rain and hands."""
    rust = (0.26, 0.095, 0.035)
    return dict(
        red=paint("red", (0.62, 0.020, 0.012), 0.40, worn=(0.38, 0.018, 0.012), amount=0.5, scale=4, coat=0.15, bare=(0.40, 0.30, 0.22), wear=0.75, grime=0.75, foot=(0.40, 0.14, 0.55)),
        cream=paint("cream", (0.80, 0.66, 0.43), 0.50, worn=(0.56, 0.42, 0.25), scale=5, bare=(0.30, 0.20, 0.13), wear=0.5, grime=0.7),
        white=paint("white", (0.82, 0.78, 0.68), 0.6, worn=(0.55, 0.44, 0.32), amount=0.45, scale=4, bare=rust, wear=0.6, grime=0.6),
        limed=paint("limed", (0.80, 0.74, 0.62), 0.9, worn=(0.50, 0.40, 0.28), amount=0.6, scale=2.6, bump=0.008, runs=0.45, grime=0.6),
        lime=plaster("lime", (0.84, 0.78, 0.66), (0.50, 0.38, 0.25), (0.42, 0.36, 0.28)),
        ochre=plaster("ochre", (0.78, 0.43, 0.14), (0.50, 0.25, 0.09), (0.44, 0.17, 0.09)),
        rose=plaster("rose", (0.70, 0.31, 0.21), (0.46, 0.20, 0.13), (0.40, 0.15, 0.08)),
        yellow=paint("yellow", (0.90, 0.46, 0.012), 0.44, worn=(0.60, 0.26, 0.02), amount=0.45, scale=5, coat=0.12, bare=(0.24, 0.15, 0.09), wear=0.85, grime=0.8, foot=(0.46, 0.18, 0.55)),
        blue=paint("blue", (0.016, 0.13, 0.44), 0.42, worn=(0.02, 0.07, 0.18), amount=0.5, scale=4, coat=0.15, bare=(0.42, 0.36, 0.28), wear=0.8, grime=0.6),
        mint=paint("mint", (0.12, 0.42, 0.36), 0.55, worn=(0.10, 0.24, 0.20), amount=0.55, scale=6, bare=(0.36, 0.26, 0.17), wear=0.8, grime=0.5),
        lead=paint("lead", (0.90, 0.17, 0.02), 0.55, worn=(0.55, 0.12, 0.03), amount=0.4, scale=5, grime=0.5),
        orange=paint("orange", (1.00, 0.165, 0.004), 0.45, worn=(0.72, 0.10, 0.006), amount=0.45, scale=4, coat=0.1, bare=(0.20, 0.07, 0.03), wear=0.55, grime=0.45),
        iron=paint("iron", (0.055, 0.055, 0.060), 0.55, 0.3, worn=(0.16, 0.07, 0.035), amount=0.5, scale=7),
        zinc=paint("zinc", (0.28, 0.29, 0.30), 0.5, 0.5, worn=(0.14, 0.13, 0.12), amount=0.6, scale=6),
        rail=paint("rail", (0.62, 0.56, 0.50), 0.22, 0.95, worn=(0.40, 0.24, 0.15), amount=0.3, scale=9),
        tie=paint("tie", (0.150, 0.100, 0.066), 0.9, worn=(0.25, 0.185, 0.125), amount=0.7, scale=3),
        wood=paint("wood", (0.21, 0.118, 0.060), 0.85, worn=(0.11, 0.062, 0.036), scale=5, bump=0.006, stretch=(1, 6, 6), bare=(0.42, 0.32, 0.22), wear=0.5, grime=0.6),
        timber=paint("timber", (0.082, 0.046, 0.027), 0.85, worn=(0.15, 0.10, 0.065), amount=0.6, scale=9, bump=0.004),
        plank=paint("plank", (0.46, 0.30, 0.17), 0.85, worn=(0.24, 0.15, 0.09), scale=6, bump=0.005, stretch=(6, 1, 6), grime=0.7, bare=(0.55, 0.43, 0.30), wear=0.5),
        boards=paint("boards", (0.40, 0.275, 0.17), 0.88, worn=(0.24, 0.165, 0.10), amount=0.6, scale=9, bump=0.004, tint="tint", grime=0.55),
        slate=paint("slate", (0.125, 0.135, 0.160), 0.55, worn=(0.24, 0.22, 0.17), amount=0.5, scale=5, tint="tint", grime=0.6),
        clay=paint("clay", (0.56, 0.170, 0.060), 0.8, worn=(0.34, 0.11, 0.05), amount=0.5, scale=5, tint="tint", grime=0.6),
        moss=paint("moss", (0.27, 0.25, 0.15), 0.85, worn=(0.13, 0.15, 0.05), amount=0.6, scale=4, tint="tint", grime=0.6),
        pot=paint("pot", (0.52, 0.165, 0.065), 0.8, grime=0.5),
        stone=paint("stone", (0.43, 0.375, 0.30), 0.9, worn=(0.21, 0.17, 0.125), amount=0.6, scale=4, bump=0.012, bare=(0.56, 0.49, 0.39), wear=0.5, grime=0.7),
        tide=paint("tide", (0.105, 0.095, 0.075), 0.5, worn=(0.05, 0.07, 0.03), amount=0.7, scale=5, bump=0.012),
        flour=paint("flour", (0.66, 0.54, 0.37), 0.95, worn=(0.46, 0.34, 0.21), amount=0.45, scale=6, grime=0.75, bump=0.004),
        burlap=paint("burlap", (0.86, 0.74, 0.56), 0.95, worn=(0.60, 0.45, 0.28), amount=0.5, scale=8, tint="tint", grime=0.85, bump=0.004),
        glass=paint("glass", (0.030, 0.045, 0.055), 0.08, worn=(0.05, 0.05, 0.05)),
        lamp=paint("lamp", (1.0, 0.52, 0.16), 0.5, worn=(1.0, 0.40, 0.09), amount=0.5, scale=9, glow=2.6),
        hot=paint("hot", (1.0, 0.60, 0.22), 0.5, worn=(1.0, 0.60, 0.22), glow=14.0),
        rider=paint("rider", (0.085, 0.045, 0.034), 0.9, tint="tint"),
        chalk=paint("chalk", (0.95, 0.95, 0.95), 0.9, tint="tint", worn=(0.7, 0.7, 0.7)),
        rope=paint("rope", (0.42, 0.30, 0.17), 0.95, worn=(0.24, 0.16, 0.09), scale=20),
        brass=paint("brass", (0.86, 0.44, 0.095), 0.26, 1.0, worn=(0.50, 0.23, 0.05), amount=0.5, scale=3),
        bronze=paint("bronze", (0.13, 0.33, 0.26), 0.55, 0.45, worn=(0.50, 0.27, 0.10), amount=0.75, scale=3.6, bump=0.012, grime=0.6),
        canvas=kit.leafy("canvas", (0.80, 0.68, 0.48), (0.95, 0.66, 0.34), 0.5),
        amber=amber(),
        pool=paint("pool", (0.006, 0.040, 0.048), 0.10, worn=(0.010, 0.070, 0.075), amount=0.6, scale=3),
        pale=paint("pale", (0.66, 0.58, 0.46), 0.9, worn=(0.42, 0.35, 0.26), amount=0.55, scale=3.5, bump=0.012, bare=(0.80, 0.72, 0.58), wear=0.5, grime=0.7),
        white_stone=paint("chalk stone", (0.86, 0.79, 0.66), 0.9, worn=(0.66, 0.57, 0.44), amount=0.5, scale=4, bump=0.006, grime=0.5),
        inlay=paint("inlay", (0.030, 0.024, 0.022), 0.7),
        shade=hand_shade(),
    ) | {"field stone": paint("field stone", (0.36, 0.31, 0.25), 0.9, worn=(0.20, 0.165, 0.12), amount=0.5, scale=9, tint="tint", grime=0.7)}


def plaster(name, rgb, worn, under):
    """Limewash on a wall. Rain has run down it, the foot is damp, and here and there it has come off the bricks."""
    mat, nt, bsdf = kit._nodes(name)
    bsdf.inputs["Roughness"].default_value = 0.92
    part = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], part.inputs[0])
    flat = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(kit.maths(nt, "ADD", part.outputs[0], part.outputs[1]), flat.inputs[0])
    nt.links.new(part.outputs[2], flat.inputs[1])
    wall = nt.nodes.new("ShaderNodeTexBrick")
    nt.links.new(flat.outputs[0], wall.inputs["Vector"])
    for key, value in (("Scale", 1.0), ("Brick Width", 0.085), ("Row Height", 0.034), ("Mortar Size", 0.0045), ("Bias", -0.1)):
        wall.inputs[key].default_value = value
    wall.inputs["Color1"].default_value = (*under, 1)
    wall.inputs["Color2"].default_value = (*[c * 0.55 for c in under], 1)
    wall.inputs["Mortar"].default_value = (0.36, 0.30, 0.22, 1)
    patch = kit.ramp(nt, kit.grain(nt, 2.6, 5, 0.4), 0.40, 0.72, 0, 0.55)
    coat = kit.blend(nt, patch, rgb, worn)
    streak = kit.ramp(nt, kit.grain(nt, 16.0, 3, stretch=(1, 1, 0.06)), 0.50, 0.70, 0, 0.42)
    coat = kit.blend(nt, streak, coat, tuple(c * 0.40 for c in worn))
    lost = kit.ramp(nt, kit.grain(nt, 3.1, 6, 0.8), 0.585, 0.605)
    colour = kit.used(nt, kit.blend(nt, lost, coat, wall.outputs[0]), worn, 0, 0.7, (0.42, 0.06, 0.55))
    nt.links.new(colour, bsdf.inputs["Base Color"])
    dent = nt.nodes.new("ShaderNodeBump")
    dent.inputs["Distance"].default_value = 0.012
    rough = kit.maths(nt, "MULTIPLY", kit.grain(nt, 14, 4), 0.5)
    nt.links.new(kit.maths(nt, "SUBTRACT", rough, kit.maths(nt, "ADD", kit.maths(nt, "MULTIPLY", lost, 0.8), kit.maths(nt, "MULTIPLY", kit.maths(nt, "MULTIPLY", wall.outputs[1], lost), 0.5))), dent.inputs["Height"])
    nt.links.new(dent.outputs[0], bsdf.inputs["Normal"])
    return mat


def hand_shade():
    """The hand of the dial: a sheet that takes most of the light away from what lies under it."""
    mat = bpy.data.materials.new("hand shade")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    sheet, out = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeOutputMaterial")
    sheet.inputs[0].default_value = (0.57, 0.52, 0.54, 1)
    nt.links.new(sheet.outputs[0], out.inputs[0])
    return mat


def amber():
    """Old sea amber. The low sun goes in on one side of a block and lights the other side from within."""
    mat, nt, bsdf = kit._nodes("amber")
    glow = nt.nodes.new("ShaderNodeVertexColor")
    glow.layer_name = "tint"
    cloud = kit.ramp(nt, kit.grain(nt, 4.5, 5, 1.5), 0.42, 0.74)
    colour = kit.blend(nt, cloud, (0.80, 0.19, 0.004), (0.46, 0.075, 0.002))
    inside = nt.nodes.new("ShaderNodeMix")
    inside.data_type, inside.blend_type = "RGBA", "MULTIPLY"
    inside.inputs[0].default_value = 0.8
    nt.links.new(glow.outputs[0], inside.inputs[6])
    nt.links.new(kit.blend(nt, cloud, (1, 1, 1), (0.60, 0.36, 0.25)), inside.inputs[7])
    nt.links.new(colour, bsdf.inputs["Base Color"])
    nt.links.new(inside.outputs[2], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Coat Weight"].default_value = 0.4
    bsdf.inputs["IOR"].default_value = 1.54
    return mat


def honey(block, middle, away, half, strong):
    """Paints how much light has come through at each corner of an amber block."""
    data = block.data
    layer = data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    dark, bright = np.array((0.42, 0.055, 0.0)), np.array((1.55, 0.48, 0.018))
    for v, c in zip(data.vertices, layer.data):
        t = ((v.co.x - middle[0]) * away[0] + (v.co.y - middle[1]) * away[1]) / half
        c.color = (*(kit.mix(dark, bright, min(max(0.50 + 0.55 * t, 0), 1)) * strong), 1)


# ---------- the ways ----------
def ways(p):
    rail_mat, tie_mat = p["rail"], p["tie"]
    for name, track in TOWN["tracks"].items():
        pts = [Vector(q[:2]) for q in track["points"]]
        n = len(pts)
        side = []
        for i in range(n):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            side.append((d, Vector((-d.y, d.x))))
        for s in (-0.3, 0.3):
            verts, faces = [], []
            for q, (_, m) in zip(pts, side):
                for off, z in ((-0.024, 0.0), (-0.016, 0.055), (0.016, 0.055), (0.024, 0.0)):
                    v = q + m * (s + off)
                    verts.append((v.x, v.y, z))
            for i in range(n - 1):
                for k in range(3):
                    faces.append((i * 4 + k, i * 4 + k + 1, i * 4 + k + 5, i * 4 + k + 4))
            mesh(f"{name} rail", verts, faces, rail_mat)
        verts, faces = [], []
        rng = np.random.default_rng(3)
        for i in range(n):
            if i % 2 or (name == "tram" and 0.50 < pts[i].x < 2.10):
                continue
            d, m = side[i]
            d = (d + m * rng.normal(0, 0.03)).normalized()
            m = Vector((-d.y, d.x))
            q = pts[i] + d * rng.normal(0, 0.006)
            base = len(verts)
            for z in (-0.02, 0.014):
                for a, b in ((-0.030, -0.40), (0.030, -0.40), (0.030, 0.40), (-0.030, 0.40)):
                    v = q + d * a + m * b
                    verts.append((v.x, v.y, z))
            faces += [tuple(base + k for k in f) for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        mesh(f"{name} ties", verts, faces, tie_mat)
    for x, y in ((-4.4, 3.42), (4.2, 3.22)):
        stop = group("buffer", (x, y, 0))
        box((-0.36, 0.36), (-0.04, 0.05), (0.16, 0.27), p["red"], stop)
        for s in (-0.27, 0.27):
            bar((s, 0, 0), (s, 0, 0.27), 0.05, p["iron"], stop)


def quays(p):
    """Stone walls along the canal, with a course line and iron rings."""
    rng = np.random.default_rng(8)
    for x0, x1, south, north in ((0.40, 0.56, -1.72, 2.82), (2.04, 2.20, -1.58, 1.64)):
        y = south
        while y < north - 0.05:
            wide = rng.uniform(0.24, 0.42)
            if y + wide > north - 0.15:
                wide = north - y
            lift = rng.uniform(-0.012, 0.012)
            box((x0, x1), (y + 0.008, y + wide - 0.008), (-0.12, 0.025 + lift), p["stone"], soft=0.02, name="coping")
            y += wide
        face = 0.55 if x0 < 1 else 2.05
        for k, (low, high) in enumerate(((-0.24, -0.125), (-0.40, -0.25))):
            y = south + 0.02 + 0.06 * k
            while y < north - 0.10:
                wide = rng.uniform(0.18, 0.34)
                push = rng.uniform(-0.012, 0.004) * (1 if x0 < 1 else -1)
                box((face - 0.10 + push, face + 0.0 + push) if x0 < 1 else (face + push, face + 0.10 + push), (y + 0.006, y + wide - 0.006), (low, high - 0.006), p["stone"] if k == 0 else p["tide"], soft=0.015, name="wall")
                y += wide
    for x in (0.47, 2.13):
        for y in (-1.62, 1.0, 1.9, 2.6) if x < 1 else (0.6, 1.4):
            b = group("bollard", (x, y, 0.02))
            loft([(0, ring(0.045, 10)), (0.08, ring(0.035, 10)), (0.10, ring(0.055, 10)), (0.13, ring(0.045, 10))], p["iron"], b)


# ---------- houses ----------
def window(parent, p, at, turn, w, h, lit=True, shutters=None, box_seed=None):
    """A window on a wall: sill, frame, bars, and if wanted shutters and a box of flowers. `turn` is the way it looks."""
    g = group("window", at, turn, parent=parent)
    box((-0.02, 0.004), (-w / 2, w / 2), (0, h), p["lamp"] if lit else p["glass"], g, 0.002)
    f = 0.018
    for y in (-w / 2, w / 2):
        bar((0.010, y, -0.01), (0.010, y, h + 0.01), f * 1.3, p["white"], g)
    bar((0.008, 0, 0), (0.008, 0, h), f * 0.62, p["white"], g)
    for z in (0.36, 0.70) if h > 0.18 else (0.52,):
        bar((0.008, -w / 2, h * z), (0.008, w / 2, h * z), f * 0.55, p["white"], g)
    box((0, 0.040), (-w / 2 - 0.03, w / 2 + 0.03), (-0.028, -0.004), p["stone"], g, 0.004)
    box((0, 0.026), (-w / 2 - 0.02, w / 2 + 0.02), (h, h + 0.028), p["timber"], g, 0.004)
    if shutters:
        pile = trim.Pile(int(abs(at[0] * 91 + at[2] * 37)))
        for side in (-1, 1):
            y = side * (w / 2 + w * 0.27)
            box((0.002, 0.018), (y - w * 0.21, y + w * 0.21), (-0.005, h + 0.005), p[shutters], g, 0.003)
            for k in range(5):
                z = h * (0.12 + 0.19 * k)
                pile.box((0.018, 0.024), (y - w * 0.16, y + w * 0.16), (z, z + h * 0.10), 0.5)
        pile.done("slats", p["timber"], g)
    if box_seed is not None:
        trim.flower_box(p, g, (0.006, 0, 0.0), 0, w + 0.03, box_seed)


def door(parent, p, at, turn, w, h, colour):
    g = group("door", at, turn, parent=parent)
    box((-0.01, 0.012), (-w / 2, w / 2), (0, h), p[colour], g, 0.004)
    for y in (-w * 0.25, w * 0.25):
        for z0, z1 in ((0.10, 0.46), (0.54, 0.92)):
            box((0.012, 0.020), (y - w * 0.16, y + w * 0.16), (h * z0, h * z1), p[colour], g, 0.005)
    box((0.012, 0.030), (w * 0.34, w * 0.42), (h * 0.46, h * 0.52), p["brass"], g, 0.004)
    for y in (-w / 2 - 0.012, w / 2 + 0.012):
        bar((0.015, y, 0), (0.015, y, h + 0.012), 0.026, p["white"], g)
    box((-0.005, 0.034), (-w / 2 - 0.028, w / 2 + 0.028), (h, h + 0.030), p["white"], g, 0.004)
    box((0, 0.10), (-w / 2 - 0.04, w / 2 + 0.04), (-0.05, 0.005), p["stone"], g, 0.008)
    box((0.08, 0.17), (-w / 2 - 0.06, w / 2 + 0.06), (-0.09, -0.045), p["stone"], g, 0.008)


def house(name, at, faces, long, deep, eave, top, wall, roof, p, over=0.075, hip=0.0, seed=1, quoins=True):
    """Walls, a foot of field stones, corner stones and a tiled roof. `long` runs along x, the ridge too."""
    g = group(name, at, faces)
    x, y = long / 2, deep / 2
    foot = trim.Pile(seed)
    for run, span in ((x, "x"), (y, "y")):
        for s in (-1, 1):
            for row in range(2):
                t = -run
                while t < run:
                    w = foot.rng.uniform(0.05, 0.10)
                    a, b = t, min(t + w, run)
                    o = (y if span == "x" else x) * s
                    thick = sorted((o - s * 0.03, o + s * foot.rng.uniform(0.014, 0.026)))
                    z = (-0.04 + row * 0.072, 0.028 + row * 0.072)
                    foot.box(*(((a + 0.003, b - 0.003), thick) if span == "x" else (thick, (a + 0.003, b - 0.003))), z, foot.shade(0.65, 1.35, 0.07))
                    t += w
    if quoins:
        for sx in (-1, 1):
            for sy in (-1, 1):
                z, k = 0.105, 0
                while z < eave - 0.05:
                    a, b = (0.085, 0.045) if k % 2 else (0.045, 0.085)
                    xs, ys = sorted((sx * (x + 0.008), sx * (x - a))), sorted((sy * (y + 0.008), sy * (y - b)))
                    foot.box(xs, ys, (z, z + 0.058), foot.shade(0.95, 1.5, 0.05))
                    z += 0.064
                    k += 1
    foot.done("foot", p["field stone"], g)
    gable = eave + (top - eave) * (1 - 0.02)
    verts = [(-x, -y, 0.0), (x, -y, 0.0), (x, y, 0.0), (-x, y, 0.0), (-x, -y, eave), (x, -y, eave), (x, y, eave), (-x, y, eave), (-x, 0, gable), (x, 0, gable)]
    if hip:
        verts[8], verts[9] = (-x + hip, 0, gable), (x - hip, 0, gable)
    mesh(name + " walls", verts, [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7)], p[wall], parent=g)
    slope = (top - eave) / y
    low = eave - over * slope
    ex = x + over
    peak = x + over - (hip + over if hip else 0)
    shingles = trim.shingles
    shingles(name + " roof", (-ex, -y - over, low), (ex, -y - over, low), (peak, 0, top), (-peak, 0, top), p[roof], g, seed=seed)
    shingles(name + " roof", (ex, y + over, low), (-ex, y + over, low), (-peak, 0, top), (peak, 0, top), p[roof], g, seed=seed + 1)
    if hip:
        shingles(name + " hip", (ex, -y - over, low), (ex, y + over, low), (peak, 0.001, top), (peak, -0.001, top), p[roof], g, seed=seed + 2)
        shingles(name + " hip", (-ex, y + over, low), (-ex, -y - over, low), (-peak, -0.001, top), (-peak, 0.001, top), p[roof], g, seed=seed + 3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                trim.ridge((sx * ex, sy * (y + over), low + 0.012), (sx * peak, 0, top + 0.016), p[roof], g, 0.028, seed)
    else:
        for s in (-1, 1):
            for t in (-1, 1):
                bar((s * (ex - 0.012), t * (y + over), low - 0.014), (s * (ex - 0.012), 0, top - 0.014), 0.036, p["timber"], g)
            # the ends of the purlins under the overhang
            for t in (-0.62, 0.0, 0.62):
                z = top - 0.05 - abs(t) * y * slope
                bar((s * (x - 0.02), t * y, z), (s * (ex - 0.02), t * y, z), 0.036, p["timber"], g)
    # rafters under the eaves
    n = max(4, round(long / 0.12))
    for s in (-1, 1):
        for i in range(n):
            a = -x + long * (i + 0.5) / n
            bar((a, s * (y - 0.02), eave - 0.028), (a, s * (y + over - 0.012), low - 0.022), 0.022, p["timber"], g)
        trim.gutter(p, g, (-ex, s * (y + over + 0.010), low + 0.006), (ex - 0.02, s * (y + over + 0.010), low + 0.002), (x - 0.03, s * (y + 0.018)))
    trim.ridge((-peak - 0.01, 0, top + 0.014), (peak + 0.01, 0, top + 0.014), p[roof], g, seed=seed)
    return g


def chimney(g, p, x, y, z0, z1, w=0.13, pots=1):
    """Bricks, laid in courses, with a crown and clay pots."""
    pile = trim.Pile(int(z1 * 100))
    rows = round((z1 - z0) / 0.038)
    for r in range(rows):
        z = z0 + (z1 - z0) * r / rows
        k = w / 2 + (0.018 if r >= rows - 2 else 0)
        n = 3
        for s in (-1, 1):
            for i in range(n):
                a, b = -k + 2 * k * i / n, -k + 2 * k * (i + 1) / n
                o = pile.rng.uniform(-0.003, 0.003)
                pile.box((x + a + 0.002, x + b - 0.002), sorted((y + s * (k + o), y)), (z + 0.002, z + 0.035), pile.shade(0.6, 1.35, 0.1))
                pile.box(sorted((x + s * (k + o), x)), (y + a + 0.002, y + b - 0.002), (z + 0.002, z + 0.035), pile.shade(0.6, 1.35, 0.1))
    pile.done("chimney", p["clay"], g)
    for i in range(pots):
        o = (i - (pots - 1) / 2) * 0.075
        trim.lathe([(0.030, 0), (0.027, 0.06), (0.034, 0.075), (0.026, 0.080), (0.022, 0.03)], p["pot"], g, (x, y + o, z1), n=9)


def beams(g, p, lines, w=0.034):
    for a, b in lines:
        bar(a, b, w, p["timber"], g)


def bakery(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "bakery")
    eave, top, x1, y1 = 0.78, 1.46, 0.85, 0.55
    g = house("bakery", b["at"], 90, 1.7, 1.1, eave, top, "ochre", "clay", p, seed=4, quoins=False)
    # local x runs along the street, local -y looks at the rails
    front = -y1
    door(g, p, (0.0, front, 0.09), -90, 0.24, 0.46, "blue")
    window(g, p, (-0.47, front, 0.26), -90, 0.34, 0.27, True, None, 1)
    window(g, p, (0.47, front, 0.26), -90, 0.34, 0.27, True, None, 3)
    for side, x in ((0, x1), (180, -x1)):
        s = 1 if side == 0 else -1
        window(g, p, (x, 0.19, 0.28), side, 0.16, 0.24, True, "blue", 5 + s)
        window(g, p, (x, -0.23, 0.28), side, 0.16, 0.24, True, "blue", 8 + s)
        window(g, p, (x, 0, 0.86), side, 0.15, 0.18, True, None, 2)
        o = x + s * 0.004
        beams(g, p, [
            ((o, -y1, 0.10), (o, -y1, eave)), ((o, y1, 0.10), (o, y1, eave)), ((o, -0.02, 0.10), (o, -0.02, eave)),
            ((o, -y1, 0.115), (o, y1, 0.115)), ((o, -y1, 0.60), (o, y1, 0.60)), ((o, -y1, 0.78), (o, y1, 0.78)),
            ((o, -0.12, 0.78), (o, -0.12, 1.28)), ((o, 0.12, 0.78), (o, 0.12, 1.28)), ((o, -0.24, 1.10), (o, 0.24, 1.10)),
            ((o, -0.46, 0.79), (o, -0.14, 1.06)), ((o, 0.46, 0.79), (o, 0.14, 1.06)), ((o, -y1, 0.62), (o, -0.38, 0.77)), ((o, y1, 0.62), (o, 0.38, 0.77)), ((o, -0.02, 0.62), (o, -0.20, 0.77)), ((o, -0.02, 0.62), (o, 0.16, 0.77)),
        ])
    f = front - 0.004
    beams(g, p, [((x, f, 0.10), (x, f, eave)) for x in (-0.84, -0.70, -0.24, 0.24, 0.70, 0.84)] + [((-x1, f, z), (x1, f, z)) for z in (0.115, 0.735)])
    for x in (-0.44, 0.44):
        dormer = trim.dormer(p, g, (x, -0.40, 0.955), -90, 0.27, 0.20, (top - eave) / y1, "clay", "ochre")
        window(dormer, p, (0.003, 0, 0.03), 0, 0.15, 0.15)
    # the striped awning, with a scalloped hem
    n = 12
    for i in range(n):
        x0 = -0.74 + 1.48 * i / n
        x1_ = x0 + 1.48 / n
        m = (x0 + x1_) / 2
        cloth = p["red"] if i % 2 else p["canvas"]
        quads("awning", [((x0, front - 0.01, 0.70), (x0, front - 0.29, 0.56), (x1_, front - 0.29, 0.56), (x1_, front - 0.01, 0.70))], cloth, g)
        mesh("hem", [(x0, front - 0.29, 0.56), (x1_, front - 0.29, 0.56), (x1_ - 0.012, front - 0.297, 0.522), (m, front - 0.300, 0.508), (x0 + 0.012, front - 0.297, 0.522)], [(0, 1, 2, 3, 4)], cloth, parent=g)
    for x in (-0.72, 0, 0.72):
        bar((x, front, 0.50), (x, front - 0.28, 0.552), 0.014, p["iron"], g)
    chimney(g, p, -0.10, 0.22, 0.95, 1.74, 0.20, 2)
    # a golden ring of bread on a bracket
    sign = group("sign", (0.80, front - 0.02, 0.86), -90, parent=g)
    bar((0, 0, 0.07), (0.25, 0, 0.07), 0.014, p["iron"], sign)
    trim.hoop(0.055, 0.020, p["brass"], sign, (0.17, 0, -0.01), "y", 14)
    # what the baker keeps by the door
    for x, y, s in ((-0.24, front - 0.12, 0.070), (-0.33, front - 0.15, 0.058)):
        sack(g, p, (x, y, 0.0), s)
    trim.slat_box(p, g, (0.27, front - 0.16, 0), (0.15, 0.11, 0.09), 8, 3, (0.80, 0.42, 0.13))
    trim.slat_box(p, g, (0.45, front - 0.17, 0), (0.15, 0.11, 0.09), -6, 4, (0.72, 0.34, 0.10))
    trim.bench(p, g, (-0.62, front - 0.10, 0), -90, 0.24)
    trim.logs(p, g, (-x1 - 0.20, 0.24, 0), 0, (8, 7, 6, 5), 0.024, 0.17, 2)
    trim.barrel(p, g, (-x1 - 0.11, -0.44, 0), 0.062, 0.15)
    trim.ivy(g, (-x1 - 0.02, 0.56, 0.02), (0, -0.55, 0), (0, 0, 0.80), (-1, 0, 0), 260, 7)
    trim.ivy(g, (x1, 0.56, 0.02), (-0.8, 0, 0), (0, 0, 0.60), (0, 1, 0), 200, 9)
    return g


def sack(parent, p, at, r, lying=False, mat="flour"):
    """A stuffed bag, tied at one end."""
    v, f = kit.lump(int(at[0] * 97) % 50 + 3, 2, 0.35, 1.0, faceted=False)
    v = np.sign(v) * np.abs(v) ** 0.62  # a stuffed bag has corners
    v = v * np.array((r * 0.92, r * 0.66, r * (0.52 if lying else 1.15))) + np.array(at) + np.array((0, 0, r * (0.6 if lying else 1.1)))
    neck = (at[0] + r * 0.95, at[1], at[2] + r * 0.6) if lying else (at[0], at[1], at[2] + r * 2.2)
    trim.lathe([(r * 0.34, 0), (r * 0.12, r * 0.12), (r * 0.26, r * 0.30)], p["rope"], parent, neck, "x" if lying else "z", 7)
    return mesh("sack", v, [tuple(int(i) for i in t) for t in f], p[mat], None, 80, parent)


def station(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "station")
    x0, y0, _ = b["at"]
    g = house("station", (x0, y0, 0), 0, 0.96, 0.66, 0.60, 1.02, "lime", "slate", p, seed=9)
    # the platform side looks at the tram line, to the north. The south side is what the cameras see.
    for side, y in ((-90, -0.33), (90, 0.33)):
        door(g, p, (0, y, 0.09), side, 0.18, 0.36, "mint")
        window(g, p, (-0.29, y, 0.22), side, 0.14, 0.23, True, "mint", 4)
        window(g, p, (0.29, y, 0.22), side, 0.14, 0.23, True, "mint", 6)
    window(g, p, (0.48, 0, 0.22), 0, 0.18, 0.22, True, "mint", 1)
    face = group("clock", (0.485, 0, 0.69), parent=g)
    trim.lathe([(0.112, 0), (0.112, 0.020), (0.094, 0.026)], p["brass"], face, axis="x", n=20)
    trim.lathe([(0.092, 0.020), (0.092, 0.029)], p["lamp"], face, axis="x", n=20)
    for i in range(12):
        c, s = math.cos(math.pi * i / 6), math.sin(math.pi * i / 6)
        bar((0.031, 0.070 * c, 0.070 * s), (0.031, 0.084 * c, 0.084 * s), 0.007, p["iron"], face)
    bar((0.034, 0, 0), (0.034, 0.0, 0.068), 0.012, p["iron"], face)
    bar((0.034, 0, 0), (0.034, 0.045, -0.02), 0.012, p["iron"], face)
    chimney(g, p, -0.26, 0.10, 0.80, 1.20, 0.11)
    pile = trim.Pile(4)
    pile.boards((-0.64, 0.64), (0.40, 0.49), (0.060, 0.078), 0, 22)
    pile.done("platform", p["boards"], g)
    box((-0.64, 0.64), (0.40, 0.49), (0, 0.062), p["stone"], g, 0.01, "platform")
    for x in (-0.52, 0.52):
        tube([(x, 0, 1.00), (x, 0, 1.15)], [0.014, 0.005], p["iron"], g, 6)
    trim.bench(p, g, (-0.30, -0.42, 0), -90, 0.26)
    # luggage that waits for the tram
    trunks = trim.Pile(6)
    for x, y, z, w, d, h, c in ((0.24, -0.45, 0, 0.13, 0.08, 0.085, (1.1, 0.55, 0.35)), (0.24, -0.45, 0.087, 0.10, 0.065, 0.045, (0.35, 0.55, 0.75)), (0.40, -0.43, 0, 0.09, 0.07, 0.10, (0.60, 0.80, 0.45)), (0.60, 0.12, 0, 0.08, 0.13, 0.08, (1.2, 0.80, 0.40)), (0.60, 0.12, 0.082, 0.06, 0.10, 0.045, (1.4, 0.35, 0.22))):
        trunks.box((x - w / 2, x + w / 2), (y - d / 2, y + d / 2), (z, z + h), c)
        for s in (-0.3, 0.3):
            long = w > d
            trunks.box((x + s * w - 0.004, x + s * w + 0.004) if long else (x - w / 2 - 0.002, x + w / 2 + 0.002), (y - d / 2 - 0.002, y + d / 2 + 0.002) if long else (y + s * d - 0.004, y + s * d + 0.004), (z - 0.001, z + h + 0.003), 0.25)
    trunks.done("luggage", p["boards"], g)
    trim.ivy(g, (-0.49, 0.34, 0.02), (0, -0.62, 0), (0, 0, 0.62), (-1, 0, 0), 200, 3)
    trim.ivy(g, (-0.49, -0.34, 0.02), (0.22, 0, 0), (0, 0, 0.75), (0, -1, 0), 110, 14)


def boat_house(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "boat house")
    eave, top, x1, y1 = 0.52, 0.97, 0.40, 0.50
    g = house("boat house", b["at"], 180, 0.80, 1.0, eave, top, "timber", "moss", p, seed=12, quoins=False)
    # tarred boards, lapped, some of them replaced
    pile = trim.Pile(12)
    slope = (top - eave) / y1
    z = 0.10
    while z < top - 0.05:
        half = y1 if z < eave else (top - z) / slope - 0.02
        for s in (-1, 1):
            cut = pile.rng.uniform(-0.6, 0.6) * half
            for a, c in ((-half, cut), (cut, half)):
                pile.add([(s * (x1 + k), y, h) for k, h in ((0.016, z), (0.004, z + 0.050)) for y in (a + 0.002, c - 0.002)], [(0, 1, 3, 2)], pile.shade(0.45, 1.05) * (1.9 if pile.rng.random() < 0.10 else 1))
            if z < eave - 0.02:
                cut = pile.rng.uniform(-0.6, 0.6) * x1
                for a, c in ((-x1, cut), (cut, x1)):
                    pile.add([(x, s * (y1 + k), h) for k, h in ((0.016, z), (0.004, z + 0.050)) for x in (a + 0.002, c - 0.002)], [(0, 1, 3, 2)], pile.shade(0.45, 1.05) * (1.9 if pile.rng.random() < 0.10 else 1))
        z += 0.047
    pile.done("weatherboards", p["boards"], g)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((sx * x1 - 0.022, sx * x1 + 0.022), (sy * y1 - 0.022, sy * y1 + 0.022), (0, eave), p["white"], g, 0.004)
    # big doors look at the canal, to the west (local +x)
    for y in (-0.17, 0.17):
        doors = trim.Pile(5)
        doors.boards((x1 + 0.016, x1 + 0.034), (y - 0.16, y + 0.16), (0.02, 0.50), 1, 5)
        doors.done("doors", p["boards"], g)
        for z in (0.09, 0.43):
            box((x1 + 0.034, x1 + 0.044), (y - 0.15, y + 0.15), (z - 0.018, z + 0.018), p["blue"], g, 0.003)
        bar((x1 + 0.038, y - 0.14, 0.10), (x1 + 0.038, y + 0.14, 0.42), 0.024, p["blue"], g)
    window(g, p, (0.0, y1 + 0.012, 0.22), 90, 0.20, 0.18, True, "blue")
    window(g, p, (-x1 - 0.012, 0.02, 0.24), 180, 0.22, 0.19, True, "blue", 3)
    # floats, a lifebuoy and oars on the gable the phone sees
    for y, z, c in ((0.30, 0.44, "lead"), (0.36, 0.36, "white"), (0.27, 0.34, "yellow"), (0.40, 0.45, "lead")):
        trim.lathe([(0.004, -0.03), (0.020, -0.022), (0.027, 0), (0.020, 0.022), (0.004, 0.03)], p[c], g, (-x1 - 0.035, y, z), n=10)
        bar((-x1 - 0.03, y, z + 0.02), (-x1 - 0.015, y, 0.51), 0.004, p["rope"], g)
    trim.hoop(0.062, 0.018, p["white"], g, (-x1 - 0.03, 0.0, 0.66), "x", 16)
    for y in (-0.42, -0.36):
        bar((-x1 - 0.10, y, 0), (-x1 - 0.02, y + 0.04, 0.60), 0.012, p["plank"], g)
        box((-x1 - 0.045, -x1 - 0.030), (y + 0.02, y + 0.055), (0.46, 0.60), p["plank"], g, 0.004)
    # the sunny yard: barrels, pots for lobsters, a boat upside down
    trim.barrel(p, g, (0.24, y1 + 0.13, 0), 0.055, 0.13)
    trim.barrel(p, g, (0.36, y1 + 0.17, 0), 0.050, 0.12)
    for k, (x, y) in enumerate(((-0.24, y1 + 0.15), (-0.36, y1 + 0.13), (-0.30, y1 + 0.14))):
        trim.slat_box(p, g, (x, y, 0.07 * (k == 2)), (0.11, 0.09, 0.065), 6 * k, 8 + k)
    trim.rowing_boat(p, (3.62, 2.60, 0.0), 72, "red")


def light(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "harbour light")
    g = group("harbour light", b["at"])
    v, f = kit.lump(11, 3, 0.3, 0.5)
    mesh("rock", v * np.array((0.42, 0.40, 0.22)) + np.array((0, 0, -0.03)), [tuple(int(i) for i in t) for t in f], p["stone"], parent=g)
    n = 20
    foot = trim.Pile(3)
    for row in range(3):
        r = 0.232 - 0.006 * row
        for i in range(12):
            a0, a1 = 2 * math.pi * (i + 0.5 * (row % 2) + 0.02) / 12, 2 * math.pi * (i + 0.5 * (row % 2) + 0.98) / 12
            q = [(k * math.cos(a), k * math.sin(a)) for a, k in ((a0, r), ((a0 + a1) / 2, r * 1.02), (a1, r), (a1, 0.15), (a0, 0.15))]
            z = row * 0.048
            foot.add([(x, y, z) for x, y in q] + [(x, y, z + 0.045) for x, y in q], [(5, 6, 7, 8, 9)] + [(j, (j + 1) % 5, 5 + (j + 1) % 5, 5 + j) for j in range(5)], foot.shade(0.7, 1.35))
    foot.done("foot", p["field stone"], g)
    loft([(0.0, ring(0.215, n)), (0.10, ring(0.205, n)), (0.36, ring(0.178, n)), (0.36, ring(0.179, n)), (0.62, ring(0.155, n)), (0.62, ring(0.156, n)), (0.86, ring(0.138, n))], [p["limed"], p["red"]], g, mats=[0, 0, 0, 1, 1, 0], smooth=40)
    loft([(0.83, ring(0.150, n)), (0.86, ring(0.19, n)), (0.90, ring(0.21, n))], p["stone"], g)
    for i in range(10):
        a = 2 * math.pi * i / 10
        c, s = math.cos(a), math.sin(a)
        bar((0.195 * c, 0.195 * s, 0.90), (0.195 * c, 0.195 * s, 0.99), 0.012, p["white"], g)
        bar((0.142 * c, 0.142 * s, 0.78), (0.19 * c, 0.19 * s, 0.87), 0.016, p["iron"], g)
    for z in (0.945, 0.99):
        tube([(0.195 * math.cos(a), 0.195 * math.sin(a), z) for a in (2 * math.pi * i / 20 for i in range(21))], 0.008, p["white"], g, 4)
    loft([(0.90, ring(0.095, 12)), (1.09, ring(0.095, 12))], p["hot"], g)
    for i in range(6):
        a = 2 * math.pi * i / 6
        bar((0.105 * math.cos(a), 0.105 * math.sin(a), 0.90), (0.105 * math.cos(a), 0.105 * math.sin(a), 1.10), 0.014, p["iron"], g)
    loft([(1.09, ring(0.15, 16)), (1.12, ring(0.145, 16)), (1.22, ring(0.075, 16)), (1.28, ring(0.03, 16)), (1.38, ring(0.008, 16))], p["red"], g, smooth=30)
    window(g, p, (0.19, 0, 0.42), 0, 0.07, 0.11)
    window(g, p, (0.0, -0.165, 0.62), -90, 0.06, 0.10)
    door(g, p, (0.0, -0.205, 0.10), -90, 0.12, 0.22, "blue")
    trim.barrel(p, g, (0.20, 0.22, 0.03), 0.045, 0.11)


def hotel(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "beach hotel")
    x0, y0, _ = b["at"]
    eave, top, y1 = 0.78, 1.14, 0.49
    g = house("beach hotel", (x0, y0, 0), 0, 1.12, 0.98, eave, top, "rose", "slate", p, hip=0.42, seed=17)
    for x in (-0.38, 0.0, 0.38):
        window(g, p, (x, -y1, 0.49), -90, 0.13, 0.20, x != 0, "mint")
        if x:
            window(g, p, (x, -y1, 0.14), -90, 0.13, 0.21, True, "mint", 3 if x < 0 else 5)
    door(g, p, (0, -y1, 0.09), -90, 0.17, 0.29, "blue")
    for y in (-0.29, 0.0, 0.29):
        window(g, p, (0.56, y, 0.49), 0, 0.13, 0.20, y != 0.29, "mint", int(4 + y * 10))
        window(g, p, (0.56, y, 0.14), 0, 0.13, 0.21, True, "mint")
    slope = (top - eave) / y1
    for at, turn in (((0.44, 0.0, 0.862), 0), ((-0.02, -0.34, 0.885), -90)):
        top_window = trim.dormer(p, g, at, turn, 0.22, 0.13, slope, "slate", "rose")
        window(top_window, p, (0.003, 0, 0.015), 0, 0.12, 0.10)
    # a white band between the floors, and a balcony over the door
    for s in (-1, 1):
        box((-0.57, 0.57), sorted((s * y1, s * (y1 + 0.012))), (0.435, 0.460), p["white"], g, 0.003)
        box(sorted((s * 0.56, s * 0.572)), (-0.50, 0.50), (0.435, 0.460), p["white"], g, 0.003)
    pile = trim.Pile(9)
    pile.boards((-0.30, 0.30), (-y1 - 0.20, -y1), (0.445, 0.463), 0, 9)
    pile.done("balcony", p["boards"], g)
    for x in (-0.29, 0.29):
        bar((x, -y1 - 0.19, 0), (x, -y1 - 0.19, 0.60), 0.022, p["white"], g)
        bar((x, -y1, 0.585), (x, -y1 - 0.19, 0.585), 0.014, p["white"], g)
    bar((-0.29, -y1 - 0.19, 0.585), (0.29, -y1 - 0.19, 0.585), 0.018, p["white"], g)
    for i in range(1, 12):
        x = -0.29 + 0.58 * i / 12
        bar((x, -y1 - 0.19, 0.46), (x, -y1 - 0.19, 0.585), 0.009, p["white"], g)
    chimney(g, p, -0.22, 0.10, 0.95, 1.28, 0.12, 2)
    # striped blinds over the lower windows on the sea side
    for y in (-0.29, 0.0, 0.29):
        for i in range(6):
            a, c = y - 0.12 + 0.04 * i, y - 0.08 + 0.04 * i
            quads("blind", [((0.565, a, 0.415), (0.68, a, 0.345), (0.68, c, 0.345), (0.565, c, 0.415)), ((0.68, a, 0.345), (0.683, a, 0.318), (0.683, c, 0.318), (0.68, c, 0.345))], p["blue"] if i % 2 else p["canvas"], g)
    # a deck to the beach, with tables and a line of flags
    deck = trim.Pile(2)
    deck.boards((0.58, 0.90), (-0.48, 0.48), (0.045, 0.065), 1, 16)
    deck.done("deck", p["boards"], g)
    box((0.60, 0.88), (-0.46, 0.46), (-0.06, 0.045), p["timber"], g, 0.004)
    for y in (-0.26, 0.24):
        trim.lathe([(0.030, 0.065), (0.008, 0.075), (0.008, 0.125), (0.058, 0.128), (0.058, 0.136)], p["white"], g, (0.77, y, 0), n=12)
        for s in (-1, 1):
            box((0.745, 0.795), (y + s * 0.095 - 0.022, y + s * 0.095 + 0.022), (0.065, 0.105), p["blue"], g, 0.004)
    for y in (-0.47, 0.47):
        tube([(0.88, y, 0.05), (0.88, y, 0.52)], 0.010, p["white"], g, 6)
    trim.bunting(p, (0.88, -0.47, 0.51), (0.88, 0.47, 0.51), 0.05, 13, g)
    trim.ivy(g, (-0.57, -0.49, 0.02), (0.20, 0, 0), (0, 0, 0.85), (0, -1, 0), 130, 5)
    for x, y, c in ((5.60, -1.95, "red"), (5.88, -2.55, "yellow"), (5.45, -3.05, "blue")):
        parasol(p, x, y, c)


def parasol(p, x, y, colour):
    z = land.height_at([x], [y])[0][0]
    g = group("parasol", (x, y, z), 20, roll=8, lift=6)
    bar((0, 0, 0), (0, 0, 0.30), 0.014, p["white"], g)
    n = 12
    rim = [((0.17 if i % 2 else 0.185) * math.cos(a), (0.17 if i % 2 else 0.185) * math.sin(a), 0.222 if i % 2 else 0.214) for i, a in enumerate(2 * math.pi * i / n for i in range(n))]
    mesh("shade", rim + [(0, 0, 0.285)], [(i, (i + 1) % n, n) for i in range(n)], [p[colour], p["canvas"]], [i % 2 for i in range(n)], None, g)
    # a deck chair and a towel
    pile = trim.Pile(int(x * 10))
    pile.add([(0.10, -0.045, 0.045), (0.10, 0.045, 0.045), (0.26, 0.045, 0.028), (0.26, -0.045, 0.028), (0.34, 0.045, 0.13), (0.34, -0.045, 0.13)], [(0, 1, 2, 3), (3, 2, 4, 5)], trim.BLOOM[int(x * 10) % 4])
    pile.add([(-0.10, -0.16, 0.006), (0.14, -0.20, 0.006), (0.16, -0.10, 0.006), (-0.08, -0.06, 0.006)], [(0, 1, 2, 3)], trim.BLOOM[(int(x * 10) + 2) % 4])
    pile.done("beach things", p["chalk"], g)


def yard(p):
    """Walls, fences, lamps and gear between the houses. Low, and off the ways."""
    at = lambda x, y: (x, y, max(float(land.height_at([x], [y])[0][0]), -0.02))
    trim.dry_wall(p, [(-3.86, -0.21, 0), (-3.86, 0.90, 0), (-1.72, 0.90, 0)], 3)
    trim.dry_wall(p, [(-3.86, -0.21, 0), (-3.12, -0.21, 0)], 5)
    for line in (
        [(-7.95, -0.15), (-7.30, 0.12), (-6.75, 0.10)], [(-6.70, 1.10), (-6.95, 1.60), (-6.90, 2.10)], [(2.45, 0.42), (3.55, 0.42), (3.60, 1.62), (2.50, 1.72)],
        [(-5.05, -2.05), (-4.55, -2.42), (-4.0, -2.78)],
    ):
        fine = [at(*q) for q in line]
        trim.fence(p, fine, len(line) * 3 + int(line[0][0] * 7) % 5)
    for x, y in ((0.30, 0.62), (0.30, -2.02), (2.40, -1.72), (-2.18, -1.36), (4.98, 0.62), (-4.75, 0.45)):
        trim.lamp_post(p, at(x, y), 0.56)
    # the quay by the crane: barrels, boxes, a coil of rope, a net drying
    for x, y, r, h in ((0.12, 2.30, 0.060, 0.15), (0.02, 2.42, 0.060, 0.15), (0.20, 2.46, 0.055, 0.14), (2.42, 0.78, 0.055, 0.14), (2.52, 0.92, 0.055, 0.14)):
        trim.barrel(p, None, at(x, y), r, h)
    trim.barrel(p, None, (0.10, 1.72, 0.055), 0.055, 0.14, 65)
    for k, (x, y, z) in enumerate(((-0.20, 2.62, 0), (-0.02, 2.66, 0), (-0.12, 2.64, 0.12), (2.44, 1.18, 0), (2.44, 1.34, 0), (2.45, 1.26, 0.11))):
        trim.slat_box(p, None, (x, y, z), (0.15, 0.13, 0.115), 9 * k, k)
    for x, y in ((0.28, 1.35), (2.30, -0.10)):
        for k in range(3):
            trim.hoop(0.058 - 0.006 * k, 0.012, p["rope"], None, (x, y, 0.035 + 0.018 * k))
    for x, y0, y1 in ((0.555, 1.44, -0.34), (2.045, 1.16, -0.34)):
        s = 0.012 if x < 1 else -0.012
        trim.ladder((x + s, y0, y1), (x + s, y0, 0.05), 0.12, p["iron"])
    # beach: a jetty with a boat, and one drawn up on the sand
    trim.jetty(p, (6.15, -1.42), (7.25, -1.30), 0.24, -0.10, 4)
    trim.rowing_boat(p, (7.02, -1.58, land.SEA - 0.03), 12, "blue", 4)
    trim.rowing_boat(p, at(6.15, -2.15)[:2] + (at(6.15, -2.15)[2] + 0.01,), -40, "mint", 12)


# ---------- the seven moving parts ----------
def tram(p, at, faces):
    """Nose to +x. An old seaside tram: beaded panels, ribbed roof, people behind lit glass."""
    g = group("tram", at, faces)
    n = 6
    plan = lambda dx, r, w: outline(-0.98 + dx, 0.98 - dx, -w, w, r, n)
    box((-0.80, 0.80), (-0.34, 0.34), (0.10, 0.20), p["iron"], g, 0.02)
    for x in (-0.52, -0.28, 0.28, 0.52):
        for y in (-0.31, 0.31):
            wheel(g, p, x, y, 0.115)
    for s in (-1, 1):
        box((-0.62, -0.18), sorted((s * 0.36, s * 0.39)), (0.10, 0.16), p["iron"], g, 0.008)
        box((0.18, 0.62), sorted((s * 0.36, s * 0.39)), (0.10, 0.16), p["iron"], g, 0.008)
        bar((-0.18, s * 0.40, 0.17), (0.0, s * 0.40, 0.12), 0.014, p["iron"], g)
        bar((0.0, s * 0.40, 0.12), (0.18, s * 0.40, 0.17), 0.014, p["iron"], g)
    loft([(0.17, plan(0.03, 0.27, 0.44)), (0.20, plan(0.0, 0.30, 0.465)), (0.50, plan(0.0, 0.30, 0.465)), (0.51, plan(-0.008, 0.30, 0.472)), (0.545, plan(-0.008, 0.30, 0.472)), (0.55, plan(0.0, 0.30, 0.46))], [p["red"], p["cream"]], g, mats=[0, 0, 0, 1, 1], smooth=40)
    # beads between the panels, a rub rail, a cream line
    round_end = [(a, 0.68 + 0.30 * math.cos(math.radians(a)), 0.165 * (a > 0) - 0.165 * (a < 0) + 0.30 * math.sin(math.radians(a))) for a in (0, 22, -22, 48, -48, 74, -74)]
    for s in (-1, 1):
        for i in range(8):
            x = -0.66 + i * 1.32 / 7
            bar((x, s * 0.466, 0.22), (x, s * 0.466, 0.50), 0.014, p["cream"], g)
        for _, cx, cy in round_end:
            bar((s * cx, cy, 0.22), (s * cx, cy, 0.50), 0.012, p["cream"], g)
    for z, w, m in ((0.235, 0.010, "iron"), (0.440, 0.006, "cream")):
        tube([(x, y, z) for x, y in plan(-0.004, 0.30, 0.469) + plan(-0.004, 0.30, 0.469)[:1]], w, p[m], g, 5, ends=False)
    # the glass band glows, because the lamps inside are already on
    loft([(0.55, plan(0.03, 0.28, 0.435)), (0.86, plan(0.03, 0.28, 0.435))], p["lamp"], g, smooth=40)
    seats = [((-0.66 + (i + 0.5) * 1.32 / 7, s * 0.4385, 0.55), "x", 1.05) for s in (-1, 1) for i in range(7) if (i * 3 + (s > 0)) % 4]
    trim.riders(p, g, seats + [((s * 0.9535, y, 0.55), "y", 1.15) for s, y in ((1, -0.05), (-1, 0.07))], 5)
    for i in range(8):
        x = -0.66 + i * 1.32 / 7
        for y in (-0.445, 0.445):
            bar((x, y, 0.54), (x, y, 0.87), 0.040, p["red"], g)
    for y in (-0.441, 0.441):
        bar((-0.66, y, 0.775), (0.66, y, 0.775), 0.018, p["red"], g)
    for s in (-1, 1):
        for a in (0.0, 38, -38, 78, -78):
            r = 0.27
            cx, cy = 0.68 + r * math.cos(math.radians(a)), (0.165 if a > 0 else -0.165 if a < 0 else 0) + r * math.sin(math.radians(a))
            bar((s * cx, cy, 0.54), (s * cx, cy, 0.87), 0.038 if a else 0.026, p["red"], g)
    # roof: painted canvas over ribs, a cream rim, a lantern deck on top
    loft([(0.85, plan(-0.02, 0.32, 0.485)), (0.885, plan(-0.035, 0.33, 0.50)), (0.915, plan(-0.02, 0.32, 0.485))], p["cream"], g, smooth=40)
    loft([(0.915, plan(0.0, 0.30, 0.465)), (0.965, plan(0.06, 0.27, 0.40)), (1.00, plan(0.17, 0.22, 0.30))], p["red"], g, smooth=60)
    for i in range(10):
        x = -0.68 + i * 1.36 / 9
        for s in (-1, 1):
            tube([(x, s * 0.462, 0.918), (x, s * 0.398, 0.968), (x, s * 0.298, 1.004), (x, s * 0.19, 1.006)], 0.010, p["red"], g, 5)
    for s in (-1, 1):
        for a in (-52, -18, 18, 52):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            tube([(s * (0.68 + 0.29 * c), 0.165 * np.sign(a) + 0.29 * d, 0.920), (s * (0.65 + 0.27 * c), 0.13 * np.sign(a) + 0.27 * d, 0.968), (s * (0.60 + 0.20 * c), 0.08 * np.sign(a) + 0.22 * d, 1.004)], 0.010, p["red"], g, 5)
    inner = lambda d: outline(-0.60 + d, 0.60 - d, -0.19 + d * 0.7, 0.19 - d * 0.7, 0.10 - d * 0.5, n)
    loft([(0.98, inner(0.0)), (1.07, inner(0.0))], p["lamp"], g, smooth=40)
    for i in range(10):
        x = -0.54 + i * 0.12
        for y in (-0.195, 0.195):
            bar((x, y, 0.98), (x, y, 1.07), 0.034, p["cream"], g)
    loft([(1.065, inner(-0.03)), (1.095, inner(-0.03)), (1.118, inner(0.03))], p["cream"], g, smooth=40)
    walk = trim.Pile(7)
    walk.boards((-0.52, 0.52), (-0.105, 0.105), (1.118, 1.130), 1, 5, 0.008, 0.001, (0.8, 1.25))
    walk.done("walkway", p["boards"], g)
    for x in (-0.38, 0.12, 0.38):
        trim.lathe([(0.030, 1.125), (0.030, 1.150), (0.052, 1.152), (0.046, 1.176), (0.012, 1.188)], p["zinc"], g, (x, 0, 0), n=12)
    # where it goes: a board without words, lit from within
    for s in (-1, 1):
        box(sorted((s * 0.80, s * 0.90)), (-0.17, 0.17), (0.955, 1.055), p["iron"], g, 0.010)
        box(sorted((s * 0.895, s * 0.906)), (-0.145, 0.145), (0.975, 1.035), p["lamp"], g, 0.003)
    # the trolley pole leans back, its rope comes down behind
    box((-0.17, -0.03), (-0.055, 0.055), (1.12, 1.165), p["iron"], g, 0.008)
    tube([(-0.10, 0, 1.16), (-0.10, 0, 1.20), (-0.86, 0, 1.40)], 0.014, p["iron"], g, 6)
    trim.lathe([(0.028, -0.010), (0.018, 0), (0.028, 0.010)], p["brass"], g, (-0.87, 0, 1.405), "y", 10)
    bar((-0.84, 0, 1.39), (-0.985, 0.05, 0.90), 0.005, p["rope"], g)
    for x, m in ((0.985, "hot"), (-0.985, "red")):
        lamp = group("lamp", (x, 0, 0.36), 0 if x > 0 else 180, parent=g)
        trim.lathe([(0.066, -0.01), (0.070, 0.018), (0.058, 0.024)], p["brass"], lamp, axis="x")
        trim.lathe([(0.055, 0.0), (0.055, 0.021), (0.030, 0.034)], p[m], lamp, axis="x")
        # a slatted apron keeps feet from the wheels
        for k in range(7):
            y = -0.27 + 0.09 * k
            bar((-0.01, y, -0.13), (0.045 - 0.03 * abs(y) * 2, y, -0.265), 0.020, p["iron"], lamp)
        bar((-0.005, -0.29, -0.135), (-0.005, 0.29, -0.135), 0.024, p["iron"], lamp)
        for y in (-0.20, 0.20):
            trim.lathe([(0.018, -0.02), (0.018, 0.030), (0.036, 0.032), (0.036, 0.042)], p["iron"], lamp, (0, y, -0.075), "x", 10)
    return g


def wheel(g, p, x, y, r, spokes=0, colour="iron"):
    """An iron tyre. With spokes it is a cart wheel, else a disc."""
    s = 0.026
    trim.lathe([(r * 0.78, -s), (r, -s), (r, s), (r * 0.78, s)], p["iron"], g, (x, y, r), "y", 18, 30)
    if spokes:
        for i in range(spokes):
            a = 2 * math.pi * i / spokes
            bar((x, y, r), (x + r * 0.85 * math.cos(a), y, r + r * 0.85 * math.sin(a)), 0.022, p[colour], g)
    trim.lathe([(0.030, -s - 0.016), (0.034, 0), (0.030, s + 0.016)], p["brass"], g, (x, y, r), "y", 10)


def flour_cart(p, at, faces):
    """A small yellow motor wagon with sacks behind the cab. Nose to +x."""
    g = group("flour cart", at, faces)
    for x in (-0.42, 0.40):
        for y in (-0.33, 0.33):
            wheel(g, p, x, y, 0.135, 8, "yellow")
    box((-0.74, 0.74), (-0.24, 0.24), (0.15, 0.24), p["iron"], g, 0.02)
    boards = trim.Pile(21)
    boards.boards((-0.78, 0.20), (-0.45, 0.45), (0.245, 0.275), 0, 11)
    boards.done("floor", p["boards"], g)
    # sides of two boards each, iron straps, a tail board on chains
    for y0, y1 in ((-0.455, -0.430), (0.430, 0.455)):
        for z0, z1 in ((0.285, 0.375), (0.390, 0.480), (0.495, 0.535)):
            box((-0.78, 0.18), (y0, y1), (z0, z1), p["yellow"], g, 0.006)
        s = -1 if y0 < 0 else 1
        for x in (-0.75, -0.44, -0.13, 0.15):
            bar((x, s * 0.460, 0.25), (x, s * 0.460, 0.56), 0.030, p["iron"], g)
            for z in (0.33, 0.435):
                trim.lathe([(0.010, 0), (0.007, s * 0.010)], p["zinc"], g, (x, s * 0.474, z), "y", 6, None)
    for z0, z1 in ((0.285, 0.375), (0.390, 0.480), (0.495, 0.535)):
        box((-0.795, -0.770), (-0.43, 0.43), (z0, z1), p["yellow"], g, 0.006)
    for y in (-0.30, 0, 0.30):
        bar((-0.80, y, 0.27), (-0.80, y, 0.55), 0.026, p["iron"], g)
    rng = np.random.default_rng(2)
    load = [(-0.60, -0.26, 0.28), (-0.60, 0.01, 0.28), (-0.60, 0.28, 0.28), (-0.33, -0.26, 0.28), (-0.33, 0.01, 0.28), (-0.33, 0.28, 0.28), (-0.06, -0.26, 0.28), (-0.06, 0.01, 0.28), (-0.06, 0.28, 0.28), (-0.49, -0.13, 0.44), (-0.47, 0.17, 0.44), (-0.20, -0.14, 0.44), (-0.18, 0.15, 0.44), (-0.34, 0.01, 0.585)]
    for k, (x, y, z) in enumerate(load):
        s = sack(g, p, (0, 0, 0), 0.150, True, "burlap")
        s.location, s.rotation_euler = (x, y, z), (rng.uniform(-0.12, 0.12), rng.uniform(-0.10, 0.10), rng.uniform(-0.35, 0.35) + math.pi * (k % 2))
        layer = s.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
        shade = rng.uniform(0.72, 1.12)
        for v, c in zip(s.data.vertices, layer.data):
            band = 0.42 if abs(v.co.x + 0.045) < 0.017 else 1.0
            c.color = (shade * band, shade * band * 0.97, shade * band * 0.92, 1)
    # ropes over the load
    for x in (-0.46, -0.19):
        tube([(x, -0.465, 0.42), (x, -0.40, 0.50), (x + 0.02, -0.22, 0.635), (x + 0.03, 0, 0.715 if x < -0.3 else 0.655), (x + 0.02, 0.22, 0.640), (x, 0.40, 0.50), (x, 0.465, 0.42)], 0.010, p["rope"], g, 5)
    # cab: beaded boards below, glass above, mudguards, grille
    box((0.21, 0.75), (-0.42, 0.42), (0.25, 0.57), p["yellow"], g, 0.022)
    for s in (-1, 1):
        for i in range(7):
            bar((0.26 + 0.075 * i, s * 0.422, 0.28), (0.26 + 0.075 * i, s * 0.422, 0.55), 0.010, p["yellow"], g)
        box((0.30, 0.36), sorted((s * 0.42, s * 0.436)), (0.455, 0.475), p["brass"], g, 0.004)
        arc = [(0.40 + 0.185 * math.cos(math.radians(a)), 0.135 + 0.185 * math.sin(math.radians(a))) for a in range(5, 176, 17)]
        quads("mudguard", [((x0, s * 0.27, z0), (x0, s * 0.45, z0), (x1, s * 0.45, z1), (x1, s * 0.27, z1)) for (x0, z0), (x1, z1) in zip(arc[:-1], arc[1:])], p["iron"], g)
        box((0.10, 0.22), sorted((s * 0.36, s * 0.46)), (0.150, 0.170), p["plank"], g, 0.005)
    box((0.24, 0.72), (-0.38, 0.38), (0.56, 0.84), p["lamp"], g, 0.02)
    trim.riders(p, g, [((0.7235, 0.17, 0.565), "y", 1.25), ((0.44, -0.3835, 0.565), "x", 1.2), ((0.44, 0.3835, 0.565), "x", 1.2)], 3)
    for x in (0.235, 0.725):
        for y in (-0.385, 0, 0.385):
            bar((x, y, 0.55), (x, y, 0.86), 0.045 if y else 0.028, p["yellow"], g)
    for y in (-0.385, 0.385):
        bar((0.50, y, 0.55), (0.50, y, 0.86), 0.034, p["yellow"], g)
    box((0.745, 0.768), (-0.14, 0.14), (0.29, 0.53), p["brass"], g, 0.008)
    for i in range(6):
        box((0.768, 0.776), (-0.115 + i * 0.042, -0.095 + i * 0.042), (0.31, 0.51), p["iron"], g, 0.002)
    # roof of boards with battens. On it lie a spare wheel, a rolled sheet and a ladder
    loft([(0.84, outline(0.14, 0.82, -0.46, 0.46, 0.06, 3)), (0.875, outline(0.14, 0.82, -0.46, 0.46, 0.06, 3)), (0.905, outline(0.20, 0.76, -0.38, 0.38, 0.05, 3))], p["yellow"], g, smooth=25)
    for x in (0.24, 0.36, 0.48, 0.60, 0.72):
        tube([(x, -0.462, 0.868), (x, -0.38, 0.912), (x, 0.38, 0.912), (x, 0.462, 0.868)], 0.011, p["yellow"], g, 5)
    trim.lathe([(0.085, 0.915), (0.122, 0.915), (0.122, 0.955), (0.085, 0.955), (0.080, 0.930), (0.030, 0.935), (0.026, 0.955)], p["iron"], g, (0.54, -0.17, 0), n=18)
    tube([(0.24, 0.10, 0.950), (0.72, 0.10, 0.950)], 0.040, p["flour"], g, 9)
    for x in (0.32, 0.62):
        trim.hoop(0.043, 0.006, p["rope"], g, (x, 0.10, 0.950), "x", 10, 4)
    trim.ladder((0.18, 0.28, 0.930), (0.80, 0.28, 0.930), 0.13, p["plank"], g, (0, 1, 0), 0.085, 0.016)
    tube([(0.17, -0.34, 0.60), (0.17, -0.34, 1.02)], 0.024, p["iron"], g, 8)
    trim.lathe([(0.034, 1.00), (0.040, 1.05)], p["iron"], g, (0.17, -0.34, 0), n=8)
    for y in (-0.29, 0.29):
        lamp = group("lamp", (0.752, y, 0.42), parent=g)
        trim.lathe([(0.030, -0.01), (0.056, 0.012), (0.060, 0.034), (0.050, 0.038)], p["brass"], lamp, axis="x", n=12)
        trim.lathe([(0.048, 0.030), (0.040, 0.040)], p["hot"], lamp, axis="x", n=12)
    box((0.755, 0.785), (-0.42, 0.42), (0.20, 0.255), p["iron"], g, 0.008)
    return g


def boat(p, at, faces, crate_y):
    """A small coaster: hold in front of the wheelhouse is where the crate stands. Bow to +x."""
    g = group("boat", at, faces)

    def hull(inset, bow=0.90, stern=-0.86, beam=0.46):
        n = 11
        side = []
        for i in range(n):
            t = i / (n - 1)
            x = stern + (bow - stern) * t
            w = beam * (1 - max(0, (t - 0.45) / 0.55) ** 2.1) ** 0.75 * (0.80 + 0.20 * min(1, t / 0.22))
            side.append((x * (1 - inset * 0.25), max(w - inset, 0.004)))
        return [(x, -w) for x, w in side] + [(x, w) for x, w in reversed(side)]

    sheer = [(-0.10, 0.17), (0.02, 0.10), (0.16, 0.05), (0.30, 0.015), (0.32, 0.0), (0.36, 0.0), (0.36, 0.035), (0.27, 0.045)]
    loft([(z, hull(i, 0.90 - i * 0.8)) for z, i in sheer], [p["lead"], p["blue"], p["white"], p["plank"]], g, mats=[0, 0, 1, 1, 2, 2, 2], smooth=40)
    # strakes along the side and a worn cap on the rail
    for z, i in ((0.09, 0.074), (0.16, 0.049), (0.23, 0.031)):
        tube([(x, y, z) for x, y in hull(i, 0.90 - i * 0.8)], 0.006, p["iron"], g, 4)
    tube([(x, y, 0.363) for x, y in hull(0.016)], 0.017, p["plank"], g, 5)
    n = 22
    top = hull(0.045)
    mesh("deck", [(x, y, 0.270) for x, y in top], [tuple(range(n))], p["timber"], parent=g)
    deck = trim.Pile(14)
    for k in range(13):
        y = -0.39 + 0.06 * (k + 0.5)
        run = [x for x in np.linspace(-0.80, 0.80, 81) if abs(y) + 0.03 < np.interp(x, [q[0] for q in top[: n // 2]], [-q[1] for q in top[: n // 2]])]
        if run:
            deck.box((min(run), max(run)), (y - 0.027, y + 0.027), (0.268, 0.278), deck.shade(0.8, 1.35))
    deck.done("deck boards", p["boards"], g)
    # wheelhouse towards the bow, where the crane never reaches
    box((0.12, 0.52), (-0.23, 0.23), (0.27, 0.52), p["white"], g, 0.018)
    for s in (-1, 1):
        for x in (0.22, 0.42):
            trim.lathe([(0.034, 0), (0.034, s * 0.010), (0.024, s * 0.012)], p["brass"], g, (x, s * 0.228, 0.40), "y", 12)
            trim.lathe([(0.023, 0), (0.023, s * 0.014)], p["lamp"], g, (x, s * 0.228, 0.40), "y", 12)
    box((0.112, 0.122), (-0.07, 0.07), (0.285, 0.51), p["blue"], g, 0.004)
    box((0.15, 0.49), (-0.20, 0.20), (0.51, 0.70), p["lamp"], g, 0.012)
    trim.riders(p, g, [((0.4935, -0.05, 0.515), "y", 0.95), ((0.30, -0.2035, 0.515), "x", 0.9), ((0.30, 0.2035, 0.515), "x", 0.9)], 8)
    for x in (0.145, 0.495):
        for y in (-0.205, 0, 0.205):
            bar((x, y, 0.50), (x, y, 0.72), 0.034 if y else 0.022, p["white"], g)
    loft([(0.70, outline(0.07, 0.57, -0.28, 0.28, 0.05, 3)), (0.735, outline(0.07, 0.57, -0.28, 0.28, 0.05, 3)), (0.755, outline(0.11, 0.53, -0.23, 0.23, 0.04, 3))], p["blue"], g, smooth=25)
    for y in (-0.20, -0.10, 0.0, 0.10, 0.20):
        bar((0.09, y, 0.752), (0.55, y, 0.752), 0.012, p["blue"], g)
    trim.hoop(0.058, 0.018, p["lead"], g, (0.45, 0.15, 0.775), "z", 14)
    trim.lathe([(0.014, 0.75), (0.014, 0.80), (0.034, 0.805), (0.034, 0.850), (0.028, 0.855)], p["brass"], g, (0.48, -0.13, 0), n=10)
    trim.lathe([(0.072, 0.75), (0.066, 0.90), (0.069, 0.90), (0.068, 0.955), (0.066, 0.955), (0.066, 0.99), (0.048, 0.99), (0.046, 0.93)], p["lead"], g, (0.20, 0, 0), n=14)
    trim.lathe([(0.0695, 0.900), (0.0685, 0.950)], p["white"], g, (0.20, 0, 0), n=14)
    trim.lathe([(0.070, 0.962), (0.071, 0.995), (0.050, 0.996)], p["iron"], g, (0.20, 0, 0), n=14)
    # mast, stays, a pennant
    tube([(0.62, 0, 0.28), (0.62, 0, 1.08)], [0.020, 0.010], p["plank"], g, 6)
    for end in ((0.88, 0, 0.37), (0.46, 0.27, 0.37), (0.46, -0.27, 0.37)):
        bar((0.62, 0, 0.99), end, 0.007, p["iron"], g)
    mesh("pennant", [(0.62, 0.0, 1.07), (0.62, 0.0, 1.00), (0.47, 0.03, 1.025)], [(0, 1, 2)], p["red"], parent=g)
    # hatch with cleats, fenders, a coil and an anchor on the foredeck
    box((-0.72, 0.02), (-0.34, 0.34), (0.27, 0.315), p["wood"], g, 0.01, "hatch rim")
    for s in (-1, 1):
        for x in (-0.55, -0.22, 0.12):
            trim.hoop(0.054, 0.020, p["iron"], g, (x, s * 0.468, 0.21), "y", 12, 5)
            bar((x, s * 0.455, 0.25), (x, s * 0.44, 0.365), 0.007, p["rope"], g)
    for k in range(2):
        trim.hoop(0.050 - 0.008 * k, 0.012, p["rope"], g, (0.72, 0.03, 0.290 + 0.018 * k), "z", 12, 5)
    trim.barrel(p, g, (0.07, 0.29, 0.278), 0.040, 0.095)
    trim.slat_box(p, g, (0.065, -0.29, 0.278), (0.09, 0.11, 0.06), 0, 31, (0.55, 0.62, 0.68))
    return g


def crate(p, at, held):
    w, h = TOWN["crane"]["crate"]["size"][0] / 2, TOWN["crane"]["crate"]["size"][2]
    g = group("crate", at)
    box((-w + 0.02, w - 0.02), (-w + 0.02, w - 0.02), (0.02, h - 0.02), p["wood"], g, 0.005)
    for k in range(5):
        z = 0.012 + k * (h - 0.02) / 5
        hi = z + (h - 0.02) / 5 - 0.012
        box((-w + 0.01, w - 0.01), (-w + 0.01, w - 0.01), (z, hi), p["plank"], g, 0.006)
    for x in (-w, w - 0.07):
        for y in (-w, w - 0.07):
            box((x, x + 0.07), (y, y + 0.07), (0, h), p["wood"], g, 0.006)
    for z in (0.0, h - 0.055):
        for s in (-1, 1):
            box((-w, w), (s * w - 0.02, s * w + 0.02), (z, z + 0.06), p["wood"], g, 0.006)
            box((s * w - 0.02, s * w + 0.02), (-w, w), (z, z + 0.06), p["wood"], g, 0.006)
    for s in (-1, 1):
        bar((-w + 0.06, s * (w + 0.006), 0.07), (w - 0.06, s * (w + 0.006), h - 0.07), 0.040, p["wood"], g)
        bar((s * (w + 0.006), -w + 0.06, 0.07), (s * (w + 0.006), w - 0.06, h - 0.07), 0.040, p["wood"], g)
    bar((-w + 0.05, -w + 0.05, h), (w - 0.05, w - 0.05, h), 0.045, p["wood"], g)
    # four ropes up to the hook, while it hangs there
    for x in (-1, 1) if held else ():
        for y in (-1, 1):
            tube([(0, 0, h + 0.20), (x * w * 0.98, y * w * 0.98, h + 0.01), (x * w * 1.02, y * w * 1.02, 0.06)], 0.010, p["rope"], g, 5)
    return g


def lattice(a, b, wide, high, mat, parent, bays, w=0.035):
    """A steel girder of four chords and zigzag between a and b (b may be narrower)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < 0.9 else Vector((0, 1, 0))
    up = side.cross(d).normalized()
    end = lambda t, s, u: a.lerp(b, t) + side * s * (wide[0] * (1 - t) + wide[1] * t) / 2 + up * u * (high[0] * (1 - t) + high[1] * t) / 2
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for s, u in corners:
        bar(end(0, s, u), end(1, s, u), w, mat, parent)
    for i in range(bays):
        t0, t1 = i / bays, (i + 1) / bays
        for k in range(4):
            (s0, u0), (s1, u1) = corners[k], corners[(k + 1) % 4]
            if i % 2:
                s0, u0, s1, u1 = s1, u1, s0, u0
            bar(end(t0, s0, u0), end(t1, s1, u1), w * 0.6, mat, parent)
            bar(end(t1, *corners[k]), end(t1, *corners[(k + 1) % 4]), w * 0.6, mat, parent)


def bridge(p, lift):
    b = TOWN["bridge"]
    hx, hy, hz = b["hinge"]
    x1 = b["deck"]["x"][1] - hx
    leaf = group("leaf", b["hinge"], 0, 0, lift)
    n = 17
    for i in range(n):
        x = 0.01 + (x1 - 0.02) * i / n
        box((x, x + (x1 - 0.02) / n - 0.012), (-0.54, 0.54), (-0.035, 0.012), p["plank"], leaf, 0.004)
    for y in (-0.60, 0.545):
        box((0, x1), (y, y + 0.055), (-0.075, 0.055), p["white"], leaf, 0.008)
    box((0.02, x1 - 0.02), (-0.54, 0.54), (-0.075, -0.045), p["lead"], leaf, 0.004)
    box((x1 - 0.035, x1), (-0.60, 0.60), (-0.075, 0.03), p["lead"], leaf, 0.006)
    for y in (-0.3, 0.3):
        box((0, x1), (y - 0.022, y + 0.022), (0.0, 0.055), p["rail"], leaf, 0.006)
    # portal
    g = group("portal", (hx, hy, 0))
    top = b["frame"][2]
    for y in (-0.65, 0.65):
        box((-0.13, 0.13), (y - 0.11, y + 0.11), (-0.02, 0.12), p["stone"], g, 0.015)
        lattice((0, y, 0.1), (0, y, top - 0.12), (0.12, 0.10), (0.17, 0.13), p["white"], g, 6, 0.036)
        wheel_at = group("sheave", (0.0, y, top - 0.02), parent=g)
        c = [(0.10 * math.cos(a), 0.10 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))]
        mesh("sheave", [(a, -0.025, z) for a, z in c] + [(a, 0.025, z) for a, z in c], [tuple(range(16)), tuple(range(16, 32))] + [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)], p["lead"], parent=wheel_at)
        # chain from the sheave to the end of the leaf
        far = Matrix.Rotation(math.radians(-lift), 4, "Y") @ Vector((x1 - 0.12, 0, 0.04))
        tube([(0.09, y * 0.93, top - 0.03), (far.x, y * 0.90, far.z)], 0.010, p["iron"], g, 5)
        box((-0.20, -0.10), (y - 0.08, y + 0.08), (0.62 - lift / 160, 0.95 - lift / 160), p["iron"], g, 0.01)
        bar((-0.15, y, 0.9 - lift / 160), (-0.09, y, top - 0.02), 0.012, p["iron"], g)
    box((-0.07, 0.07), (-0.70, 0.70), (top - 0.14, top - 0.03), p["white"], g, 0.012)
    for y in (-0.42, 0.42):
        lamp = group("lamp", (0.075, y, top - 0.085), parent=g)
        box((0, 0.03), (-0.035, 0.035), (-0.035, 0.035), p["hot"], lamp, 0.008)


def crane(p, faces, crate_at, holding):
    """The strongest colour on the shore: orange, so that it stands out from grass, sea and sky."""
    c = TOWN["crane"]
    g = group("crane", c["at"])
    top, paint_it = c["height"], p["orange"]
    box((-0.45, 0.45), (-0.45, 0.45), (-0.02, 0.10), p["tide"], g, 0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((sx * 0.31 - 0.07, sx * 0.31 + 0.07), (sy * 0.31 - 0.07, sy * 0.31 + 0.07), (0.10, 0.17), p["stone"], g, 0.012)
    lattice((0, 0, 0.14), (0, 0, 1.42), (0.62, 0.40), (0.62, 0.40), paint_it, g, 3, 0.088)
    trim.ladder((0.26, 0.0, 0.16), (0.21, 0.0, 1.42), 0.12, p["iron"], g)
    turn = group("crane top", (0, 0, 0), faces, parent=g)
    loft([(1.40, ring(0.28, 18)), (1.48, ring(0.28, 18))], p["iron"], turn)
    # machine house behind, with ribs and a roof of tin. The driver sits in front
    box((-0.56, 0.16), (-0.24, 0.24), (1.48, 1.86), paint_it, turn, 0.015)
    for s in (-1, 1):
        for i in range(8):
            x = -0.52 + 0.085 * i
            bar((x, s * 0.242, 1.50), (x, s * 0.242, 1.85), 0.020, paint_it, turn)
        box((-0.36, -0.12), sorted((s * 0.240, s * 0.256)), (1.60, 1.76), p["iron"], turn, 0.004)
    for y in (-0.16, 0.0, 0.16):
        bar((-0.565, y, 1.50), (-0.565, y, 1.85), 0.020, paint_it, turn)
    loft([(1.86, outline(-0.60, 0.20, -0.28, 0.28, 0.02, 1)), (1.885, outline(-0.60, 0.20, -0.28, 0.28, 0.02, 1)), (1.93, outline(-0.50, 0.10, -0.10, 0.10, 0.02, 1))], paint_it, turn, smooth=20)
    for x in (-0.50, -0.38, -0.26, -0.14, -0.02, 0.10):
        for s in (-1, 1):
            bar((x, s * 0.28, 1.888), (x, s * 0.10, 1.935), 0.014, paint_it, turn)
    box((0.10, 0.36), (-0.24, 0.02), (1.52, 1.84), p["lamp"], turn, 0.012)
    trim.riders(p, turn, [((0.3635, -0.11, 1.58), "y", 1.2)], 1)
    for y in (-0.24, -0.11, 0.02):
        bar((0.357, y, 1.50), (0.357, y, 1.86), 0.030 if y != -0.11 else 0.018, paint_it, turn)
    box((0.09, 0.372), (-0.252, 0.032), (1.50, 1.60), paint_it, turn, 0.008)
    box((0.08, 0.40), (-0.27, 0.05), (1.84, 1.875), p["cream"], turn, 0.01)
    weights = trim.Pile(2)
    for k in range(4):
        weights.box((-0.80, -0.575), (-0.215 + 0.108 * k, -0.115 + 0.108 * k), (1.47, 1.80), weights.shade(0.8, 1.2))
    weights.done("counterweight", p["field stone"], turn)
    reach = math.hypot(crate_at[0] - c["at"][0], crate_at[1] - c["at"][1])
    if not holding:
        reach = 2.80
    tip = Vector((max(reach, 1.2), 0, top - 0.10))
    lattice((0.10, 0, 1.86), tip, (0.34, 0.16), (0.30, 0.14), paint_it, turn, 7, 0.066)
    trim.lathe([(0.075, -0.035), (0.050, -0.012), (0.050, 0.012), (0.075, 0.035)], p["iron"], turn, tuple(tip), "y", 14)
    mast = Vector((-0.16, 0, top + 0.05))
    for y in (-0.12, 0.12):
        bar((-0.02, y, 1.9), mast, 0.050, paint_it, turn)
        bar((-0.48, y, 1.9), mast, 0.050, paint_it, turn)
        bar(mast, tip + Vector((0, y * 0.3, 0.05)), 0.010, p["iron"], turn)
        bar(mast, (-0.70, y, 1.80), 0.010, p["iron"], turn)
    hook = (crate_at[2] + c["crate"]["size"][2] + 0.36) if holding else 1.12
    bar(tip, (tip.x, 0, hook), 0.012, p["iron"], turn)
    trim.lathe([(0.055, -0.024), (0.055, 0.024)], p["orange"], turn, (tip.x, 0, hook - 0.03), "y", 12)
    trim.lathe([(0.020, -0.032), (0.020, 0.032)], p["iron"], turn, (tip.x, 0, hook - 0.03), "y", 8)
    tube([(tip.x, 0, hook - 0.08), (tip.x + 0.034, 0, hook - 0.14), (tip.x + 0.010, 0, hook - 0.19), (tip.x - 0.040, 0, hook - 0.16)], 0.014, p["iron"], turn, 5)


def mill(p, turned):
    m = TOWN["mill"]
    g = group("mill", m["at"], m["faces"])
    n = 24
    loft([(-0.05, ring(0.77, n)), (0.16, ring(0.75, n))], p["stone"], g, smooth=40)
    foot = trim.Pile(13)
    for row in range(3):
        k = 30
        for i in range(k):
            a0, a1 = 2 * math.pi * (i + 0.5 * (row % 2) + 0.03) / k, 2 * math.pi * (i + 0.5 * (row % 2) + 0.97) / k
            r, z = 0.790 - 0.010 * row + foot.rng.uniform(-0.006, 0.008), -0.03 + 0.072 * row
            q = [(r * math.cos(a0), r * math.sin(a0)), (r * math.cos(a1), r * math.sin(a1)), (0.70 * math.cos(a1), 0.70 * math.sin(a1)), (0.70 * math.cos(a0), 0.70 * math.sin(a0))]
            foot.add([(x, y, z) for x, y in q] + [(x, y, z + 0.067) for x, y in q], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], foot.shade(0.6, 1.35, 0.07))
    foot.done("foot", p["field stone"], g)
    loft([(0.16, ring(0.735, n)), (0.75, ring(0.665, n)), (1.5, ring(0.590, n)), (2.42, ring(0.515, n)), (2.50, ring(0.55, n))], p["lime"], g, smooth=40)
    # a wooden gallery
    loft([(0.975, ring(0.89, n)), (1.00, ring(0.89, n))], p["timber"], g)
    deck = trim.Pile(15)
    for i in range(44):
        a0, a1 = 2 * math.pi * (i + 0.04) / 44, 2 * math.pi * (i + 0.96) / 44
        z = 1.018 + deck.rng.uniform(-0.003, 0.004)
        deck.add([(r * math.cos(a), r * math.sin(a), h) for h in (z, 0.99) for r, a in ((0.60, a0), (0.905, a0), (0.905, a1), (0.60, a1))], [(0, 1, 2, 3), (1, 5, 6, 2)], deck.shade(0.65, 1.35))
    deck.done("gallery", p["boards"], g)
    for i in range(n // 2):
        a = 2 * math.pi * i / (n // 2)
        c, s = math.cos(a), math.sin(a)
        bar((c * 0.88, s * 0.88, 1.02), (c * 0.88, s * 0.88, 1.20), 0.022, p["white"], g)
        bar((c * 0.64, s * 0.64, 0.74), (c * 0.86, s * 0.86, 0.98), 0.030, p["wood"], g)
    tube([(0.88 * math.cos(a), 0.88 * math.sin(a), 1.20) for a in (2 * math.pi * i / n for i in range(n + 1))], 0.013, p["white"], g, 4)
    # a cap of old shingles
    prof = [(2.48, 0.62), (2.54, 0.60), (2.68, 0.55), (2.82, 0.46), (2.95, 0.33), (3.04, 0.19), (3.09, 0.03)]
    cap = trim.Pile(4)
    rng = cap.rng
    for (z0, r0), (z1, r1) in zip(prof[:-1], prof[1:]):
        k = max(8, round(2 * math.pi * r0 / 0.095))
        for i in range(k):
            a0, a1 = 2 * math.pi * (i + 0.04) / k, 2 * math.pi * (i + 0.96) / k
            o = rng.uniform(0.014, 0.034)
            cap.add([((r0 + o) * math.cos(a0), (r0 + o) * math.sin(a0), z0 - 0.02), ((r0 + o) * math.cos(a1), (r0 + o) * math.sin(a1), z0 - 0.02), (r1 * math.cos(a1), r1 * math.sin(a1), z1 + 0.012), (r1 * math.cos(a0), r1 * math.sin(a0), z1 + 0.012)], [(0, 1, 2, 3)], cap.shade(0.34, 0.80, 0.08) * (1.6 if rng.random() < 0.07 else 1))
    cap.done("cap", p["slate"], g)
    loft([(z - 0.02, ring(r - 0.01, n)) for z, r in prof], p["wood"], g)
    hx = math.hypot(m["hub"][0] - m["at"][0], m["hub"][1] - m["at"][1])
    tube([(0.2, 0, m["hub"][2]), (hx + 0.06, 0, m["hub"][2])], 0.062, p["wood"], g, 8)
    for a, z, lit in ((-40, 1.45, True), (55, 0.45, True), (-75, 0.45, True), (20, 1.95, True), (100, 1.5, False)):
        r = 0.735 - 0.092 * z
        window(g, p, (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z), a, 0.16, 0.25, lit)
    door(g, p, (0.725, 0, 0.12), 0, 0.26, 0.44, "blue")
    # sails: a stock, cross bars and set canvas
    hub = m["hub"]
    for k in range(4):
        s = group("sail", hub, m["faces"], turned + 90 * k)
        long = m["sails"]
        tube([(0.03, 0, 0), (0.03, long, 0)], [0.036, 0.018], p["wood"], s, 6)
        for i in range(9):
            y = 0.22 + (long - 0.26) * i / 8
            bar((0.03, y, -0.07), (0.03, y, 0.35), 0.014, p["wood"], s)
        for z in (-0.07, 0.14, 0.35):
            bar((0.03, 0.22, z), (0.03, long - 0.04, z), 0.014, p["wood"], s)
        rows = 6
        verts = [(0.045 + 0.030 * math.sin(math.pi * j / rows), 0.24 + (long - 0.32) * j / rows, z) for j in range(rows + 1) for z in (0.02, 0.18, 0.335)]
        verts = [(x + (0.018 if i % 3 == 1 else 0), y, z) for i, (x, y, z) in enumerate(verts)]
        mesh("canvas", verts, [(3 * j + i, 3 * j + i + 1, 3 * j + i + 4, 3 * j + i + 3) for j in range(rows) for i in range(2)], p["canvas"], None, 80, s)
    trim.barrel(p, g, (0.86, 0.52, 0), 0.06, 0.15)
    trim.ivy(g, (-0.20, -0.80, 0.0), (0.62, 0.16, 0), (0.05, 0.10, 0.85), (0.3, -0.95, 0), 260, 11)
    # sacks waiting at the foot
    for x, y, r in ((0.95, -0.30, 0.09), (1.02, -0.12, 0.08), (0.90, 0.32, 0.085)):
        sack(g, p, (x, y, 0), r)


def signal(p, points):
    s = TOWN["signal"]
    g = group("signal", s["at"], s["faces"])
    box((-0.17, 0.17), (-0.17, 0.17), (-0.03, 0.12), p["stone"], g, 0.02)
    lattice((0, 0, 0.1), (0, 0, s["height"] - 0.10), (0.17, 0.10), (0.17, 0.10), p["white"], g, 9, 0.030)
    loft([(s["height"] - 0.10, ring(0.07, 10)), (s["height"] - 0.04, ring(0.075, 10)), (s["height"] + 0.06, ring(0.012, 10))], p["lead"], g)
    arm = group("arm", (0.0, -0.10, 1.88), 0, 0, points, parent=g)
    L = s["arm"]
    cuts = [-0.10, L * 0.66, L * 0.80, L]
    for k, m in enumerate(("red", "white", "red")):
        x0, x1 = cuts[k], cuts[k + 1]
        w0, w1 = 0.105 + 0.025 * k, 0.105 + 0.025 * (k + 1)
        v = [(x, y, z) for y in (-0.022, 0.022) for x, z in ((x0, -w0), (x1, -w1), (x1, w1), (x0, w0))]
        mesh("arm", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], p[m], parent=arm)
    lamp = group("lens", (0.03, -0.03, 0), parent=arm)
    c = [(0.06 * math.cos(a), 0.0, 0.06 * math.sin(a)) for a in (2 * math.pi * i / 14 for i in range(14))]
    mesh("lens", c, [tuple(range(14))], p["hot"], parent=lamp)


# ---------- the dial, the screw and the key ----------
SECONDS = 20


def dial(p, now, sun, level):
    """A ring of twenty standing stones on a reef. The brass screw stands in the middle,
    and its shadow is the hand. Turning the ring turns time.
    `level` is the way that is up on the screen, in degrees: the numbers keep it, however the ring turns."""
    x, y = land.DIAL
    g = group("dial", (x, y, -0.16))
    g.scale = (land.DIAL_SCALE,) * 3
    R = land.DIAL_R / land.DIAL_SCALE
    n = 96
    # the whole ring is turned so that `now` lies in the screw's shadow
    shade = math.atan2(-sun.y, -sun.x)
    loft([(-0.35, ring(R + 0.07, n)), (-0.10, ring(R + 0.05, n)), (0.0, ring(R + 0.04, n))], p["tide"], g, smooth=30)
    kerb_in, kerb_out = R * 0.905, R + 0.05
    for i in range(SECONDS):
        a0, a1 = [2 * math.pi * (i + k) / SECONDS + shade for k in (0.012, 0.988)]
        arc = [a0 + (a1 - a0) * j / 6 for j in range(7)]
        band = lambda r0, r1: [(r0 * math.cos(a), r0 * math.sin(a)) for a in reversed(arc)] + [(r1 * math.cos(a), r1 * math.sin(a)) for a in arc]
        loft([(-0.05, band(kerb_in, kerb_out)), (0.075, band(kerb_in, kerb_out)), (0.095, band(kerb_in + 0.02, kerb_out - 0.025))], p["pale"], g, smooth=None)
    at = lambda sec: shade + 2 * math.pi * (now - sec) / SECONDS
    inner, outer = R * 0.615, R * 0.885
    disc = lambda r0, r1, z, mat, name, k=96: mesh(
        name,
        [(r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), z) for i in range(k + 1) for r in (r0, r1)],
        [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(k)], mat, parent=g)
    # the floor: flags in rings, dark joints
    rng = np.random.default_rng(6)
    floor = inner - 0.045
    for r0, r1, m in ((0.16, 0.40, 7), (0.41, floor, 16)):
        for i in range(m):
            a0, a1 = 2 * math.pi * (i + 0.02) / m, 2 * math.pi * (i + 0.98) / m
            top = 0.075 + rng.uniform(-0.004, 0.004)
            arc = [a0 + (a1 - a0) * j / 5 for j in range(6)]
            pts = [(r0 * math.cos(a), r0 * math.sin(a)) for a in arc][::-1] + [(r1 * math.cos(a), r1 * math.sin(a)) for a in arc]
            loft([(0.04, pts), (top, pts)], p["pale"], g, smooth=None)
    # the amber channel: what has run is full and bright, what is to come is an empty groove
    disc(floor - 0.01, kerb_in + 0.03, 0.052, p["pool"], "groove")
    whole = int(math.floor(now))
    for sec in range(whole + 1):
        end = min(sec + 1, now)
        if end - sec < 0.02:
            continue
        a0, a1 = at(sec) - 0.010, at(end) + (0.010 if end == sec + 1 else 0)
        k = 6
        arc = [a0 + (a1 - a0) * j / k for j in range(k + 1)]
        big = [(inner * math.cos(a), inner * math.sin(a)) for a in arc] + [(outer * math.cos(a), outer * math.sin(a)) for a in reversed(arc)]
        mid = (math.cos((a0 + a1) / 2) * (inner + outer) / 2, math.sin((a0 + a1) / 2) * (inner + outer) / 2)
        small = [(mid[0] + (px - mid[0]) * 0.93, mid[1] + (py - mid[1]) * 0.93) for px, py in big]
        block = loft([(0.05, big), (0.135, big), (0.165, small)], p["amber"], g, smooth=None)
        honey(block, mid, (math.cos(shade), math.sin(shade)), 0.20, rng.uniform(0.85, 1.10) if sec < whole else 1.25)
    for i in range(SECONDS):
        a = at(i)
        five = i % 5 == 0
        h = 0.34 if i == 0 else 0.26 if five else 0.15
        s = group("standing stone", (R * 0.968 * math.cos(a), R * 0.968 * math.sin(a), 0.05), math.degrees(a), rng.uniform(-3, 3), rng.uniform(-3, 3), g)
        w, d = (0.110, 0.060) if five else (0.055, 0.042)
        v, f = kit.lump(40 + i, 2, 0.25, 1.0)
        v = np.sign(v) * np.abs(v) ** 0.62
        mesh("stone", v * np.array((d, w, h * 0.55)) + np.array((0, 0, h * 0.42 + 0.04)), [tuple(int(q) for q in t) for t in f], p["pale"], None, 35, s)
        if five:
            numeral(str(i), p, g, (0.70 * math.cos(a), 0.70 * math.sin(a)), level)
    # the hand: the shadow of the shaft, made darker, with a point that stops at the kerb
    way, across = Vector((math.cos(shade), math.sin(shade), 0)), Vector((-math.sin(shade), math.cos(shade), 0))
    half = 0.088
    strip = lambda r0, r1, z, w0, w1: mesh("hand", [way * r + across * s * w + Vector((0, 0, z)) for r, w in ((r0, w0), (r1, w1)) for s in (-1, 1)], [(0, 1, 3, 2)], p["shade"], parent=g)
    # three sheets, each a little narrower than the last: the edge of a shadow is never hard
    for k in range(3):
        w, z = half + 0.013 * (1 - k), 0.001 * k
        for thing in (strip(0.10, floor, 0.084 + z, w, w), strip(floor, kerb_in, 0.172 + z, w, w * 1.04), strip(kerb_in, kerb_out - 0.01, 0.099 + z, w * 1.04, 0.012)):
            thing.visible_shadow = False
    screw(p, g, (0, 0, 0.07), 1.30)


def _bow(cx, cz, rx, rz, start, stop, n):
    return [(cx + rx * math.cos(math.radians(a)), cz + rz * math.sin(math.radians(a))) for a in (start + (stop - start) * i / n for i in range(n + 1))]


STROKES = {
    "0": [_bow(0.5, 0.5, 0.45, 0.5, 90, 465, 26)],
    "1": [[(0.14, 0.76), (0.58, 1.02)], [(0.56, 1), (0.56, 0)]],
    "5": [[(0.90, 1), (0.20, 1)], [(0.22, 1.03), (0.13, 0.50)], _bow(0.47, 0.32, 0.45, 0.325, 137, -140, 18)],
}


def numeral(text, p, parent, at, level, size=0.34):
    """A round of white stone with a dark number let in. It turns against the ring, so the number stays upright."""
    g = group("numeral", (*at, 0.0), level - 90, parent=parent)
    loft([(0.06, ring(0.265, 28)), (0.098, ring(0.265, 28)), (0.108, ring(0.250, 28))], p["white_stone"], g, smooth=30)
    wide = size * 0.60
    step = wide * 1.22
    for k, ch in enumerate(text):
        left = (k - len(text) / 2) * step + (step - wide) / 2
        for line in STROKES[ch]:
            tube([(left + x * wide, (z - 0.5) * size, 0.100) for x, z in line], 0.030, p["inlay"], g, 8)


def screw(p, parent, at, size):
    """The one screw: a slotted brass screw, twice as tall as a house, half driven into the rock."""
    g = group("the screw", at, 24, parent=parent)
    r, h = 0.088 * size, 0.98 * size
    turns, n = 7, 18
    # thread as one long ridge around the shaft
    rows = turns * n
    prof = ((0.0, 0.70), (0.34, 0.72), (0.54, 1.22), (0.64, 1.22), (0.86, 0.72))
    verts, faces = [], []
    pitch = h * 0.80 / turns
    for i in range(rows + 1):
        a = 2 * math.pi * i / n
        for t, k in prof:
            z = -0.05 + pitch * (i / n + t)
            verts.append((r * k * math.cos(a), r * k * math.sin(a), z))
    q = len(prof)
    for i in range(rows):
        for k in range(q - 1):
            faces.append((i * q + k, (i + 1) * q + k, (i + 1) * q + k + 1, i * q + k + 1))
        if i + n <= rows:
            faces.append((i * q + q - 1, (i + 1) * q + q - 1, (i + 1 + n) * q if i + 1 + n <= rows else (i + n) * q, (i + n) * q))
    mesh("thread", verts, faces, p["brass"], None, 40, g)
    loft([(-0.05, ring(r * 0.72, 20)), (h, ring(r * 0.72, 20))], p["brass"], g)
    head = [(h - 0.02, r * 0.95), (h + 0.055, r * 2.35), (h + 0.095, r * 2.45), (h + 0.145, r * 2.20), (h + 0.172, r * 1.55)]
    top = loft([(z, ring(k, 40)) for z, k in head], p["brass"], g, smooth=45)
    # the slot is a real cut, with a dark floor
    w, floor = r * 0.40, h + 0.085
    knife = box((-r * 3, r * 3), (-w, w), (floor, h + 0.3), p["brass"], g, 0.0005)
    knife.hide_render = True
    cut = top.modifiers.new("slot", "BOOLEAN")
    cut.object, cut.operation = knife, "DIFFERENCE"
    box((-r * 2.25, r * 2.25), (-w, w), (floor - 0.004, floor + 0.004), p["inlay"], g, 0.001)
    return g


def key(p):
    """The key that winds the island: bronze, green with age, standing out of the rock."""
    k = TOWN["key"]
    g = group("key", (5.42, k["at"][1] + 0.05, -0.06), 0, -14, 2)
    tube([(-0.5, 0, 0), (0.42, 0, 0)], 0.085, p["bronze"], g, 14)
    for x in (0.02, 0.30):
        t = [(x, 0.115 * math.cos(a), 0.115 * math.sin(a)) for a in (2 * math.pi * i / 18 for i in range(19))]
        tube(t, 0.030, p["bronze"], g, 6)
    # two flat wings, each with a small eye: a clock key, not a pair of scissors
    n, prof = 32, ((0.150, -0.050), (0.150, 0.050), (0.165, 0.066), (0.215, 0.050), (0.265, 0.050), (0.300, 0.070), (0.330, 0.055), (0.330, -0.055), (0.300, -0.070), (0.165, -0.066))
    for s in (-1, 1):
        verts = [(0.60 + r * (0.86 + 0.10 * s * math.sin(a)) * math.cos(a), s * 0.345 + r * 1.12 * math.sin(a), z) for a in (2 * math.pi * i / n for i in range(n)) for r, z in prof]
        q = len(prof)
        mesh("wing", verts, [(i * q + k, ((i + 1) % n) * q + k, ((i + 1) % n) * q + (k + 1) % q, i * q + (k + 1) % q) for i in range(n) for k in range(q)], p["bronze"], None, 32, g)
    box((0.34, 0.80), (-0.085, 0.085), (-0.085, 0.085), p["bronze"], g, 0.03)
    trim.lathe([(0.060, 0.80), (0.075, 0.83), (0.060, 0.88), (0.020, 0.90)], p["bronze"], g, axis="x")
