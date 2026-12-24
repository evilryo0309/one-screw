"""Plain solids and flat paint. A surface has one of four colours: seen from above or from the side, in the sun or not."""
import math

import bpy
from mathutils import Matrix, Vector

SUN = Vector((0, 0, 1))
_paints = {}


def set_sun(towards):
    global SUN
    SUN = Vector(towards).normalized()


def _linear(hex_colour):
    channel = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (*(channel(int(hex_colour[i : i + 2], 16) / 255) for i in (1, 3, 5)), 1)


def paint(name, top, top_shade, side, side_shade):
    """The whole lighting model. A page needs the same four colours, the sun's direction and one shadow test."""
    material = bpy.data.materials.new(name)
    tree = material.node_tree
    tree.nodes.clear()

    def node(kind, *inputs, **settings):
        made = tree.nodes.new(kind)
        for key, value in settings.items():
            setattr(made, key, value)
        for socket, value in zip(made.inputs, inputs):
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, socket)
            elif value is not None:
                socket.default_value = value
        return made

    def mix(factor, a, b):
        made = node("ShaderNodeMix", data_type="RGBA")
        for socket, value in ((made.inputs[0], factor), (made.inputs[6], a), (made.inputs[7], b)):
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, socket)
            else:
                socket.default_value = _linear(value)
        return made.outputs[2]

    shape = node("ShaderNodeNewGeometry")
    normal, position = shape.outputs["Normal"], shape.outputs["Position"]
    faces_sun = node("ShaderNodeVectorMath", normal, tuple(SUN), operation="DOT_PRODUCT").outputs["Value"]
    faces_sun = node("ShaderNodeMath", faces_sun, 0.001, operation="GREATER_THAN").outputs[0]
    lifted = node("ShaderNodeVectorMath", normal, operation="SCALE")
    lifted.inputs["Scale"].default_value = 0.004
    start = node("ShaderNodeVectorMath", position, lifted.outputs[0], operation="ADD").outputs[0]
    # the ray node takes a direction only from a link, and looks along the normal without one
    towards = node("ShaderNodeCombineXYZ", *SUN).outputs[0]
    ray = node("ShaderNodeRaycast", start, towards, 80.0)
    open_sky = node("ShaderNodeMath", 1.0, ray.outputs["Is Hit"], operation="SUBTRACT").outputs[0]
    lit = node("ShaderNodeMath", faces_sun, open_sky, operation="MULTIPLY").outputs[0]
    up = node("ShaderNodeSeparateXYZ", normal).outputs[2]
    is_top = node("ShaderNodeMath", up, 0.62, operation="GREATER_THAN").outputs[0]
    colour = mix(is_top, mix(lit, side_shade, side), mix(lit, top_shade, top))
    light = node("ShaderNodeEmission", colour)
    out = node("ShaderNodeOutputMaterial")
    tree.links.new(light.outputs[0], out.inputs[0])
    _paints[name] = material


def solid(verts, faces, colour, place=None):
    data = bpy.data.meshes.new(colour)
    data.from_pydata([tuple(v) for v in verts], [], faces)
    data.materials.append(_paints[colour])
    data.shade_smooth()
    data.set_sharp_from_angle(angle=math.radians(20))
    thing = bpy.data.objects.new(colour, data)
    if place is not None:
        thing.matrix_world = place
    bpy.context.scene.collection.objects.link(thing)
    return thing


def prism(outline, low, high, colour, place=None):
    """An outline, counter-clockwise from above, pulled up from low to high."""
    n = len(outline)
    verts = [(x, y, low) for x, y in outline] + [(x, y, high) for x, y in outline]
    sides = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return solid(verts, [tuple(range(n))[::-1], tuple(range(n, 2 * n)), *sides], colour, place)


def block(x, y, z, colour, place=None):
    return prism([(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], z[0], z[1], colour, place)


def arc(cx, cy, r, start, end, steps=48):
    turn = [math.radians(start + (end - start) * i / steps) for i in range(steps + 1)]
    return [(cx + math.cos(a) * r, cy + math.sin(a) * r) for a in turn]


def drum(cx, cy, r, low, high, colour, place=None, top=None, steps=96):
    top = r if top is None else top
    ring = lambda radius, z: [(x, y, z) for x, y in arc(cx, cy, radius, 0, 360 - 360 / steps, steps - 1)]
    if top == 0:
        verts = ring(r, low) + [(cx, cy, high)]
        sides = [(i, (i + 1) % steps, steps) for i in range(steps)]
        return solid(verts, [tuple(range(steps))[::-1], *sides], colour, place)
    verts = ring(r, low) + ring(top, high)
    sides = [(i, (i + 1) % steps, steps + (i + 1) % steps, steps + i) for i in range(steps)]
    return solid(verts, [tuple(range(steps))[::-1], tuple(range(steps, 2 * steps)), *sides], colour, place)


def ball(at, r, colour, place=None, low=-90, squash=1.0, steps=96):
    rows = [math.radians(low + (90 - low) * i / 32) for i in range(33)]
    verts = [
        (at[0] + math.cos(row) * math.cos(a) * r, at[1] + math.cos(row) * math.sin(a) * r, at[2] + math.sin(row) * r * squash)
        for row in rows
        for a in (2 * math.pi * i / steps for i in range(steps))
    ]
    faces = [
        (j * steps + i, j * steps + (i + 1) % steps, (j + 1) * steps + (i + 1) % steps, (j + 1) * steps + i)
        for j in range(32)
        for i in range(steps)
    ]
    return solid(verts, faces, colour, place)


def ring(cx, cy, r, hole, low, high, colour, place=None, start=0.0, end=360.0, steps=96):
    outer, inner = arc(cx, cy, r, start, end, steps), arc(cx, cy, hole, start, end, steps)
    n = steps + 1
    verts = [(x, y, z) for z in (low, high) for line in (outer, inner) for x, y in line]
    faces = []
    for i in range(steps):
        o, p = i, n + i
        faces += [
            (o, o + 1, 2 * n + o + 1, 2 * n + o),
            (p + 1, p, 2 * n + p, 2 * n + p + 1),
            (2 * n + o, 2 * n + o + 1, 2 * n + p + 1, 2 * n + p),
            (o + 1, o, p, p + 1),
        ]
    if end - start < 360:
        faces += [(0, 2 * n, 3 * n, n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
    return solid(verts, faces, colour, place)


def _beside(points, i, offset):
    a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
    along = (Vector(b[:2]) - Vector(a[:2])).normalized()
    return points[i][0] - along.y * offset, points[i][1] + along.x * offset


def ribbon(points, offset, width, low, high, colour):
    """A wall or a strip along a path."""
    right = [_beside(points, i, offset - width / 2) for i in range(len(points))]
    left = [_beside(points, i, offset + width / 2) for i in range(len(points))]
    n = len(points)
    verts = [(x, y, z) for z in (low, high) for line in (right, left) for x, y in line]
    faces = [(0, 2 * n, 3 * n, n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
    for i in range(n - 1):
        r, l, up = i, n + i, 2 * n
        faces += [(r, r + 1, up + r + 1, up + r), (l + 1, l, up + l, up + l + 1), (up + r, up + r + 1, up + l + 1, up + l)]
    return solid(verts, faces, colour)


def stairs(x, y, high, count, colour, to, foot, step=0.25):
    """Steps as deep as they are high. The first tread lies one step below high. `to` is the way down: +x, -x, +y or -y."""
    for i in range(count):
        top = high - step * (i + 1)
        near = step * i
        if to == "+x":
            block((x[0] + near, x[0] + near + step), y, (foot, top), colour)
        elif to == "-x":
            block((x[1] - near - step, x[1] - near), y, (foot, top), colour)
        elif to == "-y":
            block(x, (y[1] - near - step, y[1] - near), (foot, top), colour)
        else:
            block(x, (y[0] + near, y[0] + near + step), (foot, top), colour)


def standing(at, faces=0.0, lift=0.0, roll=0.0):
    """The same turns that town/boxes.ts gives a box: roll, then lift, then the way it faces."""
    turn = Matrix.Rotation(math.radians(faces), 4, "Z") @ Matrix.Rotation(-math.radians(lift), 4, "Y")
    return Matrix.Translation(Vector(at)) @ turn @ Matrix.Rotation(math.radians(roll), 4, "X")


def upright(at, faces):
    """A flat shape drawn in x and z on a wall that faces a way, with its thickness pointing out of the wall."""
    turn = Matrix.Rotation(math.radians(faces + 90), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
    return Matrix.Translation(Vector(at)) @ turn
