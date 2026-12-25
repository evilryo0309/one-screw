"""Shapes, wet materials and lamps for the night-lanterns look.

A lamp is three things a browser can show: a glowing bead, a light, and a soft halo drawn on a card that faces the camera.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = math.tau
Q = math.pi / 2
FOG = (0.008, 0.027, 0.092)
"""Few triangles, for a page."""
coarse = False
_stack = []
_mats = {}
_halos = []


class group:
    """Everything made inside `with group(...)` hangs on one empty, so a moving part stays one rigid object."""

    def __init__(self, name, at=(0, 0, 0), faces=0.0, lift=0.0, roll=0.0):
        self.thing = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.thing)
        self.thing.location = at
        self.thing.rotation_euler = (math.radians(roll), -math.radians(lift), math.radians(faces))
        if _stack:
            self.thing.parent = _stack[-1]

    def __enter__(self):
        _stack.append(self.thing)
        return self.thing

    def __exit__(self, *_):
        _stack.pop()


def add(name, data, mat=None):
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
        self.out = self.tree.nodes["Material Output"]

    def new(self, kind, **props):
        node = self.tree.nodes.new(kind)
        for key, value in props.items():
            setattr(node, key, value)
        return node

    def link(self, a, b):
        self.tree.links.new(a, b)

    def put(self, socket, v):
        if isinstance(v, tuple):
            socket.default_value = (*v, 1) if len(socket.default_value) == 4 else v
        elif isinstance(v, (int, float)):
            socket.default_value = v
        else:
            self.link(v, socket)

    def math(self, op, a, b=None, c=None):
        node = self.new("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(node.inputs[i], v)
        return node.outputs[0]

    def smooth(self, value, lo, hi, to=(0, 1)):
        node = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.link(value, node.inputs[0])
        for i, v in zip((1, 2, 3, 4), (lo, hi, *to)):
            node.inputs[i].default_value = v
        return node.outputs[0]

    def coords(self, scale=(1, 1, 1), kind="Object", turn=0.0):
        out = self.new("ShaderNodeTexCoord").outputs[kind]
        if scale == (1, 1, 1) and not turn:
            return out
        node = self.new("ShaderNodeMapping")
        self.link(out, node.inputs[0])
        node.inputs["Scale"].default_value = scale
        node.inputs["Rotation"].default_value = (0, 0, turn)
        return node.outputs[0]

    def noise(self, scale, detail=3, rough=0.5, coord=None):
        node = self.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        self.link(coord or self.coords(), node.inputs["Vector"])
        return node.outputs["Fac"]

    def bricks(self, wide, high, gap, coord=None, shift=0.5):
        """Returns how much of a joint this is (1 in the joint), and one grey per stone."""
        node = self.new("ShaderNodeTexBrick", offset=shift)
        node.inputs["Color1"].default_value = (0, 0, 0, 1)
        node.inputs["Color2"].default_value = (1, 1, 1, 1)
        node.inputs["Mortar"].default_value = (0.5, 0.5, 0.5, 1)
        node.inputs["Scale"].default_value = 1
        node.inputs["Mortar Size"].default_value = gap
        node.inputs["Mortar Smooth"].default_value = 0.6
        node.inputs["Brick Width"].default_value = wide
        node.inputs["Row Height"].default_value = high
        self.link(coord or self.coords(), node.inputs["Vector"])
        return node.outputs["Fac"], node.outputs["Color"]

    def mix(self, fac, a, b, mode="MIX"):
        node = self.new("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for socket, v in ((node.inputs[0], fac), (node.inputs[6], a), (node.inputs[7], b)):
            self.put(socket, v)
        return node.outputs[2]

    def bump(self, height, strength, distance, normal=None):
        node = self.new("ShaderNodeBump")
        node.inputs["Strength"].default_value = strength
        node.inputs["Distance"].default_value = distance
        self.link(height, node.inputs["Height"])
        if normal:
            self.link(normal, node.inputs["Normal"])
        return node.outputs[0]

    def set(self, **values):
        names = dict(base="Base Color", rough="Roughness", metal="Metallic", coat="Coat Weight", ior="IOR",
                     coat_rough="Coat Roughness", normal="Normal", glow="Emission Strength", glow_rgb="Emission Color",
                     coat_normal="Coat Normal")
        for key, v in values.items():
            self.put(self.shader.inputs[names[key]], v)

    def fog(self, start, thick):
        """Distance fog, as three.js has it: far things fade into one blue."""
        away = self.new("ShaderNodeCameraData").outputs["View Distance"]
        far = self.math("MULTIPLY", self.math("MAXIMUM", self.math("SUBTRACT", away, start), 0.0), -thick)
        amount = self.math("SUBTRACT", 1.0, self.math("EXPONENT", far))
        glow = self.new("ShaderNodeEmission")
        glow.inputs[0].default_value = (*FOG, 1)
        blend = self.new("ShaderNodeMixShader")
        self.link(amount, blend.inputs[0])
        self.link(self.shader.outputs[0], blend.inputs[1])
        self.link(glow.outputs[0], blend.inputs[2])
        self.link(blend.outputs[0], self.out.inputs[0])


def wet(name, rgb, rough=0.5, metal=0.0, film=0.45, mottle=0.25, grain=9.0, floor=0.0):
    """Any painted or stone thing after rain: its own colour under a thin film of water.
    `floor` is a little light of its own, so a part that moves keeps its colour in the dark."""
    if name not in _mats:
        n = Nodes(name)
        tone = n.smooth(n.noise(grain, 4, 0.6), 0.3, 0.72, (1 - mottle, 1 + mottle * 0.5))
        colour = n.new("ShaderNodeVectorMath", operation="SCALE")
        colour.inputs[0].default_value = rgb
        n.link(tone, colour.inputs[3])
        n.set(base=colour.outputs[0], rough=rough, metal=metal, coat=film,
              coat_rough=n.smooth(n.noise(3.0, 3), 0.35, 0.65, (0.05, 0.28)), normal=n.bump(n.noise(grain * 2, 3), 0.12, 0.02))
        if floor:
            n.set(glow=floor, glow_rgb=colour.outputs[0])
        n.mat["rgb"], n.mat["metal"], n.mat["film"], n.mat["floor"] = rgb, metal, film, floor
        _mats[name] = n.mat
    return _mats[name]


def slates(name, rgb, wide=0.16, high=0.095, film=0.75):
    """Rows of slate. The roof's own x runs along the ridge and y down the slope."""
    if name not in _mats:
        n = Nodes(name)
        joint, tint = n.bricks(wide, high, 0.010)
        shade = n.mix(tint, tuple(c * 0.6 for c in rgb), tuple(c * 1.35 for c in rgb))
        step = n.new("ShaderNodeSeparateXYZ")
        n.link(n.coords(), step.inputs[0])
        lap = n.math("FRACT", n.math("DIVIDE", step.outputs[1], high))
        height = n.math("SUBTRACT", n.math("MULTIPLY", lap, 0.7), joint)
        n.set(base=n.mix(joint, shade, tuple(c * 0.2 for c in rgb)), rough=0.42, coat=film, coat_rough=0.12)
        normal = n.bump(height, 0.55, 0.02)
        n.set(normal=normal, coat_normal=normal)
        _mats[name] = n.mat
    return _mats[name]


def shining(n, seen, cast):
    """One strength for the eye, so a lamp keeps its colour, and a higher one for what it does to the wet stone.
    A browser does the same by turning the mirrored picture up."""
    eye = n.new("ShaderNodeLightPath").outputs["Is Camera Ray"]
    return n.math("ADD", n.math("MULTIPLY", eye, seen), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, eye), cast))


def glow(name, rgb, seen, cast=None):
    if name not in _mats:
        n = Nodes(name)
        n.set(base=(0, 0, 0), rough=0.3, glow=shining(n, seen, cast or seen), glow_rgb=rgb)
        n.mat["lamp"], n.mat["rgb"], n.mat["cast"] = seen, rgb, cast or seen
        _mats[name] = n.mat
    return _mats[name]


def pane(name, rgb, seen, cast, uneven=0.6):
    """Lit glass: brighter where the lamp hangs, darker into the corners. In a browser this is painted in the texture."""
    if name not in _mats:
        n = Nodes(name)
        patch = n.smooth(n.noise(2.6, 2, 0.5, n.coords(kind="Object")), 0.30, 0.68, (1 - uneven, 1.15))
        n.set(base=(0.01, 0.01, 0.01), rough=0.08, glow=n.math("MULTIPLY", patch, shining(n, seen, cast)), glow_rgb=rgb)
        n.mat["lamp"], n.mat["rgb"], n.mat["cast"] = seen, rgb, cast
        _mats[name] = n.mat
    return _mats[name]


def light_card(name, shape):
    """Adds light and hides nothing. The object's colour tints it and the object's alpha sets its strength."""
    if name in _mats:
        return _mats[name]
    n = Nodes(name)
    info = n.new("ShaderNodeObjectInfo")
    uv = n.new("ShaderNodeSeparateXYZ")
    n.link(n.new("ShaderNodeTexCoord").outputs["UV"], uv.inputs[0])
    u, v = uv.outputs[0], uv.outputs[1]
    if shape == "halo":
        x, y = n.math("SUBTRACT", u, 0.5), n.math("SUBTRACT", v, 0.5)
        r = n.math("MULTIPLY", n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y))), 2.0)
        soft = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, r), 0.0), 3.0)
        core = n.math("DIVIDE", 0.012, n.math("ADD", n.math("MULTIPLY", r, r), 0.02))
        amount = n.math("MULTIPLY", soft, n.math("ADD", 0.45, core))
    elif shape == "streak":
        x, y = n.math("SUBTRACT", u, 0.5), n.math("SUBTRACT", v, 0.5)
        across = n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", y, y), -520.0))
        along = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.math("ABSOLUTE", x), 2.0)), 0.0), 3.0)
        amount = n.math("MULTIPLY", across, along)
    else:
        facing = n.new("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        geo = n.new("ShaderNodeNewGeometry")
        n.link(geo.outputs["Normal"], facing.inputs[0])
        n.link(geo.outputs["Incoming"], facing.inputs[1])
        middle = n.math("POWER", n.math("ABSOLUTE", facing.outputs["Value"]), 2.6)
        thin = n.math("DIVIDE", 1.0, n.math("ADD", 1.0, n.math("MULTIPLY", u, 3.0)))
        fade = n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, u), 0.0), 2.4), thin), n.smooth(u, 0.0, 0.03))
        amount = n.math("MULTIPLY", middle, fade)
    shine = n.new("ShaderNodeEmission")
    n.link(info.outputs["Color"], shine.inputs[0])
    n.link(n.math("MULTIPLY", amount, info.outputs["Alpha"]), shine.inputs[1])
    clear = n.new("ShaderNodeBsdfTransparent")
    both = n.new("ShaderNodeAddShader")
    n.link(shine.outputs[0], both.inputs[0])
    n.link(clear.outputs[0], both.inputs[1])
    n.link(both.outputs[0], n.out.inputs[0])
    n.tree.nodes.remove(n.shader)
    n.mat.surface_render_method = "BLENDED"
    _mats[name] = n.mat
    return n.mat


def only_seen(thing):
    thing.visible_shadow = thing.visible_diffuse = thing.visible_glossy = thing.visible_transmission = False
    thing.visible_volume_scatter = False
    return thing


# ---------------------------------------------------------------- shapes


def finish(bm, name, mat, bevel=0.0, segments=2, angle=32):
    if bevel:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(28)]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1 if coarse else segments, profile=0.6, affect="EDGES")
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


def mid(size, at=0.0):
    return (at - size / 2, at + size / 2)


def box(name, x, y, z, mat, bevel=0.012, taper=1.0):
    cx, cy = sum(x) / 2, sum(y) / 2
    verts = [(cx + (a - cx) * (taper if c == z[1] else 1), cy + (b - cy) * (taper if c == z[1] else 1), c) for a in x for b in y for c in z]
    return hull(name, verts, BOX, mat, bevel)


def lathe(name, profile, mat, at=(0, 0, 0), seg=48, start=0.0, rot=None):
    if coarse and seg > 8:
        seg = max(8, seg // 2)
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


def drum(name, r, z, mat, at=(0, 0, 0), seg=40, bevel=0.012, rot=None, top=None):
    lo, hi = z
    t = top if top is not None else r
    b = min(bevel, r * 0.4, (hi - lo) * 0.4)
    return lathe(name, [(0, lo), (r - b, lo), (r, lo + b), (t, hi - b), (t - b, hi), (0, hi)], mat, at, seg, rot=rot)


def ball(name, r, at, mat, squash=1.0, seg=20):
    rows = 5 if coarse else 10
    return lathe(name, [(r * math.sin(math.pi * i / rows), -r * squash * math.cos(math.pi * i / rows)) for i in range(rows + 1)], mat, at, seg)


def arc(cx, cy, r, a, b, n):
    return [(cx + r * math.cos(a + (b - a) * i / n), cy + r * math.sin(a + (b - a) * i / n)) for i in range(n + 1)]


def circle(cx, cy, r, n=96):
    return arc(cx, cy, r, 0, TAU, n)[:-1]


def rrect(x, y, r, n=8):
    if coarse:
        n = max(3, n // 2)
    (x0, x1), (y0, y1) = x, y
    return (arc(x1 - r, y0 + r, r, -Q, 0, n) + arc(x1 - r, y1 - r, r, 0, Q, n)
            + arc(x0 + r, y1 - r, r, Q, 2 * Q, n) + arc(x0 + r, y0 + r, r, 2 * Q, 3 * Q, n))


def plate(name, outlines, z, mat, bevel=0.012, segments=2):
    """A flat plate cut from outlines; an outline inside another one is a hole."""
    lo, hi = z
    b = min(bevel, (hi - lo) * 0.45)
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = (hi - lo) / 2 - b
    curve.bevel_depth = b
    curve.bevel_resolution = 0 if coarse else segments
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
    curve.bevel_resolution = 0 if coarse else resolution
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


# ---------------------------------------------------------------- lamps

WARM = (1.0, 0.42, 0.095)
AMBER = (1.0, 0.31, 0.030)
GOLD = (1.0, 0.54, 0.17)
RED = (1.0, 0.035, 0.018)
TEAL = (0.05, 0.85, 0.72)
MOON = (0.45, 0.66, 1.0)


def bulb_paint(rgb, strength):
    return glow(f"bulb {rgb} {strength}", rgb, 0.9 + strength * 0.10, strength)


def halo(at, size, rgb, strength):
    """Remember a soft card at a place on the part being built. `face_camera` draws them all at the end.
    Red light on blue mist turns purple at the rim, so a warm halo is a little yellower than its lamp."""
    if rgb[0] > 0.9 and rgb[1] > 0.2:
        rgb = (1.0, rgb[1] * 0.7 + 0.18, rgb[2] * 0.8 + 0.04)
    _halos.append((_stack[-1] if _stack else None, Vector(at), size, rgb, strength))


def light(at, rgb, watts, r=0.04, kind="POINT", to=None, angle=60, blend=0.6, size=None):
    data = bpy.data.lights.new("light", kind)
    data.color = rgb
    data.energy = watts
    if kind == "AREA":
        data.shape = "RECTANGLE"
        data.size, data.size_y = size
    else:
        data.shadow_soft_size = r
    if kind == "SPOT":
        data.spot_size = math.radians(angle)
        data.spot_blend = blend
    thing = add("light", data)
    thing.location = at
    if to is not None:
        thing.rotation_euler = Vector(to).to_track_quat("-Z", "Y").to_euler()
    thing.visible_camera = False
    return thing


def bead(at, r, rgb, strength=14):
    """A bare bulb: seen and mirrored, but too small to light anything by itself."""
    thing = ball("bead", r, at, bulb_paint(rgb, strength), seg=10)
    thing.visible_shadow = thing.visible_diffuse = False
    return thing


def lamp(at, rgb=WARM, watts=6.0, r=0.05, spread=0.55, shine=1.0, strength=22):
    bead(at, r, rgb, strength)
    light(at, rgb, watts, r)
    if spread:
        halo(at, spread, rgb, shine)


def beam(at, to, long, r0, r1, rgb, strength, seg=48):
    """A cone of lit mist: an open shell that adds light, brightest along its middle."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rows = 24
    rings = []
    for k in range(rows + 1):
        t = k / rows
        rr = r0 + (r1 - r0) * t
        rings.append([bm.verts.new((t * long, rr * math.cos(TAU * i / seg), rr * math.sin(TAU * i / seg))) for i in range(seg)])
    for k in range(rows):
        for i in range(seg):
            j = (i + 1) % seg
            face = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
            face.smooth = True
            for loop, t in zip(face.loops, (k, k, k + 1, k + 1)):
                loop[uv].uv = (t / rows, 0)
    data = bpy.data.meshes.new("beam")
    bm.to_mesh(data)
    bm.free()
    thing = add("beam", data, light_card("beam card", "beam"))
    thing.location = at
    thing.rotation_euler = Vector(to).to_track_quat("X", "Z").to_euler()
    thing.color = (*rgb, strength)
    thing["beam"] = (long, r0, r1)
    return only_seen(thing)


def card(name, at, eye, wide, high, rgb, strength, shape, turn=0.0, nearer=0.12):
    data = bpy.data.meshes.new(name)
    data.from_pydata([(-wide / 2, -high / 2, 0), (wide / 2, -high / 2, 0), (wide / 2, high / 2, 0), (-wide / 2, high / 2, 0)], [], [(0, 1, 2, 3)])
    layer = data.uv_layers.new(name="UVMap")
    for loop, uv in zip(layer.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = uv
    data.materials.append(light_card(shape + " card", shape))
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    way = (eye - at).normalized()
    thing.matrix_world = Matrix.Translation(at + way * nearer) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(turn, 4, "Z")
    thing.color = (*rgb, strength)
    return only_seen(thing)


def turn_lamps(house, k):
    """Everything that shines in one group, brighter or darker by one factor."""
    family = {house, *house.children_recursive}
    for thing in family:
        if thing.type == "LIGHT":
            thing.data.energy *= k
        elif "beam" in thing:
            thing.color[3] *= k
        for slot in thing.material_slots:
            mat = slot.material
            if "lamp" in mat:
                slot.link = "OBJECT"
                slot.material = _dimmed(mat, k)
    for i, (parent, at, size, rgb, strength) in enumerate(_halos):
        if parent in family:
            _halos[i] = (parent, at, size, rgb, strength * k)


def _dimmed(mat, k):
    name = f"{mat.name} x {k}"
    if name not in _mats:
        dim = mat.copy()
        tree = dim.node_tree
        strength = tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        times = tree.nodes.new("ShaderNodeMath")
        times.operation = "MULTIPLY"
        times.inputs[1].default_value = k
        tree.links.new(strength.links[0].from_socket, times.inputs[0])
        tree.links.new(times.outputs[0], strength)
        dim["lamp"] *= k
        _mats[name] = dim
    return _mats[name]


def face_camera(eye):
    """Draws every halo. Returns each card with what it hangs on, its place there, its size, colour and strength."""
    bpy.context.view_layer.update()
    drawn = []
    for parent, at, size, rgb, strength in _halos:
        place = parent.matrix_world @ at if parent else at
        drawn.append((card("halo", place, eye, size * 2, size * 2, rgb, strength, "halo"), parent, at, size, rgb, strength))
    return drawn


# ---------------------------------------------------------------- numerals bent from wire


def _digit(d):
    e = lambda cx, cy, rx, ry, a, b, n=16: [(cx + rx * math.cos(a + (b - a) * i / n), cy + ry * math.sin(a + (b - a) * i / n)) for i in range(n + 1)]
    return {
        "0": [e(0, 0.5, 0.27, 0.5, 0, TAU, 32)],
        "1": [[(-0.16, 0.78), (0.05, 1.0), (0.05, 0.0)]],
        "5": [[(0.24, 1.0), (-0.2, 1.0), (-0.24, 0.55)] + e(0, 0.32, 0.28, 0.32, math.pi * 0.72, -math.pi * 0.8, 20)],
    }[d]


def number(text, size, z, r, mat, at):
    for i, d in enumerate(text):
        shift = (i - (len(text) - 1) / 2) * 0.68
        for stroke in _digit(d):
            wire("numeral " + text, [(at[0] + (u + shift) * size, at[1] + (v - 0.5) * size, z) for u, v in stroke], r, mat)
