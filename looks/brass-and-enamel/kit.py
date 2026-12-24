"""Shapes and materials for the brass-and-enamel look. Every material uses only what a browser can show:
one base colour, metalness, roughness, a normal pattern and a clear coat. Wear and crevice dirt are baked later."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = math.tau
_stack = []
_mats = {}


class group:
    """Everything made inside `with group(...)` hangs on one empty, so a moving part stays one rigid object."""

    def __init__(self, name, at=(0, 0, 0), faces=0.0, rot=None):
        self.thing = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.thing)
        self.thing.location = at
        self.thing.rotation_euler = rot or (0, 0, math.radians(faces))
        if _stack:
            self.thing.parent = _stack[-1]

    def __enter__(self):
        _stack.append(self.thing)
        return self.thing

    def __exit__(self, *_):
        _stack.pop()


def add(name, data, mat):
    if mat is not None and not len(data.materials):
        data.materials.append(mat)
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    if _stack:
        thing.parent = _stack[-1]
    return thing


# ---------------------------------------------------------------- materials


class Nodes:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.shader = self.tree.nodes["Principled BSDF"]

    def new(self, kind, **props):
        node = self.tree.nodes.new(kind)
        for key, value in props.items():
            setattr(node, key, value)
        return node

    def link(self, a, b):
        self.tree.links.new(a, b)

    def math(self, op, a, b=None, c=None):
        node = self.new("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                node.inputs[i].default_value = v
            else:
                self.link(v, node.inputs[i])
        return node.outputs[0]

    def smooth(self, value, lo, hi, to=(0, 1)):
        node = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.link(value, node.inputs[0])
        for i, v in zip((1, 2, 3, 4), (lo, hi, *to)):
            node.inputs[i].default_value = v
        return node.outputs[0]

    def noise(self, scale, detail=3, rough=0.5, coord=None):
        node = self.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        self.link(coord or self.coords(), node.inputs["Vector"])
        return node.outputs["Fac"]

    def coords(self):
        return self.new("ShaderNodeTexCoord").outputs["Object"]

    def xyz(self):
        node = self.new("ShaderNodeSeparateXYZ")
        self.link(self.coords(), node.inputs[0])
        return node.outputs

    def mix(self, fac, a, b, mode="MIX"):
        node = self.new("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for socket, v in ((node.inputs[0], fac), (node.inputs[6], a), (node.inputs[7], b)):
            if isinstance(v, (int, float)):
                socket.default_value = v
            elif isinstance(v, tuple):
                socket.default_value = (*v, 1)
            else:
                self.link(v, socket)
        return node.outputs[2]

    def edge(self, radius):
        bevel = self.new("ShaderNodeBevel", samples=6)
        bevel.inputs["Radius"].default_value = radius
        geo = self.new("ShaderNodeNewGeometry")
        dot = self.new("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.link(bevel.outputs[0], dot.inputs[0])
        self.link(geo.outputs["Normal"], dot.inputs[1])
        return self.math("SUBTRACT", 1.0, dot.outputs["Value"])

    def crevice(self, distance):
        ao = self.new("ShaderNodeAmbientOcclusion", samples=6)
        ao.inputs["Distance"].default_value = distance
        return ao.outputs["AO"]

    def bump(self, height, strength, distance, normal=None):
        node = self.new("ShaderNodeBump")
        node.inputs["Strength"].default_value = strength
        node.inputs["Distance"].default_value = distance
        self.link(height, node.inputs["Height"])
        if normal:
            self.link(normal, node.inputs["Normal"])
        return node.outputs[0]

    def set(self, **values):
        names = dict(base="Base Color", rough="Roughness", metal="Metallic", coat="Coat Weight",
                     coat_rough="Coat Roughness", normal="Normal", glow="Emission Strength", glow_rgb="Emission Color")
        for key, v in values.items():
            socket = self.shader.inputs[names[key]]
            if isinstance(v, tuple):
                socket.default_value = (*v, 1)
            elif isinstance(v, (int, float)):
                socket.default_value = v
            else:
                self.link(v, socket)


BRASS_RGB = (0.78, 0.475, 0.20)


def enamel(name, rgb, wear=1.0, mottle=0.10, rough=0.2, coat=0.5, coat_rough=0.10):
    if name in _mats:
        return _mats[name]
    n = Nodes(name)
    tone = n.smooth(n.noise(1.3, 4), 0.3, 0.7, (1 - mottle, 1 + mottle * 0.6))
    colour = n.new("ShaderNodeVectorMath", operation="SCALE")
    colour.inputs[0].default_value = rgb
    n.link(tone, colour.inputs[3])
    dirt = n.smooth(n.crevice(0.12), 0.25, 0.85, (0.42, 1))
    grime = n.mix(dirt, tuple(c * 0.35 + 0.01 for c in rgb), colour.outputs[0])
    chips = n.math("MULTIPLY", n.smooth(n.edge(0.030), 0.02, 0.10), n.smooth(n.noise(6, 5, 0.65), 0.52, 0.58))
    chips = n.math("MULTIPLY", chips, wear)
    n.set(base=n.mix(chips, grime, (0.55, 0.34, 0.13)), metal=chips,
          rough=n.smooth(n.noise(4, 4), 0.3, 0.7, (rough * 0.8, rough * 1.5)), coat=coat, coat_rough=coat_rough,
          normal=n.bump(n.noise(3.2, 2), 0.12, 0.05))
    _mats[name] = n.mat
    return n.mat


def brass(name="brass", rgb=BRASS_RGB, rough=0.24, pattern=None, tarnish=1.0):
    if name in _mats:
        return _mats[name]
    n = Nodes(name)
    stain = n.smooth(n.noise(2.1, 5, 0.6), 0.35, 0.75, (0, 0.38 * tarnish))
    warm = n.mix(stain, rgb, tuple(c * k for c, k in zip(rgb, (0.62, 0.48, 0.36))))
    dirt = n.smooth(n.crevice(0.18), 0.2, 0.9, (0.25, 1))
    base = n.mix(dirt, tuple(c * k for c, k in zip(rgb, (0.22, 0.17, 0.12))), warm)
    n.set(base=base, metal=1.0, rough=n.smooth(n.noise(5, 5, 0.6), 0.3, 0.75, (rough * 0.75, rough * 1.6)))
    if pattern == "turned":
        x, y, _ = n.xyz()
        far = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
        ring = n.new("ShaderNodeCombineXYZ")
        n.link(far, ring.inputs[0])
        n.set(normal=n.bump(n.noise(34, 3, 0.7, ring.outputs[0]), 0.35, 0.02))
    elif pattern == "brushed":
        stretch = n.new("ShaderNodeMapping")
        n.link(n.coords(), stretch.inputs[0])
        stretch.inputs["Scale"].default_value = (1.5, 60, 1.5)
        n.set(normal=n.bump(n.noise(3, 2, coord=stretch.outputs[0]), 0.12, 0.02))
    else:
        n.set(normal=n.bump(n.noise(9, 3), 0.06, 0.02))
    _mats[name] = n.mat
    return n.mat


def guilloche(name, rgb, dark, kind, centre=(0, 0), depth=0.5, band=None):
    """Clear coloured enamel over engine-turned metal: a metal base with a cut pattern under a flat clear coat."""
    if name in _mats:
        return _mats[name]
    n = Nodes(name)
    x, y, _ = n.xyz()
    if kind == "rays":
        dx, dy = n.math("SUBTRACT", x, centre[0]), n.math("SUBTRACT", y, centre[1])
        angle = n.math("ARCTAN2", dy, dx)
        far = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", dx, dx), n.math("MULTIPLY", dy, dy)))
        height = n.math("SINE", n.math("MULTIPLY", angle, 900.0))
        rings = n.math("SINE", n.math("MULTIPLY", far, 13.9))
        height = n.math("ADD", n.math("MULTIPLY", height, 0.75), n.math("MULTIPLY", rings, 0.25))
    else:
        sway = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", x, 8.38)), 0.10)
        a = n.math("SINE", n.math("MULTIPLY", n.math("ADD", y, sway), 52.0))
        b = n.math("SINE", n.math("MULTIPLY", n.math("SUBTRACT", y, sway), 52.0))
        height = n.math("MAXIMUM", a, b)
    shade = n.smooth(height, -1, 1)
    base = n.mix(shade, dark, rgb)
    if band:
        r0, r1 = band
        inner, outer = n.smooth(far, r0, r0 + 0.35), n.smooth(far, r1 - 0.45, r1, (1, 0))
        base = n.mix(n.smooth(n.math("MULTIPLY", inner, outer), 0, 1, (0.45, 1)), tuple(c * 0.55 for c in dark), base)
    pool = n.smooth(n.crevice(0.35), 0.35, 1.0, (0.45, 1))
    base = n.mix(pool, tuple(c * 0.3 for c in dark), base)
    n.set(base=base, metal=0.55, rough=0.3, coat=1.0, coat_rough=0.04,
          normal=n.bump(height, depth, 0.02))
    _mats[name] = n.mat
    return n.mat


def plain(name, rgb, rough=0.4, metal=0.0, coat=0.0, glow=0.0):
    if name not in _mats:
        n = Nodes(name)
        n.set(base=rgb, rough=rough, metal=metal, coat=coat)
        if glow:
            n.set(glow=glow, glow_rgb=rgb)
        _mats[name] = n.mat
    return _mats[name]


def pool_of_light(name, near, far, centre, r0, r1):
    """The bench: bright under the window, falling off to the corners. One small baked picture in the browser."""
    n = Nodes(name)
    x, y, _ = n.xyz()
    dx, dy = n.math("SUBTRACT", x, centre[0]), n.math("SUBTRACT", y, centre[1])
    away = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", dx, dx), n.math("MULTIPLY", dy, dy)))
    n.set(base=n.mix(n.smooth(away, r0, r1), near, far), rough=0.7, normal=n.bump(n.noise(14, 4, 0.7), 0.10, 0.02))
    return n.mat


# ---------------------------------------------------------------- shapes


def finish(bm, name, mat, bevel=0.0, segments=2, angle=32):
    if bevel:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(28)]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segments, profile=0.6, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    data = bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    for face in data.polygons:
        face.use_smooth = True
    data.set_sharp_from_angle(angle=math.radians(angle))
    return add(name, data, mat)


def hull(name, verts, faces, mat, bevel=0.0, segments=2):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    return finish(bm, name, mat, bevel, segments)


BOX = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(name, x, y, z, mat, bevel=0.015, taper=1.0):
    cx, cy = sum(x) / 2, sum(y) / 2
    verts = []
    for a in x:
        for b in y:
            for c in z:
                k = taper if c == z[1] else 1
                verts.append((cx + (a - cx) * k, cy + (b - cy) * k, c))
    return hull(name, verts, BOX, mat, bevel)


def mid(size, at=0.0):
    return (at - size / 2, at + size / 2)


def lathe(name, profile, mat, at=(0, 0, 0), seg=48, start=0.0, rot=None):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(start + TAU * i / seg), r * math.sin(start + TAU * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    thing = finish(bm, name, mat)
    thing.location = at
    if rot:
        thing.rotation_euler = rot
    return thing


def drum(name, r, z, mat, at=(0, 0, 0), seg=40, bevel=0.015, rot=None, top=None):
    lo, hi = z
    t = top if top is not None else r
    b = min(bevel, r * 0.4, (hi - lo) * 0.4)
    return lathe(name, [(0, lo), (r - b, lo), (r, lo + b), (t, hi - b), (t - b, hi), (0, hi)], mat, at, seg, rot=rot)


def ball(name, r, at, mat, squash=1.0, seg=28):
    rows = 14
    return lathe(name, [(r * math.sin(math.pi * i / rows), -r * squash * math.cos(math.pi * i / rows)) for i in range(rows + 1)], mat, at, seg)


def arc(cx, cy, r, a, b, n):
    return [(cx + r * math.cos(a + (b - a) * i / n), cy + r * math.sin(a + (b - a) * i / n)) for i in range(n + 1)]


def circle(cx, cy, r, n=96):
    return arc(cx, cy, r, 0, TAU, n)[:-1]


def rrect(x, y, r, n=8):
    (x0, x1), (y0, y1) = x, y
    q = math.pi / 2
    return (arc(x1 - r, y0 + r, r, -q, 0, n) + arc(x1 - r, y1 - r, r, 0, q, n)
            + arc(x0 + r, y1 - r, r, q, 2 * q, n) + arc(x0 + r, y0 + r, r, 2 * q, 3 * q, n))


def plate(name, outlines, z, mat, bevel=0.012, segments=2):
    """A flat plate cut from outlines; an outline inside another one is a hole."""
    lo, hi = z
    b = min(bevel, (hi - lo) * 0.45)
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = (hi - lo) / 2 - b
    curve.bevel_depth = b
    curve.bevel_resolution = segments
    curve.offset = -b
    for points in outlines:
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for p, q in zip(spline.points, points):
            p.co = (q[0], q[1], 0, 1)
        spline.use_cyclic_u = True
    thing = add(name, curve, mat)
    thing.location.z = (lo + hi) / 2
    return thing


def wire(name, points, r, mat, closed=False, resolution=3):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = resolution
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, q in zip(spline.points, points):
        p.co = (q[0], q[1], q[2] if len(q) > 2 else 0, 1)
    spline.use_cyclic_u = closed
    spline.use_smooth = True
    return add(name, curve, mat)


def sweep(name, points, profile, mat, closed=False):
    """Carry a flat (across, up) profile along points on the ground."""
    bm = bmesh.new()
    rows = []
    n = len(points)
    for i, p in enumerate(points):
        a = points[(i - 1) % n if closed else max(i - 1, 0)]
        b = points[(i + 1) % n if closed else min(i + 1, n - 1)]
        d = (Vector(b[:2]) - Vector(a[:2])).normalized()
        z = p[2] if len(p) > 2 else 0
        rows.append([bm.verts.new((p[0] - d.y * s, p[1] + d.x * s, z + u)) for s, u in profile])
    pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else [])
    k = len(profile)
    for a, b in pairs:
        for j in range(k):
            bm.faces.new((a[j], a[(j + 1) % k], b[(j + 1) % k], b[j]))
    if not closed:
        bm.faces.new(rows[0])
        bm.faces.new(list(reversed(rows[-1])))
    return finish(bm, name, mat)


def gear(name, r, teeth, z, mat, at, spokes=5, hub=0.18, turn=0.0, jewel=None, steel=None, rim=0.76):
    depth = TAU * r / teeth * 0.62
    outer = []
    step = TAU / teeth
    for i in range(teeth):
        a = i * step
        for k, rr in ((-0.29, r - depth), (-0.17, r), (0.17, r), (0.29, r - depth)):
            outer.append((rr * math.cos(a + k * step), rr * math.sin(a + k * step)))
    holes = []
    if spokes:
        inner, out = r * hub * 1.7, r * rim
        half = 0.09 * r
        for i in range(spokes):
            a0, a1 = TAU * i / spokes, TAU * (i + 1) / spokes
            o = arc(0, 0, out, a0 + half / out, a1 - half / out, 12)
            q = arc(0, 0, inner, a1 - min(half / inner, 0.45), a0 + min(half / inner, 0.45), 6)
            holes.append(o + q)
    with group(name, at, math.degrees(turn)) as g:
        plate(name + " wheel", [outer] + holes, z, mat, 0.018)
        drum(name + " hub", r * hub, (z[0] - 0.05, z[1] + 0.05), steel or mat, bevel=0.02)
        if jewel:
            drum(name + " jewel", r * hub * 0.62, (z[1] + 0.04, z[1] + 0.065), jewel, bevel=0.012)
    return g


def screw(name, at, r, mat, turn=0.6, tall=0.05, rot=None):
    """A slotted screw head: two half discs beside a slot, on a dark floor."""
    x, y, z = at
    gap = r * 0.13
    lean = math.acos(gap / r)
    with group(name, at, math.degrees(turn), rot) as g:
        for k in (0, math.pi):
            plate(name + " half", [arc(0, 0, r, k + math.pi / 2 - lean, k + math.pi / 2 + lean, 20)], (0, tall), mat, min(r * 0.12, tall * 0.4), 3)
        drum(name + " floor", r * 0.97, (-0.01, tall * 0.35), mat, bevel=0.002)
    return g


# ---------------------------------------------------------------- numerals bent from wire

Q = math.pi / 2


def _digit(d):
    e = lambda cx, cy, rx, ry, a, b, n=16: [(cx + rx * math.cos(a + (b - a) * i / n), cy + ry * math.sin(a + (b - a) * i / n)) for i in range(n + 1)]
    return {
        "0": [e(0, 0.5, 0.27, 0.5, 0, TAU, 32)],
        "1": [[(-0.16, 0.78), (0.05, 1.0), (0.05, 0.0)]],
        "2": [e(0, 0.72, 0.27, 0.28, math.pi * 0.95, -0.25 * math.pi, 18) + [(-0.28, 0.0), (0.3, 0.0)]],
        "3": [e(0, 0.75, 0.24, 0.25, math.pi * 0.85, -Q, 16) + e(0, 0.26, 0.28, 0.26, Q, -math.pi * 0.85, 18)[1:]],
        "4": [[(0.12, 0.0), (0.12, 1.0), (-0.3, 0.3), (0.3, 0.3)]],
        "5": [[(0.24, 1.0), (-0.2, 1.0), (-0.24, 0.55)] + e(0, 0.32, 0.28, 0.32, math.pi * 0.72, -math.pi * 0.8, 20)],
        "6": [[(0.16, 1.0)] + e(0, 0.31, 0.28, 0.31, math.pi * 0.85, math.pi * 0.85 + TAU, 32)],
        "7": [[(-0.28, 1.0), (0.28, 1.0), (-0.08, 0.0)]],
        "8": [e(0, 0.76, 0.22, 0.24, -Q, 1.5 * math.pi, 28), e(0, 0.26, 0.28, 0.26, Q, Q + TAU, 28)],
        "9": [e(0, 0.69, 0.28, 0.31, -math.pi * 0.15, -math.pi * 0.15 + TAU, 32) + [(-0.16, 0.0)]],
    }[d]


def number(text, size, z, r, mat, place):
    """place(u, v) turns flat text coordinates into a point on the dial; u runs right, v runs up."""
    wide = 0.72
    for i, d in enumerate(text):
        shift = (i - (len(text) - 1) / 2) * wide
        for stroke in _digit(d):
            wire("numeral " + text, [(*place((u + shift) * size, (v - 0.5) * size), z) for u, v in stroke], r, mat)
