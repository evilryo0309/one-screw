"""Tin: folded sheets, pressed shells, wire and lacquer. Lengths are the layout's metres (1 m is 5 cm of tin)."""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

SHEETS = Path(__file__).parent / "out" / "sheets"
_made = {}


# ------------------------------------------------------------------ lacquer
def _ramp(nt, value, low, high):
    node = nt.nodes.new("ShaderNodeMapRange")
    node.interpolation_type = "SMOOTHSTEP"
    node.inputs["From Min"].default_value = low
    node.inputs["From Max"].default_value = high
    nt.links.new(value, node.inputs["Value"])
    return node.outputs["Result"]


def _math(nt, op, a, b=0.0):
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = op
    node.use_clamp = op in ("ADD", "MULTIPLY", "SUBTRACT", "MAXIMUM")
    for slot, v in zip(node.inputs, (a, b)):
        if isinstance(v, (int, float)):
            slot.default_value = v
        else:
            nt.links.new(v, slot)
    return node.outputs[0]


def _mix(nt, factor, a, b, blend="MIX"):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend
    sockets = [s for s in node.inputs if s.type == "RGBA"]
    for slot, v in ((node.inputs[0], factor), (sockets[0], a), (sockets[1], b)):
        if isinstance(v, (int, float)):
            slot.default_value = v
        elif isinstance(v, tuple):
            slot.default_value = (*v, 1)
        else:
            nt.links.new(v, slot)
    return next(s for s in node.outputs if s.type == "RGBA")


def _noise(nt, scale, detail=4.0, stretch=(1, 1, 1), turn=(0, 0, 0), shift=0.0):
    where = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    place = nt.nodes.new("ShaderNodeMapping")
    place.inputs["Scale"].default_value = stretch
    place.inputs["Rotation"].default_value = turn
    nt.links.new(where, place.inputs["Vector"])
    lot = nt.nodes.new("ShaderNodeObjectInfo").outputs["Random"]
    nt.links.new(_math_free(nt, "MULTIPLY_ADD", lot, 37.0, shift), place.inputs["Location"])
    node = nt.nodes.new("ShaderNodeTexNoise")
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    nt.links.new(place.outputs[0], node.inputs["Vector"])
    return node.outputs["Fac"] if "Fac" in node.outputs else node.outputs[0]


def _math_free(nt, op, *values):
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = op
    for slot, v in zip(node.inputs, values):
        if isinstance(v, (int, float)):
            slot.default_value = v
        else:
            nt.links.new(v, slot)
    return node.outputs[0]


def _srgb(text):
    parts = [int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)


def lacquer(name, print_=None, colour="#ffffff", wear=1.0, gloss=0.24, emboss=0.03, scratch=1.0, ripple=0.10, chip=None):
    """Printed or plain enamel on tin. Paint goes at the folds, and bare tin and a little rust show there."""
    chip = (0.0 if print_ else 1.0) if chip is None else chip
    key = (name, print_, colour, wear, gloss)
    if key in _made:
        return _made[key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    out = nt.nodes["Principled BSDF"]
    if print_:
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "print"
        image = nt.nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(SHEETS / f"{print_}.png"), check_existing=True)
        nt.links.new(uv.outputs[0], image.inputs[0])
        paint = image.outputs["Color"]
    else:
        node = nt.nodes.new("ShaderNodeRGB")
        node.outputs[0].default_value = (*_srgb(colour), 1)
        paint = node.outputs[0]
    # old varnish: warm, and not quite even
    paint = _mix(nt, 1.0, paint, (0.97, 0.96, 0.92), "MULTIPLY")
    paint = _mix(nt, _math(nt, "MULTIPLY", _ramp(nt, _noise(nt, 1.4, 5), 0.45, 0.75), 0.22), paint, (0.80, 0.68, 0.46), "MULTIPLY")
    # dirt that sits in the corners
    corner = nt.nodes.new("ShaderNodeAmbientOcclusion")
    corner.samples = 8
    corner.inputs["Distance"].default_value = 0.16
    dirt = _math(nt, "MULTIPLY", _ramp(nt, corner.outputs["AO"], 0.75, 0.15), 0.62)
    paint = _mix(nt, dirt, paint, (0.09, 0.055, 0.03))
    # folds
    true = nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
    soft = nt.nodes.new("ShaderNodeBevel")
    soft.samples = 6
    soft.inputs["Radius"].default_value = 0.03
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(true, dot.inputs[0])
    nt.links.new(soft.outputs[0], dot.inputs[1])
    fold = _ramp(nt, _math_free(nt, "SUBTRACT", 1.0, dot.outputs["Value"]), 0.004, 0.10)
    bite = _noise(nt, 7, 8)
    worn = _math_free(nt, "ADD", _math_free(nt, "MULTIPLY", fold, 0.30 * wear), bite)
    # big flakes only on wire and plain enamel; on a print they read as pebbles
    flake = 0.715 - 0.045 * wear if chip else 0.735
    chips = _ramp(nt, _noise(nt, 4.0 if chip else 9.0, 9, shift=5.0), flake, flake + 0.012)
    lines = _ramp(nt, _noise(nt, 2.6, 3, (1, 26, 1), (0, 0, 0.5), 9.0), 0.735, 0.76)
    lines = _math(nt, "MULTIPLY", lines, _ramp(nt, _noise(nt, 0.9, 2, shift=3.0), 0.48, 0.62))
    marks = _math(nt, "ADD", chips, _math(nt, "MULTIPLY", lines, 0.7 * scratch))
    if print_ and emboss:  # what stands up is rubbed first
        relief = nt.nodes.new("ShaderNodeTexImage")
        relief.image = bpy.data.images.load(str(SHEETS / f"{print_}.relief.png"), check_existing=True)
        relief.image.colorspace_settings.name = "Non-Color"
        nt.links.new(uv.outputs[0], relief.inputs[0])
        worn = _math_free(nt, "MULTIPLY_ADD", relief.outputs["Color"], 0.07 * wear, worn)
    bare = _math(nt, "MAXIMUM", _ramp(nt, worn, 0.80, 0.84), _math(nt, "MULTIPLY", marks, min(wear, 1.0)))
    edge = _math(nt, "SUBTRACT", _math(nt, "MAXIMUM", _ramp(nt, worn, 0.72, 0.82), chips), bare)
    paint = _mix(nt, _math(nt, "MULTIPLY", edge, 0.55), paint, (0.13, 0.05, 0.022))
    metal = _mix(nt, _ramp(nt, _noise(nt, 11, 5, shift=2.0), 0.42, 0.68), (0.60, 0.57, 0.51), (0.27, 0.17, 0.10))
    nt.links.new(_mix(nt, bare, paint, metal), out.inputs["Base Color"])
    nt.links.new(_math(nt, "MULTIPLY", bare, 0.85), out.inputs["Metallic"])
    rough = _math_free(nt, "MULTIPLY_ADD", _noise(nt, 5, 6, shift=7.0), 0.24, gloss - 0.09)
    nt.links.new(_math_free(nt, "MULTIPLY_ADD", bare, 0.16, rough), out.inputs["Roughness"])
    # pressed shapes, thin tin that is never flat, and the step at a chip
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.0
    wave = _math_free(nt, "MULTIPLY", _noise(nt, 1.1, 1.5, shift=1.0), ripple * 0.35)
    height = _math_free(nt, "MULTIPLY_ADD", bare, -0.004, wave)
    if print_ and emboss:
        height = _math_free(nt, "MULTIPLY_ADD", relief.outputs["Color"], emboss, height)
    nt.links.new(height, bump.inputs["Height"])
    nt.links.new(bump.outputs[0], out.inputs["Normal"])
    out.inputs["Coat Weight"].default_value = 0.35 if gloss < 0.4 else 0.0
    out.inputs["Coat Roughness"].default_value = 0.12
    _made[key] = mat
    return mat


def metal(name, rgb, rough=0.3, stain=0.6):
    if name in _made:
        return _made[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    out = nt.nodes["Principled BSDF"]
    out.inputs["Metallic"].default_value = 1.0
    tone = _mix(nt, _math(nt, "MULTIPLY", _ramp(nt, _noise(nt, 6, 7), 0.42, 0.72), stain), rgb, tuple(c * k for c, k in zip(rgb, (0.42, 0.30, 0.22))))
    corner = nt.nodes.new("ShaderNodeAmbientOcclusion")
    corner.samples = 8
    corner.inputs["Distance"].default_value = 0.12
    tone = _mix(nt, _math(nt, "MULTIPLY", _ramp(nt, corner.outputs["AO"], 0.8, 0.2), 0.7), tone, (0.05, 0.03, 0.02))
    nt.links.new(tone, out.inputs["Base Color"])
    nt.links.new(_math_free(nt, "MULTIPLY_ADD", _noise(nt, 9, 5, shift=4.0), 0.35, rough - 0.14), out.inputs["Roughness"])
    # cast and filed by hand, so a flat side is never quite flat
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.0
    nt.links.new(_math_free(nt, "MULTIPLY", _noise(nt, 2.6, 1.0, shift=6.0), 0.085), bump.inputs["Height"])
    nt.links.new(bump.outputs[0], out.inputs["Normal"])
    _made[name] = mat
    return mat


BRASS = lambda: metal("brass", (0.95, 0.68, 0.28), 0.22, 0.25)
STEEL = lambda: metal("steel", (0.83, 0.83, 0.81), 0.30, 0.25)
BLUED = lambda: metal("blued steel", (0.075, 0.165, 0.44), 0.20, 0.12)


# ------------------------------------------------------------------ shapes
def thing(name, bm, materials, smooth=35):
    data = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(data)
    bm.free()
    for m in materials if isinstance(materials, (list, tuple)) else [materials]:
        data.materials.append(m)
    for p in data.polygons:
        p.use_smooth = True
    data.set_sharp_from_angle(angle=math.radians(smooth))
    made = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(made)
    return made


def dense(made, k):
    """How finely this part is drawn in the atlas, against 1 for a printed sheet."""
    made["dense"] = k
    return made


def put(made, at=(0, 0, 0), faces=0.0, parent=None):
    made.location = at
    made.rotation_euler = (0, 0, math.radians(faces))
    if parent:
        made.parent = parent
    return made


def group(name, at=(0, 0, 0), faces=0.0, tilt=0.0, parent=None):
    made = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(made)
    made.location = at
    made.rotation_euler = (0, -math.radians(tilt), math.radians(faces))
    made.parent = parent
    return made


def rounded(length, wide, r, steps=8):
    """A rounded box seen from above, counter-clockwise, starting at the middle of its back."""
    pts = [(-length / 2, 0.0)]
    for cx, cy, a0 in ((-1, -1, 180), (1, -1, 270), (1, 1, 0), (-1, 1, 90)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx * (length / 2 - r) + math.cos(a) * r, cy * (wide / 2 - r) + math.sin(a) * r))
    return pts


def ring(r, count=40, start=0.0):
    return [(math.cos(start + 2 * math.pi * i / count) * r, math.sin(start + 2 * math.pi * i / count) * r) for i in range(count)]


def loft(name, rings, material, repeat=1, caps=(None, None), v=None, smooth=35):
    """rings: [(z, points)] from the foot up. The print wraps round once, its top at the last ring (or v per ring)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("print")
    first = rings[0][1]
    count = len(first)
    around = [0.0]
    base = max(rings, key=lambda r: abs(r[1][0][0]))[1]
    for i in range(count):
        around.append(around[-1] + math.dist(base[i][:2], base[(i + 1) % count][:2]))
    around = [a / around[-1] * repeat for a in around]
    low, high = min(r[0] for r in rings), max(r[0] for r in rings)
    vs = v or [(z - low) / (high - low) for z, _ in rings]
    rows = [[bm.verts.new((p[0], p[1], z + (p[2] if len(p) > 2 else 0))) for p in pts] for z, pts in rings]
    for r in range(len(rows) - 1):
        for i in range(count):
            j = (i + 1) % count
            f = bm.faces.new((rows[r][i], rows[r][j], rows[r + 1][j], rows[r + 1][i]))
            for loop, c in zip(f.loops, ((around[i], vs[r]), (around[i + 1], vs[r]), (around[i + 1], vs[r + 1]), (around[i], vs[r + 1]))):
                loop[uv].uv = c
    slots = [material]
    for cap, row, flip in ((caps[0], rows[0], True), (caps[1], rows[-1], False)):
        if cap is None:
            continue
        f = bm.faces.new(row[::-1] if flip else row)
        slots.append(cap)
        f.material_index = len(slots) - 1
        flat(f, uv)
    return thing(name, bm, slots, smooth)


def flat(face, uv, frame=None):
    """Lay the print flat on a face, seen from above, filling its box."""
    pts = [(l.vert.co.x, l.vert.co.y) for l in face.loops]
    (x0, y0), (x1, y1) = frame or ((min(p[0] for p in pts), min(p[1] for p in pts)), (max(p[0] for p in pts), max(p[1] for p in pts)))
    for loop, p in zip(face.loops, pts):
        loop[uv].uv = ((p[0] - x0) / (x1 - x0), (p[1] - y0) / (y1 - y0))


def panel(name, corners, material, thick=0.018, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), smooth=35, back_too=True):
    """One flat sheet. corners go counter-clockwise from outside, starting bottom left; the print follows them."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("print")
    pts = [Vector(c) for c in corners]
    n = (pts[1] - pts[0]).cross(pts[-1] - pts[0]).normalized()
    front = [bm.verts.new(p) for p in pts]
    back = [bm.verts.new(p - n * thick) for p in pts]
    f = bm.faces.new(front)
    for loop, c in zip(f.loops, uvs):
        loop[uv].uv = c
    if back_too:
        b = bm.faces.new(back[::-1])
        for loop, c in zip(b.loops, uvs[::-1]):
            loop[uv].uv = c
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        side = bm.faces.new((front[j], front[i], back[i], back[j]))
        for loop, c in zip(side.loops, (uvs[j], uvs[i], uvs[i], uvs[j])):
            loop[uv].uv = c
    return thing(name, bm, material, smooth)


def wire(name, points, r, material, closed=False, sides=8, squash=1.0):
    """A bead: a rolled hem, a rail or a rod. It lies in the atlas as straight strips, none longer than 3 m."""
    bm = bmesh.new()
    strip = bm.loops.layers.uv.new("atlas")
    pts = [Vector(p) for p in points]
    along = [0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        along.append(along[-1] + (b - a).length)
    rows = []
    for i, p in enumerate(pts):
        a = pts[i - 1] if i or closed else pts[0]
        b = pts[(i + 1) % len(pts)] if closed else pts[min(i + 1, len(pts) - 1)]
        d = (b - a).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        up = side.cross(d)
        rows.append([bm.verts.new(p + side * math.cos(t) * r + up * math.sin(t) * r * squash) for t in (2 * math.pi * k / sides for k in range(sides))])
    for i in range(len(rows) if closed else len(rows) - 1):
        a, b = rows[i], rows[(i + 1) % len(rows)]
        for k in range(sides):
            f = bm.faces.new((a[k], b[k], b[(k + 1) % sides], a[(k + 1) % sides]))
            round_ = 2 * math.pi * r / sides
            for loop, c in zip(f.loops, ((along[i], k), (along[i + 1], k), (along[i + 1], k + 1), (along[i], k + 1))):
                loop[strip].uv = (c[0], c[1] * round_ + 10 * (along[i] // 3))
    if not closed:
        for row in (rows[0], rows[-1][::-1]):
            for loop in bm.faces.new(row).loops:
                loop[strip].uv = (0, 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return dense(thing(name, bm, material, 50), 0.35)


def cut(name, outline, holes, thick, material, bevel=0.006, frame=None):
    """A plate stamped out of a sheet, holes and all, lying in x-y with its middle at z = 0."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = max(thick / 2 - bevel, 0.0005)
    curve.bevel_depth = bevel
    curve.bevel_resolution = 1
    for loop in (outline, *holes):
        spline = curve.splines.new("POLY")
        spline.points.add(len(loop) - 1)
        for q, p in zip(spline.points, loop):
            q.co = (p[0], p[1], 0, 1)
        spline.use_cyclic_u = True
    temp = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(temp)
    data = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    bm = bmesh.new()
    bm.from_mesh(data)
    for layer in list(bm.loops.layers.uv):
        bm.loops.layers.uv.remove(layer)
    uv = bm.loops.layers.uv.new("print")
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    box = frame or ((min(xs), min(ys)), (max(xs), max(ys)))
    for f in bm.faces:
        f.material_index = 0
        flat(f, uv, box)
    return thing(name, bm, material, 40)


def circle(x, y, r, count=28):
    return [(x + px, y + py) for px, py in ring(r, count)]


def drum(name, r, z0, z1, material, count=40, soft=0.02, caps=True):
    rows = [(z0, ring(r - soft, count)), (z0 + soft, ring(r, count)), (z1 - soft, ring(r, count)), (z1, ring(r - soft, count))]
    cap = material if caps else None
    return loft(name, rows, material, caps=(cap, cap))


def tabs(name, spots, material, size=(0.12, 0.06)):
    """Folded tabs. spots: [((x, y, z), direction in degrees)], each lying flat and pointing that way."""
    bm = bmesh.new()
    for (x, y, z), a in spots:
        turn = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, "Z")
        w, l = size
        rows = []
        for px, pz, k in ((0.0, 0.05, 1), (0.004, 0.022, 1), (0.02, 0.012, 1), (l + 0.02, 0.010, 0.7)):
            rows.append([bm.verts.new(turn @ Vector((px, s * w / 2 * k, pz))) for s in (-1, 1)] + [bm.verts.new(turn @ Vector((px, s * w / 2 * k, pz - 0.014))) for s in (1, -1)])
        for a_, b_ in zip(rows, rows[1:]):
            for k in range(4):
                bm.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))
        bm.faces.new(rows[-1])
        bm.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return thing(name, bm, material)


def key(name, size, parent=None, material=None):
    """The wind-up key, lying in x-z: a stem up from zero and two ears."""
    material = material or BRASS()
    hub = group(name, parent=parent)
    ear = size * 0.30
    top = size * 0.62
    parts = []
    waist = math.asin(0.62)
    lobe = [(waist - math.pi) + (2 * math.pi - 2 * waist) * i / 36 for i in range(37)]
    shape = [(ear * (1.06 + math.cos(a)), top + ear * math.sin(a)) for a in lobe]
    shape += [(-x, 2 * top - y) for x, y in shape]
    parts.append(cut(name + " ears", shape, [circle(s * ear * 1.14, top, ear * 0.52, 24) for s in (-1, 1)], size * 0.13, material, size * 0.03))
    for p in parts:
        p.rotation_euler = (math.radians(90), 0, 0)
        p.parent = hub
    stem = drum(name + " stem", size * 0.085, 0, top - ear * 0.4, material, 16, size * 0.01)
    collar = drum(name + " collar", size * 0.15, 0, size * 0.08, material, 20, size * 0.015)
    stem.parent = collar.parent = hub
    return hub


def wheel(name, r, wide, material, hub, parent, at):
    """A pressed disc that stands on its rim, axle along y."""
    out = 1 if at[1] >= 0 else -1
    rows = [(-wide / 2, ring(r * 0.92, 32)), (-wide / 2 + 0.01, ring(r, 32)), (wide / 2 - 0.01, ring(r, 32)), (wide / 2, ring(r * 0.93, 32)), (wide / 2, ring(r * 0.8, 32)), (wide / 2 - 0.02, ring(r * 0.72, 32)), (wide / 2 - 0.02, ring(r * 0.4, 32)), (wide / 2 + 0.012, ring(r * 0.3, 32))]
    disc = loft(name, rows, material, caps=(material, hub), v=[0, 0.1, 0.2, 0.3, 0.4, 0.6, 0.8, 1])
    disc.rotation_euler = (math.radians(-90 * out), 0, 0)
    disc.location = at
    disc.parent = parent
    return disc
