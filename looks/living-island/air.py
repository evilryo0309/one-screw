"""What lives and drifts: gulls, sheep, people, smoke, clouds and the shadows of clouds."""
import math
from pathlib import Path

import bpy
import numpy as np

import kit
import land
from kit import group, loft, mesh, paint, ring

HERE = Path(__file__).parent


def gulls(places):
    """x, y, z, heading, bank, how far the wings are up."""
    white = paint("gull", (0.90, 0.86, 0.78), 0.7, worn=(0.80, 0.74, 0.66))
    grey = paint("gull back", (0.42, 0.43, 0.46), 0.7)
    for x, y, z, heading, bank, up in places:
        g = group("gull", (x, y, z), heading, bank)
        s = 0.15
        loft([(0, ring(0.001, 6)), (0.03 * s * 8, ring(0.018, 6)), (0.16, ring(0.016, 6)), (0.21, ring(0.003, 6))], white, g).rotation_euler = (0, math.radians(90), 0)
        for side in (-1, 1):
            w = [(0.13, 0, 0.0), (0.05, 0, 0.0), (0.16, side * s * 0.62, up * 0.07), (0.075, side * s * 0.62, up * 0.07), (0.085, side * s * 1.55, up * 0.02), (0.055, side * s * 1.50, up * 0.02)]
            mesh("wing", w, [(0, 1, 3, 2), (2, 3, 5, 4)], [white, grey], [0, 1], None, g)


def people(places):
    """Tiny, but their long shadows tell how big the island is."""
    skin = paint("skin", (0.50, 0.29, 0.18), 0.8)
    coats = [paint(f"coat {i}", c, 0.9) for i, c in enumerate([(0.70, 0.10, 0.05), (0.04, 0.12, 0.30), (0.80, 0.72, 0.55), (0.75, 0.42, 0.06), (0.10, 0.10, 0.10)])]
    for i, (x, y) in enumerate(places):
        z = land.height_at([x], [y])[0][0]
        g = group("person", (x, y, max(z, 0)), i * 77)
        loft([(0, ring(0.026, 7, squash=0.7)), (0.10, ring(0.030, 7, squash=0.7)), (0.18, ring(0.040, 7, squash=0.7)), (0.205, ring(0.018, 7))], coats[i % 5], g)
        loft([(0.20, ring(0.010, 7)), (0.225, ring(0.026, 7)), (0.255, ring(0.024, 7)), (0.27, ring(0.008, 7))], skin, g)


def sheep(places):
    wool = paint("wool", (0.60, 0.52, 0.40), 0.95, worn=(0.42, 0.34, 0.24), scale=14, bump=0.01, grime=0.5)
    dark = paint("sheep face", (0.05, 0.04, 0.035), 0.9)
    for i, (x, y) in enumerate(places):
        z = land.height_at([x], [y])[0][0]
        g = group("sheep", (x, y, z + 0.055), i * 131 % 360)
        v, f = kit.lump(60 + i, 2, 0.3, 1, faceted=False)
        mesh("wool", v * np.array((0.085, 0.052, 0.050)), [tuple(int(q) for q in t) for t in f], wool, None, 80, g)
        v, f = kit.lump(80 + i, 1, 0.1, 1, faceted=False)
        mesh("face", v * np.array((0.030, 0.020, 0.024)) + np.array((0.09, 0, 0.015)), [tuple(int(q) for q in t) for t in f], dark, None, 80, g)


def cloud_shadows(sun, patches):
    """Something the camera never sees dims the sun over these places. x, y, rx, ry, how dark."""
    high = 14.0
    mat = bpy.data.materials.new("cloud shadow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    m = lambda op, *v: kit.maths(nt, op, *v)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    part = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], part.inputs[0])
    t = high / sun.z
    gx, gy = m("SUBTRACT", part.outputs[0], sun.x * t), m("SUBTRACT", part.outputs[1], sun.y * t)
    dark = kit.cloud_mask(nt, gx, gy, patches)
    clear = m("SUBTRACT", 1.0, dark)
    rgb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(clear, rgb.inputs[i])
    through = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(rgb.outputs[0], through.inputs[0])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(through.outputs[0], out.inputs[0])
    cx, cy = sun.x * t, sun.y * t
    s = 45
    veil = mesh("cloud shadow", [(cx - s, cy - s, high), (cx + s, cy - s, high), (cx + s, cy + s, high), (cx - s, cy + s, high)], [(0, 1, 2, 3)], mat)
    for flag in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission"):
        setattr(veil, flag, False)


def sprite(name, picture, at, wide, camera, strength=4.0, turn=0.0, fade=1.0):
    """A painted cloud or puff on a card that faces the camera."""
    file = HERE / "sky" / picture
    img = bpy.data.images.load(str(file), check_existing=True)
    mat = bpy.data.materials.get(f"{picture} {strength} {fade}") or bpy.data.materials.new(f"{picture} {strength} {fade}")
    if not mat.use_nodes or "card" not in mat.node_tree.nodes:
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name, tex.image = "card", img
        glow, clear = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
        glow.inputs[1].default_value = strength
        both, out = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(tex.outputs[0], glow.inputs[0])
        nt.links.new(kit.maths(nt, "MULTIPLY", tex.outputs[1], fade), both.inputs[0])
        nt.links.new(clear.outputs[0], both.inputs[1])
        nt.links.new(glow.outputs[0], both.inputs[2])
        nt.links.new(both.outputs[0], out.inputs[0])
    w, h = wide / 2, wide / 2 * img.size[1] / img.size[0]
    data = bpy.data.meshes.new(name)
    data.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    layer = data.uv_layers.new(name="uv")
    for i, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        layer.data[i].uv = uv
    data.materials.append(mat)
    card = kit.link(bpy.data.objects.new(name, data))
    card.location = at
    card.rotation_euler = camera.rotation_euler
    card.rotation_euler.rotate_axis("Z", math.radians(turn))
    for flag in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
        setattr(card, flag, False)
    return card
