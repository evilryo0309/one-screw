"""Builds the paper-and-tin town from town/layout.json and renders one still.

node tools/print-moment.ts "the second lift" 9.2 > work/moment.json   (from the repo root)
blender --background --factory-startup --python build.py -- <phone|desktop> <scale> <samples>

Writes work/<view>.exr with the light in separate layers. grade.py turns it into the picture.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).parent
VIEW, SCALE, SAMPLES = sys.argv[sys.argv.index("--") + 1 :][:3]
TOWN = json.loads((HERE / "../../town/layout.json").resolve().read_text("utf8"))
NOW = json.loads((HERE / "work/moment.json").read_text("utf8"))
SHEETS = HERE / "work/sheets"
IDENTITY = Matrix()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
materials = {}
part = [0]


def srgb(code):
    c = [int(code[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


def principled(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    return material, material.node_tree, material.node_tree.nodes["Principled BSDF"]


def tin(sheet, rough=0.42, coat=0.35):
    """Printed tin: the painted sheet, with bare metal where the paint is knocked off."""
    if sheet not in materials:
        material, tree, shader = principled(sheet)
        image = tree.nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(SHEETS / f"{sheet}.png"))
        image.interpolation = "Cubic"
        bare = tree.nodes.new("ShaderNodeTexImage")
        bare.image = bpy.data.images.load(str(SHEETS / f"{sheet}.bare.jpg"))
        bare.image.colorspace_settings.name = "Non-Color"
        tree.links.new(image.outputs[0], shader.inputs["Base Color"])
        metal = tree.nodes.new("ShaderNodeMath")
        metal.operation = "MULTIPLY"
        metal.inputs[1].default_value = 0.6
        tree.links.new(bare.outputs[0], metal.inputs[0])
        tree.links.new(metal.outputs[0], shader.inputs["Metallic"])
        shader.inputs["Roughness"].default_value = rough
        shader.inputs["Coat Weight"].default_value = coat
        shader.inputs["Coat Roughness"].default_value = 0.18
        materials[sheet] = material
    return materials[sheet]


def paper(sheet):
    return tin(sheet, 1.0, 0.0)


def solid(name, code, rough=0.4, metal=0.0):
    if name not in materials:
        material, _, shader = principled(name)
        shader.inputs["Base Color"].default_value = (*srgb(code), 1)
        shader.inputs["Roughness"].default_value = rough
        shader.inputs["Metallic"].default_value = metal
        materials[name] = material
    return materials[name]


STEEL = solid("steel", "#d5d6d0", 0.3, 0.6)
RIM = solid("rim", "#dfd6bf", 0.28, 0.55)
BRASS = solid("brass", "#e6ab3c", 0.26, 0.62)
INK = solid("ink", "#2a2b4a", 0.5)
WIRE = solid("wire", "#3a3a50", 0.5)
BARK = solid("bark", "#6f4a36", 0.7)
GLOW = solid("glow", "#f3a51e", 0.12)
FLOUR = solid("flour", "#f7efdc", 0.9)


def mesh(name, verts, faces, uvs, material, at=IDENTITY, smooth=None, bevel=0.0):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(v) for v in verts], [], faces)
    if uvs:
        layer = data.uv_layers.new()
        for face, poly in zip(uvs, data.polygons):
            for corner, loop in zip(face, poly.loop_indices):
                layer.data[loop].uv = corner
    data.materials.append(material)
    thing = bpy.data.objects.new(name, data)
    thing.matrix_world = at
    thing.pass_index = part[0]
    scene.collection.objects.link(thing)
    if smooth is not None:
        data.shade_smooth()
        data.set_sharp_from_angle(angle=math.radians(smooth))
    if bevel:
        edge = thing.modifiers.new("bevel", "BEVEL")
        edge.width, edge.segments = bevel, 2
        edge.limit_method = "ANGLE"
        edge.harden_normals = True
    return thing


def box(name, x, y, z, material, at=IDENTITY, bevel=0.012, metres=None):
    """A box. Each face shows the whole sheet, or the sheet at its real size when `metres` is given."""
    v = [Vector((a, b, c)) for a in x for b in y for c in z]
    faces = [(4, 6, 7, 5), (2, 0, 1, 3), (6, 2, 3, 7), (0, 4, 5, 1), (1, 5, 7, 3), (2, 6, 4, 0)]
    uvs = []
    for f in faces:
        w, h = (v[f[1]] - v[f[0]]).length, (v[f[3]] - v[f[0]]).length
        u1, v1 = (w / metres[0], h / metres[1]) if metres else (1, 1)
        uvs.append([(0, 0), (u1, 0), (u1, v1), (0, v1)])
    return mesh(name, v, faces, uvs, material, at, bevel=bevel)


def around(ring):
    lengths = [0.0]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        lengths.append(lengths[-1] + (Vector(b) - Vector(a)).length)
    return [d / lengths[-1] for d in lengths], lengths[-1]


def loft(name, rings, material, at=IDENTITY, vs=None, us=None, smooth=40, repeat=1.0):
    n = len(rings[0])
    us = us or around([tuple(p) for p in rings[0]])[0]
    vs = vs or [i / (len(rings) - 1) for i in range(len(rings))]
    verts = [p for ring in rings for p in ring]
    faces, uvs = [], []
    for r in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i))
            u0, u1 = us[i] * repeat, us[i + 1] * repeat
            uvs.append([(u0, vs[r]), (u1, vs[r]), (u1, vs[r + 1]), (u0, vs[r + 1])])
    return mesh(name, verts, faces, uvs, material, at, smooth)


def lid(name, ring, material, at=IDENTITY, frame=None):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    x0, x1, y0, y1 = frame or (min(xs), max(xs), min(ys), max(ys))
    uv = [((p[0] - x0) / (x1 - x0), (p[1] - y0) / (y1 - y0)) for p in ring]
    return mesh(name, ring, [tuple(range(len(ring)))], [uv], material, at)


def lift(plan, z, scale=(1, 1)):
    return [(p[0] * scale[0], p[1] * scale[1], z) for p in plan]


def dome(name, plan, z, high, material, at=IDENTITY, steps=7, flat=0.0, over=1.0):
    """A pressed lid: the plan rises on a quarter ellipse. The sheet lies on it from above."""
    xs, ys = [p[0] for p in plan], [p[1] for p in plan]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    rings = []
    for i in range(steps + 1):
        a = i / steps * math.pi / 2
        k = over * (flat + (1 - flat) * math.cos(a)) if flat else over * max(0.02, math.cos(a))
        rings.append(lift(plan, z + high * math.sin(a), (k, k)))
    verts = [p for ring in rings for p in ring]
    n = len(plan)
    faces = [
        (r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i)
        for r in range(steps)
        for i in range(n)
    ]
    faces.append(tuple(steps * n + i for i in range(n)))

    def uv(p):
        return ((p[0] / over - x0) / (x1 - x0), (p[1] / over - y0) / (y1 - y0))

    return mesh(name, verts, faces, [[uv(verts[i]) for i in f] for f in faces], material, at, 50)


def circle(r, n=40, turn=0.0):
    return [(r * math.cos(turn + i / n * math.tau), r * math.sin(turn + i / n * math.tau)) for i in range(n)]


def round_box(l, w, r, n=8):
    """Rounded rectangle, counter-clockwise from the middle of the front."""
    pts = [(l / 2, 0)]
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx * (l / 2 - r) + r * math.cos(a), cy * (w / 2 - r) + r * math.sin(a)))
    return pts


def tube(name, points, r, material, at=IDENTITY, closed=False, sides=8):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = sides // 4
    curve.use_fill_caps = True
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, q in zip(line.points, points):
        p.co = (*q, 1)
    line.use_cyclic_u = closed
    for s in curve.splines:
        s.use_smooth = True
    curve.materials.append(material)
    thing = bpy.data.objects.new(name, curve)
    thing.matrix_world = at
    thing.pass_index = part[0]
    scene.collection.objects.link(thing)
    return thing


def drum(name, r0, r1, z0, z1, material, at=IDENTITY, top=None, n=40, turn=0.0):
    a, b = circle(r0, n, turn), circle(r1, n, turn)
    loft(name, [lift(a, z0), lift(b, z1)], material, at)
    lid(name + " top", lift(b, z1), top or material, at)


def place(at, faces=0.0, z=None):
    x, y = at[0], at[1]
    height = z if z is not None else (at[2] if len(at) > 2 else 0)
    return Matrix.Translation((x, y, height)) @ Matrix.Rotation(math.radians(faces), 4, "Z")


def new_part():
    part[0] += 1


def wheel(at, r=0.15, thick=0.05):
    """A pressed wheel facing local +y or -y, by the side of the car it sits on."""
    side = 1 if at.translation.y >= 0 else -1
    turned = at @ Matrix.Rotation(-side * math.pi / 2, 4, "X")
    drum("tyre", r, r * 0.96, -thick / 2, thick / 2, INK, turned, tin("wheel"), 28)


# ---------------------------------------------------------------- the page and the tray
box("page", (-20, 22), (-14, 20), (-1.0, -0.9), paper("page"), bevel=0)

tray, canal = TOWN["tray"], TOWN["canal"]
(tx0, tx1), (ty0, ty1), (tz0, _) = tray["x"], tray["y"], tray["z"]
corner = tray["corner"]
frame = (tx0, tx1, ty0, ty1)


def bank(name, x0, x1, round_west):
    new_part()
    pts = []
    for cx, cy, a0, soft in (
        (x1, ty1, 0, not round_west),
        (x0, ty1, 90, round_west),
        (x0, ty0, 180, round_west),
        (x1, ty0, 270, not round_west),
    ):
        if not soft:
            pts.append((cx, cy))
            continue
        sx, sy = (1 if a0 in (0, 270) else -1), (1 if a0 in (0, 90) else -1)
        for i in range(13):
            a = math.radians(a0 + 90 * i / 12)
            pts.append((cx - sx * corner + corner * math.cos(a), cy - sy * corner + corner * math.sin(a)))
    length = around(lift(pts, 0))[1]
    loft(name + " side", [lift(pts, tz0), lift(pts, 0)], tin("traySide"), repeat=length / 6)
    lid(name, lift(pts, 0), tin("ground", 0.6, 0.12), frame=frame)
    tube(name + " rim", lift(pts, 0.0), 0.035, RIM, closed=True)
    tube(name + " foot", lift(pts, tz0 + 0.05), 0.05, RIM, closed=True)


bank("west bank", tx0, canal["x"][0], True)
bank("east bank", canal["x"][1], tx1, False)
new_part()
wx0, wx1 = canal["x"]
lid("water", [(wx0, ty0, -0.35), (wx1, ty0, -0.35), (wx1, ty1, -0.35), (wx0, ty1, -0.35)], tin("water", 0.16, 0.6))
for x, order in ((wx0 + 0.004, 1), (wx1 - 0.004, -1)):
    q = [(x, ty0, -0.5), (x, ty1, -0.5), (x, ty1, 0), (x, ty0, 0)]
    mesh("canal wall", q, [(0, 1, 2, 3)[::order]], [[(0, 0), (1, 0), (1, 1), (0, 1)][::order]], tin("canalWall", 0.7, 0))
for y, order in ((ty0, 1), (ty1, -1)):
    q = [(wx0, y, tz0), (wx1, y, tz0), (wx1, y, -0.32), (wx0, y, -0.32)]
    u = 1.5 / 6
    mesh("canal end", q, [(0, 1, 2, 3)[::order]], [[(0, 0), (u, 0), (u, 0.3), (0, 0.3)][::order]], tin("traySide"))
    tube("canal lip", [(wx0, y, -0.32), (wx1, y, -0.32)], 0.03, RIM)
    tube("canal foot", [(wx0, y, tz0 + 0.05), (wx1, y, tz0 + 0.05)], 0.05, RIM)


def rails(points):
    new_part()
    for side in (-0.3, 0.3):
        line = []
        for i, p in enumerate(points):
            a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            d = (Vector(b[:2]) - Vector(a[:2])).normalized()
            line.append((p[0] - d.y * side, p[1] + d.x * side, 0.028))
        tube("rail", line, 0.032, STEEL)


rails(TOWN["tracks"]["ring"]["points"])
rails([p for p in TOWN["tracks"]["tram"]["points"] if p[0] >= wx1])
rails([p for p in TOWN["tracks"]["tram"]["points"] if p[0] <= wx0])

# ---------------------------------------------------------------- key
new_part()
key = TOWN["key"]
kx, ky, kz = key["at"]
tube("key shaft", [(kx - 0.1, ky, kz), (kx + 0.4, ky, kz)], 0.09, BRASS, sides=16)
drum("key collar", 0.17, 0.17, 0, 0.1, BRASS, Matrix.Translation((kx, ky, kz)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
curve = bpy.data.curves.new("key wings", "CURVE")
curve.dimensions, curve.fill_mode = "2D", "BOTH"
curve.extrude, curve.bevel_depth, curve.bevel_resolution = 0.055, 0.03, 3


def loop(points):
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, q in zip(line.points, points):
        p.co = (*q, 0, 1)
    line.use_cyclic_u = True


wing = []
for i in range(64):
    a = i / 64 * math.tau
    reach = 0.2 + 0.52 * abs(math.sin(a)) ** 1.2
    wing.append((0.27 * math.cos(a) * (1 + 0.45 * abs(math.sin(a))), reach * math.sin(a)))
loop(wing)
for side in (-1, 1):
    loop([(0.17 * math.cos(-i / 28 * math.tau), side * 0.41 + 0.15 * math.sin(-i / 28 * math.tau)) for i in range(28)])
curve.materials.append(BRASS)
wings = bpy.data.objects.new("key wings", curve)
wings.matrix_world = place((kx + 0.6, ky, kz))
wings.pass_index = part[0]
scene.collection.objects.link(wings)

# ---------------------------------------------------------------- tram
new_part()
t = place(NOW["tram"]["at"], NOW["tram"]["faces"])
plan = round_box(1.96, 0.9, 0.3)
loft("tram side", [lift(plan, 0.18), lift(plan, 0.82)], tin("tramSide"), t)
box("tram floor", (-0.8, 0.8), (-0.32, 0.32), (0.1, 0.2), INK, t)
tube("tram skirt", lift(plan, 0.18), 0.022, RIM, t, True)
roof_plan = round_box(1.96, 0.95, 0.32)
dome("tram roof", roof_plan, 0.82, 0.13, tin("tramRoof"), t, flat=0.55)
tube("tram gutter", lift(roof_plan, 0.82), 0.02, solid("cream line", "#f3e6c4", 0.35), t, True)
dome("tram vent", round_box(1.15, 0.42, 0.16), 0.93, 0.1, tin("creamTin"), t, flat=0.7)
tube("tram lamp", [(0.95, 0, 0.42), (1.0, 0, 0.42)], 0.07, BRASS, t, sides=16)
for x in (-0.55, 0.55):
    for y in (-0.42, 0.42):
        side = 1 if y > 0 else -1
        spot = t @ Matrix.Translation((x, y, 0.16)) @ Matrix.Rotation(-side * math.pi / 2, 4, "X")
        drum("tram wheel", 0.15, 0.145, -0.02, 0.045, INK, spot, tin("wheel"), 28)

# ---------------------------------------------------------------- flour cart
new_part()
f = place(NOW["flour"]["at"], NOW["flour"]["faces"])


def oblong(l, w, z):
    return [(l / 2, -w / 2, z), (l / 2, w / 2, z), (-l / 2, w / 2, z), (-l / 2, -w / 2, z)]


low, high = oblong(1.16, 0.66, 0.26), oblong(1.48, 0.92, 0.72)
loft("cart side", [low, high], tin("cartSide"), f, smooth=None)
loft("cart inside", [oblong(1.44, 0.88, 0.72), oblong(1.3, 0.76, 0.52)], tin("mustard"), f, smooth=None)
lid("cart flour", oblong(1.3, 0.76, 0.56), FLOUR, f)
tube("cart rim", high, 0.03, RIM, f, True)
box("cart floor", (-0.68, 0.68), (-0.26, 0.26), (0.14, 0.27), tin("navy"), f, metres=(1.3, 0.6))
for x in (-0.46, 0.46):
    for y in (-0.36, 0.36):
        side = 1 if y > 0 else -1
        spot = f @ Matrix.Translation((x, y, 0.19)) @ Matrix.Rotation(-side * math.pi / 2, 4, "X")
        drum("cart wheel", 0.19, 0.185, -0.03, 0.035, INK, spot, tin("wheel"), 28)
for x in (-0.76, 0.76):
    tube("cart buffer", [(x, -0.2, 0.2), (x, 0.2, 0.2)], 0.035, RIM, f)
grid, sack_verts, sack_faces, sack_uvs = 14, [], [], []
for face in (1, -1):
    for i in range(grid + 1):
        for j in range(grid + 1):
            u, v = i / grid * 2 - 1, j / grid * 2 - 1
            pull_x, pull_y = 1 - 0.09 * (1 - v * v), 1 - 0.13 * (1 - u * u)
            puff = 0.2 * ((1 - u**4) * (1 - v**4)) ** 0.55 * (1 + 0.05 * math.sin(7 * u + 4 * v))
            sack_verts.append((0.5 * u * pull_x, 0.36 * v * pull_y, 0.77 + face * puff))
    base = 0 if face == 1 else (grid + 1) ** 2
    for i in range(grid):
        for j in range(grid):
            q = [base + i * (grid + 1) + j, base + (i + 1) * (grid + 1) + j, base + (i + 1) * (grid + 1) + j + 1, base + i * (grid + 1) + j + 1]
            sack_faces.append(tuple(q[::face]))
            sack_uvs.append([(k % (grid + 1) / grid, 1 - (k - base) // (grid + 1) / grid) for k in q[::face]])
mesh("sack", sack_verts, sack_faces, sack_uvs, tin("sack", 0.9, 0), f @ Matrix.Rotation(math.radians(7), 4, "Z"), 80)

# ---------------------------------------------------------------- boat
new_part()
b = place(NOW["boat"]["at"], NOW["boat"]["faces"])


def hull(wide, long, z, sheer=0.0):
    """Round stern, pointed bow, counter-clockwise from the bow."""
    half = []
    for i in range(17):
        s = i / 16
        x = 0.9 - 1.8 * s
        y = 0.5 * min(1, (s / 0.42) ** 0.62) if s < 0.42 else 0.5
        if s > 0.82:
            y = 0.5 * math.sqrt(max(0, 1 - ((s - 0.82) / 0.18) ** 2)) * 0.45 + 0.275 * (1 - (s - 0.82) / 0.18)
        half.append((x * long, y * wide, z + sheer * max(0, 1 - s / 0.5) ** 2))
    return half + [(x, -y, h) for x, y, h in half[-1:0:-1] if y > 1e-6]


rings = [hull(0.62, 0.84, -0.1), hull(0.86, 0.93, 0.12), hull(0.93, 0.98, 0.42, 0.1)]
loft("hull", rings, tin("boatHull"), b, vs=[0, 0.35, 1])
lid("deck", hull(0.9, 0.95, 0.345), tin("boatDeck"), b)
loft("bulwark", [hull(0.9, 0.95, 0.42, 0.1), hull(0.9, 0.95, 0.34)], tin("creamTin"), b)
tube("gunwale", hull(0.93, 0.98, 0.42, 0.1), 0.028, solid("cream line", "#f3e6c4", 0.35), b, True)
house = [(p[0] + 0.24, p[1]) for p in round_box(0.5, 0.5, 0.04, 2)]
loft("cabin", [lift(house, 0.34), lift(house, 0.7)], tin("cabin"), b)
box("cabin roof", (-0.06, 0.55), (-0.31, 0.31), (0.7, 0.75), tin("blueTin"), b, metres=(1, 0.6))
drum("funnel", 0.1, 0.1, 0.75, 1.09, tin("funnel"), b @ Matrix.Translation((0.2, 0, 0)), INK, 24)
tube("bow lamp", [(0.68, 0, 0.4), (0.68, 0, 0.62)], 0.02, INK, b)
crate = Matrix.Translation(NOW["crane"]["crate"]) @ Matrix.Rotation(math.radians(8), 4, "Z")
new_part()
box("crate", (-0.29, 0.29), (-0.29, 0.29), (0.0, 0.5), tin("crate", 0.7, 0), crate)

# ---------------------------------------------------------------- bridge
new_part()
bridge = TOWN["bridge"]
hinge = Matrix.Translation(bridge["hinge"])
leaf = hinge @ Matrix.Rotation(-math.radians(NOW["bridge"]), 4, "Y")
span, wide = bridge["deck"]["x"][1] - bridge["deck"]["x"][0], bridge["deck"]["y"][1] - bridge["deck"]["y"][0]
q = [(0, -wide / 2, 0.02), (span, -wide / 2, 0.02), (span, wide / 2, 0.02), (0, wide / 2, 0.02)]
mesh("leaf top", q, [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]], tin("leafTop"), leaf)
q = [(x, y, -0.05) for x, y, _ in q]
mesh("leaf under", q, [(3, 2, 1, 0)], [[(0, 1), (1, 1), (1, 0), (0, 0)]], tin("leafUnder"), leaf)
for side in (-1, 1):
    y = side * (wide / 2 - 0.03)
    box("leaf girder", (0, span), (y - 0.03, y + 0.03), (-0.09, 0.1), tin("hazard"), leaf, 0.008, metres=(1.5, 0.18))
    tube("leaf rail", [(0, side * 0.3, 0.045), (span, side * 0.3, 0.045)], 0.032, STEEL, leaf)
box("leaf tip", (span - 0.05, span), (-wide / 2, wide / 2), (-0.09, 0.05), tin("hazard"), leaf, 0.008, metres=(1.5, 0.18))
fx, fy, fz = bridge["frame"]
new_part()
for side in (-1, 1):
    y = side * (fy / 2 - 0.02)
    tower = hinge @ Matrix.Translation((-0.02, y, 0))
    square = [(0.1, -0.08), (0.1, 0.08), (-0.1, 0.08), (-0.1, -0.08)]
    loft("tower", [lift(square, 0), lift(square, fz - 0.12)], tin("tower"), tower, smooth=None)
    box("tower foot", (-0.13, 0.13), (-0.11, 0.11), (0, 0.12), tin("navy"), tower, metres=(1.3, 0.6))
    drum("pulley", 0.13, 0.13, -0.03, 0.03, INK, tower @ Matrix.Translation((0.05, side * 0.1, fz - 0.16)) @ Matrix.Rotation(-side * math.pi / 2, 4, "X"), tin("wheel"), 24)
    tip = leaf @ Vector((span - 0.05, side * (wide / 2 - 0.03), 0.1))
    tube("chain", [tuple(hinge @ Vector((0.08, y + side * 0.1, fz - 0.05))), tuple(tip)], 0.014, WIRE)
box("beam", (-0.12, 0.1), (-fy / 2 - 0.04, fy / 2 + 0.04), (fz - 0.16, fz - 0.01), tin("navy"), hinge, metres=(1.3, 0.6))

# ---------------------------------------------------------------- crane
new_part()
crane = TOWN["crane"]
c = Matrix.Translation(crane["at"])
turn = c @ Matrix.Rotation(math.radians(NOW["crane"]["faces"]), 4, "Z")
top = crane["height"] - 0.2
base_plan = round_box(crane["base"], crane["base"], 0.1, 4)
loft("crane plinth", [lift(base_plan, 0), lift(base_plan, 0.24)], tin("plinth", 0.7, 0), c)
lid("crane plinth top", lift(base_plan, 0.24), tin("mustard"), c)
drum("crane ring", 0.36, 0.36, 0.24, 0.32, STEEL, c)
cab = [(0.34, -0.34), (0.34, 0.34), (-0.34, 0.34), (-0.34, -0.34)]
loft("crane cab", [lift(cab, 0.32), lift(cab, 0.98)], tin("craneCab"), turn, us=[0, 0.25, 0.5, 0.75, 1], smooth=None)
box("crane cab roof", (-0.4, 0.4), (-0.4, 0.4), (0.98, 1.04), tin("mustard"), turn, metres=(0.8, 0.5))
GREEN = tin("green")


def beam(name, a, b2, wide2, deep, at):
    a, b2 = Vector(a), Vector(b2)
    d = b2 - a
    aim = at @ Matrix.Translation(a) @ d.to_track_quat("X", "Z").to_matrix().to_4x4()
    box(name, (0, d.length), (-wide2 / 2, wide2 / 2), (-deep / 2, deep / 2), GREEN, aim, 0.008, metres=(2.4, 0.6))


for sx in (-1, 1):
    for sy in (-1, 1):
        beam("mast leg", (sx * 0.2, sy * 0.2, 1.04), (sx * 0.12, sy * 0.12, top - 0.2), 0.075, 0.075, turn)
levels = [1.06, 1.42, 1.78, 2.1]
for z0, z1 in zip(levels, levels[1:]):
    r0, r1 = (0.2 - 0.08 * (z - 1.04) / 1.26 for z in (z0, z1))
    for sy in (-1, 1):
        beam("mast brace", (-r0, sy * r0, z0), (r1, sy * r1, z1), 0.05, 0.05, turn)
        beam("mast brace", (sy * r0, r0, z0), (sy * r1, -r1, z1), 0.05, 0.05, turn)
arm = math.dist(crane["swing"]["points"][0][:2], crane["at"][:2])
box("crane head", (-0.18, 0.18), (-0.18, 0.18), (top - 0.24, top - 0.14), tin("mustard"), turn, metres=(0.8, 0.5))
for sy in (-0.12, 0.12):
    beam("jib low", (-0.6, sy, top - 0.1), (arm + 0.12, sy, top - 0.1), 0.05, 0.07, turn)
    for i in range(6):
        x0 = 0.1 + i * 0.37
        hi = top + 0.18 - 0.1 * i / 6
        beam("jib brace", (x0, sy, top - 0.1), (x0 + 0.185, 0, hi), 0.045, 0.045, turn)
        beam("jib brace", (x0 + 0.185, 0, hi), (x0 + 0.37, sy, top - 0.1), 0.045, 0.045, turn)
beam("jib high", (-0.3, 0, top + 0.17), (arm, 0, top - 0.02), 0.06, 0.06, turn)
box("counterweight", (-0.66, -0.34), (-0.2, 0.2), (top - 0.3, top + 0.02), tin("mustard"), turn, 0.03, metres=(0.8, 0.5))
tube("hook line", [(arm, 0, top - 0.1), (arm, 0, 1.45)], 0.016, WIRE, turn)
box("hook block", (arm - 0.08, arm + 0.08), (-0.06, 0.06), (1.28, 1.48), tin("mustard"), turn, 0.02, metres=(0.8, 0.5))
hook = [(arm + 0.09 * math.sin(a), 0, 1.17 + 0.09 * math.cos(a)) for a in [i / 10 * 4.6 for i in range(11)]]
tube("hook", hook, 0.024, STEEL, turn)

# ---------------------------------------------------------------- mill
new_part()
mill = TOWN["mill"]
m = Matrix.Translation(mill["at"]) @ Matrix.Rotation(math.radians(mill["faces"]), 4, "Z")
eighth = math.pi / 8
bottom, neck = circle(0.8, 8, -eighth), circle(0.53, 8, -eighth)
loft("mill tower", [lift(bottom, 0), lift(neck, 2.24)], tin("millSide"), m, smooth=None)
drum("mill gallery", 0.6, 0.6, 2.2, 2.26, tin("redTin"), m, n=32)
cap_plan = circle(0.57, 32)
cap_rings, steps = [], 8
for i in range(steps + 1):
    a = i / steps
    r = 0.57 * math.cos(a * math.pi / 2) ** 0.75 if i < steps else 0.03
    cap_rings.append(lift(circle(max(r, 0.03), 32), 2.26 + 0.72 * a))
loft("mill cap", cap_rings, tin("millCap"), m)
tube("mill finial", [(0, 0, 2.95), (0, 0, 3.1)], 0.045, BRASS, m)
hub = Matrix.Translation(mill["hub"]) @ Matrix.Rotation(math.radians(mill["faces"]), 4, "Z")
tube("mill axle", [(-0.6, 0, 0), (0.09, 0, 0)], 0.075, BRASS, hub, sides=16)
new_part()
for quarter in range(4):
    s = hub @ Matrix.Rotation(math.radians(NOW["mill"]["turned"] + 90 * quarter), 4, "X")
    box("sail", (-0.012, 0.012), (0.18, mill["sails"]), (0.0, 0.42), tin("sail"), s @ Matrix.Translation((0.04, 0, 0)), 0)
    beam_at = s @ Matrix.Translation((0.0, 0, 0))
    box("sail arm", (-0.03, 0.03), (0, mill["sails"]), (-0.035, 0.035), tin("navy"), beam_at, 0.008, metres=(1.3, 0.6))
new_part()
chute = Matrix.Translation((-5.1, 2.42, 1.05)) @ Matrix.Rotation(math.radians(18), 4, "Y")
box("chute", (-0.2, 0.36), (-0.24, 0.24), (0, 0.03), tin("leafTop"), chute, 0.006)
for y in (-0.24, 0.22):
    box("chute side", (-0.2, 0.36), (y, y + 0.03), (0, 0.13), tin("navy"), chute, 0.006, metres=(1.3, 0.6))

# ---------------------------------------------------------------- signal
new_part()
signal = TOWN["signal"]
g = place(signal["at"], signal["faces"])
drum("signal foot", 0.24, 0.2, 0, 0.14, tin("navy"), g, n=28)
drum("signal post", 0.075, 0.065, 0.14, signal["height"] - 0.04, tin("post"), g, n=20)
dome("signal ball", circle(0.1, 20), signal["height"] - 0.04, 0.1, BRASS, g)
new_part()
swing = g @ Matrix.Translation((0, 0, signal["height"] - 0.35)) @ Matrix.Rotation(-math.radians(NOW["signal"]), 4, "Y")
reach = signal["arm"]
blade = [(-0.16, -0.12), (reach - 0.12, -0.17), (reach, 0), (reach - 0.12, 0.17), (-0.16, 0.12)]
for y, order in ((-0.1, 1), (0.1, -1)):
    ring = [(x, y, z) for x, z in blade][::order]
    uv = [((x + 0.16) / (reach + 0.16), z / 0.34 + 0.5) for x, z in blade][::order]
    mesh("signal arm", ring, [tuple(range(5))], [uv], tin("arm"), swing)
edge = [[(x, y, z) for x, z in blade] for y in (-0.1, 0.1)]
loft("signal arm edge", edge[::-1], tin("redTin"), swing, smooth=None)
tube("signal pin", [(0, -0.13, 0), (0, 0.13, 0)], 0.07, BRASS, swing, sides=16)


# ---------------------------------------------------------------- buildings
def walls(name, l, w, eave, at):
    ring = [(l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2), (-l / 2, -w / 2)]
    loft(name, [lift(ring, 0), lift(ring, eave)], tin(name), at, smooth=None)


def gabled(name, spec, eave, over):
    new_part()
    l, w, h = spec["size"]
    at = place(spec["at"], spec["faces"])
    walls(name, l, w, eave, at)
    ridge = h + (0.17 if name != "bakery" else 0.1)
    for y, order in ((-w / 2, 1), (w / 2, -1)):
        tri = [(-l / 2, y, eave), (l / 2, y, eave), (0, y, ridge)][::order]
        mesh(name + " gable", tri, [(0, 1, 2)], [[(0, 0), (1, 0), (0.5, 1)][::order]], tin(name + "Gable"), at)
    slope = math.hypot(l / 2, ridge - eave) + over
    tilt = math.atan2(ridge - eave, l / 2)
    for side in (1, -1):
        down = at @ Matrix.Translation((0, 0, ridge + 0.02)) @ Matrix.Rotation(0 if side == 1 else math.pi, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y")
        y = w / 2 + 0.1
        q = [(slope, -y, 0.0), (slope, y, 0.0), (0, y, 0.0), (0, -y, 0.0)]
        sheet = mesh(name + " roof", q, [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]], tin(name + "Roof", 0.7, 0.08), down)
        thick = sheet.modifiers.new("tin", "SOLIDIFY")
        thick.thickness = 0.035
    tube(name + " ridge", [(0, -w / 2 - 0.11, ridge + 0.03), (0, w / 2 + 0.11, ridge + 0.03)], 0.035, RIM, at)
    return at


spots = {s["id"]: s for s in TOWN["buildings"]}
gabled("bakery", spots["bakery"], 0.93, 0.15)
at = place(spots["bakery"]["at"])
box("chimney", (-0.38, -0.18), (0.4, 0.6), (0.9, 1.62), tin("plinth", 0.7, 0), at, metres=(3.6, 0.26))
gabled("station", spots["station"], 0.58, 0.09)
gabled("boatHouse", spots["boat house"], 0.5, 0.1)
new_part()
hotel = spots["beach hotel"]
at = place(hotel["at"], hotel["faces"])
walls("hotel", 1.1, 1.2, 0.8, at)
rings = [lift([(p[0] * l, p[1] * w) for p in ((0.5, -0.5), (0.5, 0.5), (-0.5, 0.5), (-0.5, -0.5))], z) for l, w, z in ((1.26, 1.36, 0.8), (1.02, 1.12, 1.08), (0.5, 0.6, 1.18))]
verts = [p for r in rings for p in r]
faces = [(r * 4 + i, r * 4 + (i + 1) % 4, r * 4 + 4 + (i + 1) % 4, r * 4 + 4 + i) for r in range(2) for i in range(4)] + [(8, 9, 10, 11), (3, 2, 1, 0)]
mesh("hotel roof", verts, faces, [[(verts[i][0] / 1.4 + 0.5, verts[i][1] / 1.4 + 0.5) for i in q] for q in faces], tin("hotelRoof"), at)
tube("hotel gutter", rings[0], 0.03, RIM, at, True)
new_part()
at = place(spots["harbour light"]["at"])
drum("light foot", 0.29, 0.27, 0, 0.1, tin("plinth", 0.7, 0), at)
drum("light tower", 0.24, 0.17, 0.1, 0.98, tin("lightSide"), at, INK, 32)
drum("light gallery", 0.24, 0.24, 0.98, 1.03, tin("blueTin"), at)
drum("light lamp", 0.12, 0.12, 1.03, 1.22, GLOW, at, n=20)
dome("light cap", circle(0.17, 24), 1.22, 0.13, tin("blueTin"), at)


# ---------------------------------------------------------------- cards: trees and parasols
def tree(x, y, high, sheet, turn=20):
    new_part()
    at = place((x, y, 0), turn)
    r = high * 0.36
    tube("trunk", [(0, 0, 0), (0, 0, high * 0.6)], 0.035, BARK, at)
    dome("tree foot", circle(0.13, 16), 0, 0.03, tin("green"), at)
    for quarter in (0, 90):
        card = []
        for i in range(40):
            a = i / 40 * math.tau
            k = 1 + 0.045 * math.sin(6 * a + quarter + x)
            card.append((r * k * math.cos(a), 0, high * 0.62 + r * 1.12 * k * math.sin(a)))
        uv = [(p[0] / (2.3 * r) + 0.5, (p[2] - high * 0.62) / (2.6 * r) + 0.5) for p in card]
        thing = mesh("tree", card, [tuple(range(40))], [uv], paper(sheet), at @ Matrix.Rotation(math.radians(quarter), 4, "Z"))
        thick = thing.modifiers.new("card", "SOLIDIFY")
        thick.thickness, thick.offset = 0.03, 0


for x, y, high, sheet, turn in (
    (-6.0, -2.75, 1.15, "treeA", 25),
    (-5.35, -3.05, 0.85, "treeB", 50),
    (-2.75, -1.95, 0.8, "treeA", 30),
    (-2.15, -1.7, 0.62, "treeC", 60),
    (2.85, 1.0, 0.85, "treeC", 40),
):
    tree(x, y, high, sheet, turn)
for x, y in ((2.95, -2.25), (3.0, -3.05)):
    new_part()
    at = place((x, y, 0), 14)
    tube("parasol pole", [(0, 0, 0), (0, 0, 0.55)], 0.018, STEEL, at)
    dome("parasol", circle(0.36, 20), 0.42, 0.14, tin("parasol", 0.8, 0), at, 3)

# ---------------------------------------------------------------- camera
view = TOWN["views"][VIEW]
eye, target = Vector(view["at"]), Vector(view["lookAt"])
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.location = eye
camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
camera.data.sensor_fit = "VERTICAL"
camera.data.angle = math.radians(view["fov"])
camera.data.clip_end = 300
scene.camera = camera


def on_page(px, py, z=-0.9):
    wide_px, high_px = view["screen"]
    k = math.tan(math.radians(view["fov"]) / 2) * 2 / high_px
    ray = camera.rotation_euler.to_matrix() @ Vector(((px - wide_px / 2) * k, (high_px / 2 - py) * k, -1))
    return eye + ray * ((z - eye.z) / ray.z)


# ---------------------------------------------------------------- the amber dial, with the one screw as its hub
px, py, r = {"phone": (232, 744, 2.0), "desktop": (1150, 672, 1.2)}[VIEW]
centre = on_page(px, py)
away = (target - eye).normalized()
up = math.degrees(math.atan2(away.y, away.x)) - 90
d = Matrix.Translation(centre) @ Matrix.Rotation(math.radians(up), 4, "Z") @ Matrix.Scale(r / 2, 4)
new_part()
drum("dial drum", 2.0, 2.0, 0, 0.34, tin("navy"), d, INK, 72)
lid("dial face", lift(circle(1.98, 72), 0.345), tin("dial", 0.3, 0.6), d, (-2, 2, -2, 2))
tube("dial rim", lift(circle(1.99, 72), 0.34), 0.07, RIM, d, True)
for i in range(60):
    a = i / 60 * math.tau
    tube("dial grip", [(2.02 * math.cos(a), 2.02 * math.sin(a), 0.04), (2.02 * math.cos(a), 2.02 * math.sin(a), 0.28)], 0.04, RIM, d)
new_part()
now = d @ Matrix.Rotation(math.pi / 2 - 9.2 / 20 * math.tau, 4, "Z")
hand = [(0.3, -0.1), (1.5, -0.04), (1.5, -0.11), (1.83, 0), (1.5, 0.11), (1.5, 0.04), (0.3, 0.1)]
loft("hand", [lift(hand, 0.38), lift(hand, 0.44)], INK, now, smooth=None)
lid("hand top", lift(hand, 0.44), INK, now)
new_part()
drum("hub", 0.36, 0.33, 0.34, 0.5, tin("navy"), d, INK, 40)
dome("hub cap", circle(0.24, 32), 0.5, 0.12, BRASS, d)

# The one screw lies on the page, head towards the player, tip towards the town.
new_part()
px, py, lean, k = {"phone": (66, 782, -20, 1.0), "desktop": (1150, 512, 24, 0.8)}[VIEW]
long = 1.75
s = Matrix.Translation(on_page(px, py)) @ Matrix.Rotation(math.radians(up + 90 + lean), 4, "Z") @ Matrix.Scale(k, 4)
s = s @ Matrix.Translation((0, 0, 0.45)) @ Matrix.Rotation(math.asin(0.26 / long), 4, "Y")


def ring_x(x, r, count=40):
    return [(x, r * math.cos(i / count * math.tau), r * math.sin(i / count * math.tau)) for i in range(count)]


head = [(-0.3, 0.02), (-0.29, 0.16), (-0.25, 0.29), (-0.17, 0.39), (-0.07, 0.44), (0.0, 0.44), (0.02, 0.4), (0.03, 0.17)]
top_of = loft("screw head", [ring_x(x, r) for x, r in head], BRASS, s)
shank = [(0.0, 0.17), (long - 0.42, 0.165), (long - 0.2, 0.1), (long, 0.01)]
loft("screw shank", [ring_x(x, r, 28) for x, r in shank], BRASS, s)
turns, thread = 9, []
for i in range(turns * 24 + 1):
    t = i / (turns * 24)
    x = 0.3 + (long - 0.36) * t
    r = 0.19 * min(1, max(0.12, (long - x) / 0.42))
    thread.append((x, r * math.cos(t * turns * math.tau), r * math.sin(t * turns * math.tau)))
tube("screw thread", thread, 0.042, BRASS, s)
cut = box("slot", (-0.6, -0.13), (-0.6, 0.6), (-0.06, 0.06), INK, s @ Matrix.Rotation(1.15, 4, "X"), 0)
top_of.data.materials.append(INK)
part_off = top_of.modifiers.new("slot", "BOOLEAN")
part_off.operation, part_off.object, part_off.solver = "DIFFERENCE", cut, "EXACT"
cut.hide_render = True

# ---------------------------------------------------------------- light: a hard late-morning sun and a blue room of sky
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 4.6, math.radians(0.7)
sun.data.color = (1.0, 0.93, 0.8)
sun.rotation_euler = Vector((-0.15, -0.74, 0.78)).to_track_quat("Z", "Y").to_euler()
sun.lightgroup = "sun"
scene.collection.objects.link(sun)
window = bpy.data.objects.new("window", bpy.data.lights.new("window", "AREA"))
window.data.size, window.data.energy, window.data.color = 14, 1500, (0.95, 0.97, 1.0)
window.location = Vector((-0.62, 0.42, 0.66)) * 26
window.rotation_euler = window.location.to_track_quat("Z", "Y").to_euler()
window.lightgroup = "sky"
window.visible_diffuse = False
scene.collection.objects.link(window)
scene.world = bpy.data.worlds.new("sky")
scene.world.use_nodes = True
tree_ = scene.world.node_tree
back = tree_.nodes["Background"]
ramp, sep, coord = (tree_.nodes.new(k) for k in ("ShaderNodeValToRGB", "ShaderNodeSeparateXYZ", "ShaderNodeTexCoord"))
tree_.links.new(coord.outputs["Generated"], sep.inputs[0])
tree_.links.new(sep.outputs["Z"], ramp.inputs[0])
tree_.links.new(ramp.outputs[0], back.inputs[0])
ramp.color_ramp.elements[0].color = (0.75, 0.66, 0.6, 1)
ramp.color_ramp.elements[1].color = (0.42, 0.55, 0.95, 1)
for spot, colour in ((0.18, (0.95, 0.9, 0.85, 1)), (0.5, (0.6, 0.7, 1.0, 1))):
    ramp.color_ramp.elements.new(spot).color = colour
back.inputs[1].default_value = 1.0
scene.world.lightgroup = "sky"

# ---------------------------------------------------------------- render, light by light
layer = bpy.context.view_layer
for name in ("sun", "sky"):
    layer.lightgroups.add(name=name)
layer.use_pass_diffuse_color = True
layer.use_pass_object_index = True
layer.use_pass_normal = True
layer.use_pass_position = True
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
scene.cycles.device = "GPU"
scene.cycles.samples = int(SAMPLES)
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = 5
scene.cycles.sample_clamp_indirect = 3
scene.cycles.pixel_filter_type = "BOX"
scene.cycles.filter_width = 1.0
scene.render.resolution_x, scene.render.resolution_y = view["screen"]
scene.render.resolution_percentage = int(float(SCALE) * 100)
scene.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
scene.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
scene.render.image_settings.color_depth = "16"
scene.render.filepath = str(HERE / f"work/{VIEW}.exr")
bpy.ops.render.render(write_still=True)
print("triangles", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons))
