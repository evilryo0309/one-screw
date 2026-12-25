"""Shapes cut and folded from card, for the white-paper look. Lengths are metres of town/layout.json."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = math.tau
CARD = 0.035
# for the browser: no bevels, which are finer than a pixel there, and the cut edge of a card is a paper of its own
LIVE = False
_stack = []
_mats = {}


class group:
    """What is made inside `with group(...)` hangs on one empty, so a moving part stays one rigid object."""

    def __init__(self, name, at=(0, 0, 0), faces=0.0, rot=None, scale=1.0):
        self.thing = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.thing)
        self.thing.location = at
        self.thing.rotation_euler = rot or (0, 0, math.radians(faces))
        self.thing.scale = (scale,) * 3
        if _stack:
            self.thing.parent = _stack[-1]

    def __enter__(self):
        _stack.append(self.thing)
        return self.thing

    def __exit__(self, *_):
        _stack.pop()


def add(name, data, mat, at=(0, 0, 0), rot=(0, 0, 0)):
    data.materials.clear()
    data.materials.append(mat)
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    thing.location, thing.rotation_euler = at, rot
    if _stack:
        thing.parent = _stack[-1]
    return thing


# ---------------------------------------------------------------- the two papers, the hole and the screw


# the plan was folded to fit an envelope: A4, at 5 cm to the metre
CREASES = ((4.2, 0.35), (5.94, 0.3))
CREASE_SLOPE = 0.034


def _creases(tree, where):
    """Height of a sheet that was folded and laid open again: each panel leans a little, up and down in turn."""
    axes = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(where, axes.inputs[0])
    total = None
    for axis, (panel, start) in enumerate(CREASES):
        move = tree.nodes.new("ShaderNodeMath")
        move.inputs[1].default_value = -start
        tree.links.new(axes.outputs[axis], move.inputs[0])
        wave = tree.nodes.new("ShaderNodeMath")
        wave.operation = "PINGPONG"
        wave.inputs[1].default_value = panel
        tree.links.new(move.outputs[0], wave.inputs[0])
        # the fold itself: a fine groove where one panel ends
        near = tree.nodes.new("ShaderNodeMath")
        near.operation = "PINGPONG"
        near.inputs[1].default_value = panel / 2
        tree.links.new(move.outputs[0], near.inputs[0])
        groove = tree.nodes.new("ShaderNodeMapRange")
        groove.interpolation_type = "SMOOTHSTEP"
        for i, v in zip((1, 2, 3, 4), (0, 0.022, -0.12, 0)):
            groove.inputs[i].default_value = v
        tree.links.new(near.outputs[0], groove.inputs[0])
        fold = tree.nodes.new("ShaderNodeMath")
        tree.links.new(wave.outputs[0], fold.inputs[0])
        tree.links.new(groove.outputs[0], fold.inputs[1])
        wave = fold
        if total:
            both = tree.nodes.new("ShaderNodeMath")
            tree.links.new(total, both.inputs[0])
            tree.links.new(wave.outputs[0], both.inputs[1])
            total = both.outputs[0]
        else:
            total = wave.outputs[0]
    return total


def _material(name, rgb, rough=1.0, metal=0.0, grain=1.0, sheen=0.0, creased=False):
    if name in _mats:
        return _mats[name]
    mat = _mats[name] = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Specular IOR Level"].default_value = sheen
    if grain:
        # one tiling normal map in the browser: the tooth of the card, and a slow wave so a low sun finds it uneven
        where = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        normal = None
        for scale, detail, distance in ((0.55, 1, 0.03 * grain), (38, 5, 0.0022 * grain)):
            noise = tree.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = scale
            noise.inputs["Detail"].default_value = detail
            tree.links.new(where, noise.inputs["Vector"])
            bump = tree.nodes.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = distance
            tree.links.new(noise.outputs[0], bump.inputs["Height"])
            if normal:
                tree.links.new(normal, bump.inputs["Normal"])
            normal = bump.outputs[0]
        if creased:
            bump = tree.nodes.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = CREASE_SLOPE
            tree.links.new(_creases(tree, where), bump.inputs["Height"])
            tree.links.new(normal, bump.inputs["Normal"])
            normal = bump.outputs[0]
        tree.links.new(normal, shader.inputs["Normal"])
    return mat


_worn = []


class painted:
    """What is cut inside `with painted(...)` is that card. Amber and red win over the cream of a moving part."""

    def __init__(self, colour):
        self.colour = colour

    def __enter__(self):
        _worn.append(self.colour)

    def __exit__(self, *_):
        _worn.pop()


def white():
    for colour, mat in (("red", red), ("amber", amber), ("cream", cream), ("ruled", ruled), ("squared", squared)):
        if colour in _worn:
            return mat()
    return bare()


def bare():
    return _material("white", (0.86, 0.86, 0.855))


def cream():
    """The card of the seven moving parts."""
    return _material("cream", (0.885, 0.775, 0.555))


def ruled():
    """A sheet from a writing pad. The browser draws its lines."""
    return _material("ruled", (0.86, 0.86, 0.855))


def squared():
    return _material("squared", (0.86, 0.86, 0.855))


def ink():
    """The lines that the plan was printed with."""
    return _material("print", (0.5, 0.56, 0.62), grain=0)


def red():
    """Under the page, seen only where it tears, and the thing that is hit."""
    return _material("red", (0.82, 0.045, 0.008))


def page():
    return _material("page", (0.86, 0.86, 0.855), creased=True)


def amber():
    return _material("amber", (0.98, 0.33, 0.008))


def dark():
    return _material("dark", (0.012, 0.012, 0.014), grain=0)


def shade():
    """What is seen through a window. Only a hole for the screw is black."""
    return _material("shade", (0.2, 0.205, 0.215), grain=0)


def glass():
    """Tracing paper with a lamp behind it. It is grey until the lamp is on."""
    return _material("glass", (0.3, 0.3, 0.31), grain=0)


def tracing():
    """The same lamp behind white tracing paper that catches the sun."""
    return _material("tracing", (0.7, 0.68, 0.62), grain=0)


def cut(mat):
    """The edge that the knife leaves: the core of the card shows there."""
    return _material(f"{mat.name} cut", mat.diffuse_color[:3], grain=0) if LIVE else mat


def edge_of(thing, mat, faces):
    """Marks faces of a card as its cut edge."""
    thing.data.materials.append(cut(mat))
    for polygon in thing.data.polygons:
        polygon.material_index = 1 if faces(polygon) else 0
    return thing


def lacquer():
    return _material("lacquer", (1.0, 0.36, 0.02), rough=0.28, metal=0.75, grain=0, sheen=0.6)


# ---------------------------------------------------------------- outlines


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def round_rect(x0, x1, y0, y1, r, n=8):
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return out


def circle(x, y, r, n=48):
    return [(x + r * math.cos(TAU * i / n), y + r * math.sin(TAU * i / n)) for i in range(n)]


def arc(x, y, r, a0, a1, n=24):
    return [
        (x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
        for i in range(n + 1)
    ]


# ---------------------------------------------------------------- card


def sheet(name, outer, holes=(), thick=CARD, mat=None, at=(0, 0, 0), rot=(0, 0, 0), edge=0.004):
    """A flat piece of card cut along an outline, lying on z = 0 of its own axes."""
    edge = 0 if LIVE else edge
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude = max(thick / 2 - edge, 0.001)
    curve.bevel_depth, curve.bevel_resolution, curve.offset = edge, 0, -edge
    for loop in (outer, *holes):
        spline = curve.splines.new("POLY")
        spline.points.add(len(loop) - 1)
        for p, (x, y) in zip(spline.points, loop):
            p.co = (x, y, 0, 1)
        spline.use_cyclic_u, spline.use_smooth = True, False
    temp = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(temp)
    data = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    bpy.data.curves.remove(curve)
    data.transform(Matrix.Translation((0, 0, thick / 2)))
    mat = mat or white()
    return edge_of(add(name, data, mat, at, rot), mat, lambda polygon: abs(polygon.normal.z) < 0.5)


def upright(name, outer, holes=(), thick=CARD, mat=None, at=(0, 0, 0), faces=0.0):
    """The same, standing: the outline's y goes up, and the card is centred on its own plane."""
    with group(name, at, faces):
        return sheet(name, outer, holes, thick, mat, (0, thick / 2, 0), (math.pi / 2, 0, 0))


def solid(name, verts, faces, mat=None, at=(0, 0, 0), rot=(0, 0, 0), edge=0.006, smooth=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(v) for v in verts], [], faces)
    mesh = bmesh.new()
    mesh.from_mesh(data)
    bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces)
    mesh.to_mesh(data)
    mesh.free()
    thing = add(name, data, mat or white(), at, rot)
    if smooth is not None:
        for polygon in data.polygons:
            polygon.use_smooth = True
        data.set_sharp_from_angle(angle=math.radians(smooth))
    if edge and not LIVE:
        bevel = thing.modifiers.new("edge", "BEVEL")
        bevel.width, bevel.segments, bevel.limit_method = edge, 1, "ANGLE"
        bevel.angle_limit = math.radians(25)
    return thing


BOX = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(name, x, y, z, mat=None, at=(0, 0, 0), rot=(0, 0, 0)):
    return solid(name, [(a, b, c) for a in x for b in y for c in z], BOX, mat, at, rot)


def folded(name, verts, faces, thick=CARD, mat=None, at=(0, 0, 0), rot=(0, 0, 0)):
    """An open surface of flat panels with the thickness of card."""
    thing = solid(name, verts, faces, mat, at, rot, edge=0)
    skin = thing.modifiers.new("card", "SOLIDIFY")
    skin.thickness, skin.offset, skin.use_even_offset = thick, 0, True
    thing.data.materials.append(cut(mat or white()))
    skin.material_offset_rim = 1
    return thing


def flap(name, wide, deep, at, rot=(0, 0, 0), thick=0.014):
    """A tab for the glue, folded out along y = 0 and narrower at its end."""
    q = min(0.05, wide * 0.25)
    return sheet(name, [(-wide / 2, 0), (wide / 2, 0), (wide / 2 - q, deep), (-wide / 2 + q, deep)], thick=thick, at=at, rot=rot)


def pleats(name, line, x, thick=CARD, mat=None, at=(0, 0, 0), rot=(0, 0, 0)):
    """A line of (y, z) points folded along x."""
    verts = [(a, y, z) for y, z in line for a in x]
    return folded(name, verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)], thick, mat, at, rot)


def rings(name, levels, sides, mat=None, turn=0.0, smooth=None, at=(0, 0, 0), rot=(0, 0, 0), edge=0.006):
    """A closed tube through (radius, z) levels."""
    verts = [
        (r * math.cos(TAU * i / sides + turn), r * math.sin(TAU * i / sides + turn), z) for r, z in levels for i in range(sides)
    ]
    faces = [
        (k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i)
        for k in range(len(levels) - 1)
        for i in range(sides)
    ]
    faces += [tuple(range(sides)), tuple(range(len(verts) - sides, len(verts)))]
    return solid(name, verts, faces, mat, at, rot, edge, smooth)


def ribbon(name, points, lo, hi, z, tall, mat=None, keep=lambda s, p: True):
    """A strip that follows a path between two sideways distances. It climbs a hair, because the ring meets itself."""
    verts, faces, s = [], [], 0.0
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        d = (Vector(b[:2]) - Vector(a[:2])).normalized()
        n = Vector((-d.y, d.x))
        if i:
            s += (Vector(p[:2]) - Vector(points[i - 1][:2])).length
        for side in (lo, hi):
            for high in (0, tall):
                verts.append((p[0] + n.x * side, p[1] + n.y * side, z + high + s * 2e-4))
        if i:
            if keep(s, p) and keep(s, points[i - 1]):
                k, j = 4 * i, 4 * (i - 1)
                faces += [(j + 1, k + 1, k + 3, j + 3), (j, k, k + 1, j + 1), (j + 2, j + 3, k + 3, k + 2), (j, j + 1, j + 3, j + 2), (k, k + 2, k + 3, k + 1)]
    mat = mat or white()
    return edge_of(solid(name, verts, faces, mat, edge=0), mat, lambda polygon: abs(polygon.normal.z) < 0.5)


def drawn(points, wide=0.014, z=0.004, dash=None, closed=False):
    """A printed line on the page: flat, and in dashes if asked. Dash is (line, gap)."""
    points = [*points, points[0]] if closed else list(points)
    verts, faces, s = [], [], 0.0
    for a, b in zip(points, points[1:]):
        a, b = Vector(a[:2]), Vector(b[:2])
        long = (b - a).length
        if long < 1e-6:
            continue
        along = (b - a) / long
        side = Vector((-along.y, along.x)) * wide / 2
        cuts = [(0.0, long)]
        if dash:
            line, gap = dash
            first = math.floor(s / (line + gap))
            cuts = [(k * (line + gap) - s, k * (line + gap) + line - s) for k in range(first, math.ceil((s + long) / (line + gap)))]
        for lo, hi in cuts:
            lo, hi = max(lo, 0.0), min(hi, long)
            if hi - lo < 1e-4:
                continue
            p, q, k = a + along * lo, a + along * hi, len(verts)
            verts += [(*(p - side), z), (*(q - side), z), (*(q + side), z), (*(p + side), z)]
            faces.append((k, k + 1, k + 2, k + 3))
        s += long
    data = bpy.data.meshes.new("print")
    data.from_pydata(verts, [], faces)
    return add("print", data, ink())


def finer(points, step):
    """The same path with a point at every step."""
    out, due, s = [], 0.0, 0.0
    for a, b in zip(points, points[1:]):
        a, b = Vector(a[:2]), Vector(b[:2])
        long = (b - a).length
        while due < s + long:
            out.append(tuple(a + (b - a) * ((due - s) / long)))
            due += step
        s += long
    return out


def eye(at, mat=None, r=0.17, rot=(0, 0, 0)):
    """The punched hole that every moving part has, where the screw can go."""
    with group("eye", at, rot=rot):
        sheet("eye", circle(0, 0, r), [circle(0, 0, r * 0.5, 32)], 0.05, mat)
        sheet("hole", circle(0, 0, r * 0.62, 32), thick=0.012, mat=dark())
