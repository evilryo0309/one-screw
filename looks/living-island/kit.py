"""Meshes, paints and noise for the living island. Nothing here knows about the town."""
import math

import bpy
import numpy as np
from mathutils import Vector

RNG = np.random.default_rng(20)


# ---------- noise, the same in numpy as it would be in a small shader ----------
def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, seed=0):
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy


def fbm(x, y, octaves=4, seed=0):
    total, amp, norm = 0.0, 1.0, 0.0
    for i in range(octaves):
        total = total + amp * noise(x * 2**i + 17.3 * i, y * 2**i - 9.1 * i, seed + i)
        norm += amp
        amp *= 0.5
    return total / norm


def ridged(x, y, octaves=4, seed=0):
    total, amp, norm = 0.0, 1.0, 0.0
    for i in range(octaves):
        total = total + amp * (1 - np.abs(2 * noise(x * 2**i + 5.2 * i, y * 2**i + 3.7 * i, seed + i) - 1))
        norm += amp
        amp *= 0.5
    return total / norm


def step(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t) + b * t


def dye(a, b, t):
    """Mixes two colours, or two fields of colours, by a field of numbers."""
    t = np.asarray(t)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


# ---------- paints ----------
_paints = {}


def _nodes(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    return mat, mat.node_tree, mat.node_tree.nodes["Principled BSDF"]


def ramp(nt, socket, a, b, low=0.0, high=1.0):
    node = nt.nodes.new("ShaderNodeMapRange")
    node.interpolation_type = "SMOOTHSTEP"
    for key, value in (("From Min", a), ("From Max", b), ("To Min", low), ("To Max", high)):
        node.inputs[key].default_value = value
    nt.links.new(socket, node.inputs["Value"])
    return node.outputs[0]


def maths(nt, op, *values):
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = op
    for i, v in enumerate(values):
        if isinstance(v, (int, float)):
            node.inputs[i].default_value = v
        else:
            nt.links.new(v, node.inputs[i])
    return node.outputs[0]


def blend(nt, t, a, b):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    for key, v in ((0, t), (6, a), (7, b)):
        if hasattr(v, "links"):
            nt.links.new(v, node.inputs[key])
        else:
            node.inputs[key].default_value = v if key == 0 else (*v[:3], 1)
    return node.outputs[2]


def grain(nt, scale, detail=3, warp=0.0, kind="Object", stretch=(1, 1, 1)):
    where = nt.nodes.new("ShaderNodeTexCoord").outputs[kind]
    place = nt.nodes.new("ShaderNodeMapping")
    place.inputs["Scale"].default_value = stretch
    nt.links.new(where, place.inputs[0])
    node = nt.nodes.new("ShaderNodeTexNoise")
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    node.inputs["Distortion"].default_value = warp
    nt.links.new(place.outputs[0], node.inputs["Vector"])
    return node.outputs[0]


def used(nt, colour, bare=None, wear=0.0, grime=0.0, foot=None, reach=0.10):
    """What years outdoors do to a surface: paint gone from the edges, dirt in the corners, damp at the foot.
    In a page this is one baked picture. foot: from this height down to that one, how strong."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    if wear:
        soft = nt.nodes.new("ShaderNodeBevel")
        soft.samples = 6
        soft.inputs["Radius"].default_value = 0.022
        same = nt.nodes.new("ShaderNodeVectorMath")
        same.operation = "DOT_PRODUCT"
        nt.links.new(soft.outputs[0], same.inputs[0]), nt.links.new(geo.outputs["Normal"], same.inputs[1])
        edge = ramp(nt, same.outputs["Value"], 0.995, 0.86)
        rubbed = ramp(nt, grain(nt, 11.0, 4, 0.4), 0.36, 0.60)
        colour = blend(nt, maths(nt, "MULTIPLY", maths(nt, "MULTIPLY", edge, rubbed), wear), colour, bare)
    if foot:
        where = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], where.inputs[0])
        up = maths(nt, "ADD", where.outputs[2], maths(nt, "MULTIPLY", maths(nt, "SUBTRACT", grain(nt, 9.0, 4, stretch=(1, 1, 0.35)), 0.5), 0.35))
        colour = blend(nt, ramp(nt, up, foot[1], foot[0], foot[2], 0), colour, (0.085, 0.066, 0.044))
    if grime:
        dirt = nt.nodes.new("ShaderNodeAmbientOcclusion")
        dirt.samples = 6
        dirt.inputs["Distance"].default_value = reach
        colour = blend(nt, ramp(nt, dirt.outputs["AO"], 0.85, 0.30, 0, grime), colour, (0.050, 0.036, 0.026))
    return colour


def paint(name, rgb, rough=0.6, metal=0.0, worn=None, amount=0.35, scale=5.0, bump=0.0, glow=0.0, coat=0.0, stretch=(1, 1, 1), bare=None, wear=0.0, grime=0.0, foot=None, tint=None, runs=0.0):
    """One surface. `worn` is a second colour that shows through in patches, `runs` are streaks of rain,
    `tint` names a colour for each point that is laid over it."""
    key = name
    if key in _paints:
        return _paints[key]
    mat, nt, bsdf = _nodes(name)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = coat
    if worn is None:
        worn = tuple(c * 0.6 for c in rgb)
    patch = ramp(nt, grain(nt, scale, 5, 0.3, stretch=stretch), 0.42, 0.72, 0, amount)
    colour = blend(nt, patch, rgb, worn)
    if runs:
        streak = ramp(nt, grain(nt, 15.0, 3, stretch=(1, 1, 0.07)), 0.50, 0.72, 0, runs)
        colour = blend(nt, streak, colour, tuple(c * 0.34 for c in worn))
    if tint:
        node = nt.nodes.new("ShaderNodeVertexColor")
        node.layer_name = tint
        lay = nt.nodes.new("ShaderNodeMix")
        lay.data_type, lay.blend_type = "RGBA", "MULTIPLY"
        lay.inputs[0].default_value = 1.0
        nt.links.new(colour, lay.inputs[6]), nt.links.new(node.outputs[0], lay.inputs[7])
        colour = lay.outputs[2]
    colour = used(nt, colour, bare or worn, wear, grime, foot)
    nt.links.new(colour, bsdf.inputs["Base Color"])
    if bump:
        node = nt.nodes.new("ShaderNodeBump")
        node.inputs["Strength"].default_value = 1
        node.inputs["Distance"].default_value = bump
        nt.links.new(grain(nt, scale * 4, 4, stretch=stretch), node.inputs["Height"])
        nt.links.new(node.outputs[0], bsdf.inputs["Normal"])
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = glow
    _paints[key] = mat
    return mat


def leafy(name, rgb, through, share=0.45, attribute=None):
    """Thin green things: light comes through them from behind."""
    if name in _paints:
        return _paints[name]
    mat, nt, bsdf = _nodes(name)
    out = nt.nodes["Material Output"]
    front, back = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeBsdfTranslucent")
    colour, glow = rgb, through
    if attribute:
        node = nt.nodes.new("ShaderNodeVertexColor")
        node.layer_name = attribute
        nt.links.new(node.outputs[0], front.inputs[0])
        warm = blend(nt, 0.5, node.outputs[0], through)
        nt.links.new(warm, back.inputs[0])
    else:
        front.inputs[0].default_value = (*colour, 1)
        back.inputs[0].default_value = (*glow, 1)
    both = nt.nodes.new("ShaderNodeMixShader")
    both.inputs[0].default_value = share
    nt.links.new(front.outputs[0], both.inputs[1])
    nt.links.new(back.outputs[0], both.inputs[2])
    nt.links.new(both.outputs[0], out.inputs[0])
    _paints[name] = mat
    return mat


def cloud_mask(nt, gx, gy, patches):
    """How much a cloud darkens one place on the sea. patches: x, y, rx, ry, how dark."""
    m = lambda op, *v: maths(nt, op, *v)
    join = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(gx, join.inputs[0]), nt.links.new(gy, join.inputs[1])
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 0.55, 4
    nt.links.new(join.outputs[0], tex.inputs[0])
    dark = None
    for x, y, rx, ry, depth in patches:
        u, v = m("DIVIDE", m("SUBTRACT", gx, x), rx), m("DIVIDE", m("SUBTRACT", gy, y), ry)
        r = m("ADD", m("SQRT", m("ADD", m("MULTIPLY", u, u), m("MULTIPLY", v, v))), m("MULTIPLY", m("SUBTRACT", tex.outputs[0], 0.5), 1.3))
        one = m("MULTIPLY", ramp(nt, r, 0.60, 1.05, 1, 0), depth)
        dark = one if dark is None else m("MAXIMUM", dark, one)
    return dark


# ---------- meshes ----------
def link(thing, parent=None):
    bpy.context.scene.collection.objects.link(thing)
    thing.parent = parent
    return thing


def mesh(name, verts, faces, mats, which=None, smooth=None, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(v) for v in verts], [], faces)
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        data.materials.append(m)
    if which is not None:
        data.polygons.foreach_set("material_index", np.asarray(which, dtype=np.int32))
    data.update()
    if smooth:
        data.shade_smooth()
        data.set_sharp_from_angle(angle=math.radians(smooth))
    return link(bpy.data.objects.new(name, data), parent)


def soup(name, verts, faces, mats, colour=None, parent=None):
    """A big mesh straight from arrays. verts (n, 3), faces (m, 3 or 4), colour (n, 3)."""
    verts, faces = np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.int32)
    data = bpy.data.meshes.new(name)
    data.vertices.add(len(verts))
    data.vertices.foreach_set("co", verts.ravel())
    data.loops.add(faces.size)
    data.loops.foreach_set("vertex_index", faces.ravel())
    data.polygons.add(len(faces))
    side = faces.shape[1]
    data.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * side)
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        data.materials.append(m)
    if colour is not None:
        layer = data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
        rgba = np.concatenate([colour, np.ones((len(colour), 1))], 1).astype(np.float32)
        layer.data.foreach_set("color", rgba.ravel())
    data.update(calc_edges=True)
    return link(bpy.data.objects.new(name, data), parent)


def group(name, at=(0, 0, 0), faces=0.0, roll=0.0, lift=0.0, parent=None):
    thing = bpy.data.objects.new(name, None)
    thing.location = at
    thing.rotation_euler = (math.radians(roll), -math.radians(lift), math.radians(faces))
    return link(thing, parent)


def box(x, y, z, mat, parent=None, soft=0.012, name="box"):
    """A box with softened edges, given as three ranges."""
    s = min(soft, (x[1] - x[0]) / 2.2, (y[1] - y[0]) / 2.2, (z[1] - z[0]) / 2.2)
    layers = []
    for zz, inset in ((z[0], s), (z[0] + s, 0), (z[1] - s, 0), (z[1], s)):
        layers.append((zz, outline(x[0] + inset, x[1] - inset, y[0] + inset, y[1] - inset, s)))
    return loft(layers, mat, parent, caps=True, smooth=None, name=name)


def outline(x0, x1, y0, y1, r, n=1):
    points = []
    for cx, cy, start in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(start + 90 * i / n)
            points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return points


def ring(r, n=24, turn=0.0, squash=1.0):
    return [(r * math.cos(a), r * squash * math.sin(a)) for a in (2 * math.pi * i / n + turn for i in range(n))]


def loft(layers, mat, parent=None, caps=True, smooth=35, name="loft", mats=None):
    """Joins outlines with the same number of points. layers: (z, points)."""
    n = len(layers[0][1])
    verts = [(p[0], p[1], z) for z, pts in layers for p in pts]
    faces, which = [], []
    for k in range(len(layers) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
            which.append(mats[k] if mats else 0)
    if caps:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range((len(layers) - 1) * n, len(layers) * n)))
        which += [mats[0] if mats else 0, mats[-1] if mats else 0]
    return mesh(name, verts, faces, mat, which, smooth, parent)


def tube(points, r, mat, parent=None, sides=6, name="tube", ends=True):
    """A pipe along points. r is one radius, or one for each point."""
    pts = [Vector(p) for p in points]
    radii = r if isinstance(r, (list, tuple)) else [r] * len(pts)
    verts, up = [], None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if up is None:
            up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        side = d.cross(up).normalized()
        up = side.cross(d).normalized()
        for k in range(sides):
            a = 2 * math.pi * (k + 0.5) / sides
            verts.append(p + side * math.cos(a) * radii[i] + up * math.sin(a) * radii[i])
    faces = [
        (i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k)
        for i in range(len(pts) - 1)
        for k in range(sides)
    ]
    if ends:
        faces += [tuple(reversed(range(sides))), tuple(range((len(pts) - 1) * sides, len(pts) * sides))]
    return mesh(name, verts, faces, mat, None, 50 if sides > 5 else None, parent)


def bar(a, b, w, mat, parent=None, name="bar"):
    """A square bar from a to b."""
    return tube([a, b], w * 0.7071, mat, parent, sides=4, name=name)


def quads(name, corners, mat, parent=None):
    verts = [v for quad in corners for v in quad]
    return mesh(name, verts, [tuple(range(i * 4, i * 4 + 4)) for i in range(len(corners))], mat, None, None, parent)


def lump(seed, detail=3, rough=0.35, flat=0.7, faceted=True, cuts=9, bite=(0.55, 0.9)):
    """The points and faces of one boulder of about radius 1."""
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    verts = np.array([v.co for v in bm.verts])
    faces = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    rng = np.random.default_rng(seed)
    if faceted:
        for _ in range(cuts):
            n = rng.normal(size=3)
            n /= np.linalg.norm(n)
            cut = rng.uniform(*bite)
            over = np.maximum(verts @ n - cut, 0)
            verts -= over[:, None] * n * 0.92
    wob = fbm(verts[:, 0] * 2.1 + seed, verts[:, 1] * 2.1 + verts[:, 2] * 1.7, 4, seed) - 0.5
    verts *= (1 + rough * wob)[:, None]
    verts[:, 2] *= flat
    return verts, faces
