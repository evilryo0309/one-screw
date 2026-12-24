"""What stands around the town: hills, the painted cloth behind them, cotton clouds on threads, light, dial and screw.

Test Exclusion: a throwaway sketch in Blender. Its proof is the picture it makes.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

import kit
import town
from kit import Piece, amber, ball, blend, brass, clay, curve, felt, fibres, fuzz, grid, join, lin, noise, rbox, round_turned, smooth, thing, tube, turn, yarn
from town import CREAM, PLUM, cotton, hill, pompom, sew

EXPOSURE = 0.10
HAND = 12.72
TILT = 24

HILLS = [
    # place, size, colour
    ((-9.4, 3.8, -1.0), (2.3, 2.2, 2.3), "#a8d6a4"),
    ((-9.9, -0.9, -1.2), (2.3, 2.6, 2.1), "#f0a9a6"),
    ((-9.4, -5.4, -1.2), (2.4, 2.4, 2.2), "#c0abe0"),
    ((-12.6, 1.8, -1.2), (2.4, 3.0, 3.9), "#aeb2e6"),
    ((-12.8, -3.6, -1.2), (2.4, 2.7, 3.5), "#fbc198"),
    ((-13.2, 6.0, -1.2), (2.4, 2.4, 3.4), "#f0a9a6"),
    ((-7.2, 6.9, -0.9), (2.4, 1.9, 2.3), "#f0a9a6"),
    ((-3.6, 6.9, -0.9), (2.3, 1.7, 1.7), "#a8d6a4"),
    ((0.0, 7.6, -0.9), (2.2, 1.6, 2.2), "#fbc198"),
    ((-2.6, 9.7, -0.8), (2.7, 1.7, 3.1), "#c0abe0"),
    ((-6.0, 10.2, -0.8), (2.8, 1.8, 3.7), "#aeb2e6"),
    ((-10.2, 9.0, -0.8), (2.4, 1.8, 3.2), "#fbc198"),
    ((3.0, 10.6, -0.8), (3.0, 1.5, 3.0), "#aeb2e6"),
    ((5.9, 7.0, -0.9), (2.0, 1.6, 1.8), "#f0a9a6"),
    ((8.2, 9.4, -0.8), (2.9, 1.8, 3.1), "#c0abe0"),
    ((10.6, 6.6, -1.0), (2.2, 1.7, 1.9), "#a8d6a4"),
    ((12.4, 8.0, -0.8), (2.6, 2.2, 3.2), "#fbc198"),
    # far ones, paler, where the land meets the cloth
    ((-8.6, 12.0, -0.4), (2.6, 0.9, 3.4), "#e6c4dc"),
    ((-3.9, 12.1, -0.4), (2.9, 0.8, 2.9), "#f6cdc6"),
    ((0.6, 12.1, -0.4), (2.6, 0.8, 2.7), "#dcc6e6"),
    ((5.6, 12.0, -0.4), (2.9, 0.8, 3.0), "#f6cdc6"),
    ((10.9, 11.6, -0.4), (2.9, 0.9, 3.1), "#dcc6e6"),
    ((-15.1, -1.0, -0.4), (0.8, 2.6, 3.0), "#f6cdc6"),
    ((-15.1, 3.9, -0.4), (0.8, 2.6, 3.1), "#e6c4dc"),
    ((-15.0, -5.8, -0.4), (0.9, 2.5, 3.0), "#e6c4dc"),
]


def light(name, at, target, size, power, colour):
    data = bpy.data.lights.new(name, "AREA")
    data.shape, data.size, data.energy, data.color = "DISK", size, power, tuple(lin(colour))
    ob = bpy.data.objects.new(name, data)
    ob.location = at
    ob.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def lights():
    # the low sun behind the set makes every wool edge glow, the studio lamp shows the faces to both cameras
    light("sun", (-14, 9, 11.5), (-0.5, 0, 0), 2.6, 10500, "#ffbf80")
    light("lamp", (10, -13, 14), (0, 0, 0), 4.0, 2300, "#ffe6cc")
    world = bpy.data.worlds.new("room")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*lin("#cfc0f0"), 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.27
    bpy.context.scene.world = world


def backdrop():
    """One long cloth, bent around the back corner, with the evening painted on it."""
    line = curve([(17, 12.6, 0), (6, 12.8, 0), (-6, 12.8, 0), (-13.5, 11.2, 0), (-16, 5, 0), (-16, -4, 0), (-15.5, -12, 0)], 0.25)
    zs = np.linspace(-2, 13, 70)
    v = np.concatenate([line + [0, 0, z] for z in zs])
    v += np.stack([0 * v[:, 0], 0.12 * noise(v * [1, 1, 0.15], 0.5, 3), 0 * v[:, 0]], 1)
    k = v[:, 2] + 0.7 * noise(v, 0.25, 5)
    c = blend(lin("#ffd9a0"), lin("#fbb298"), smooth(0.2, 2.6, k))
    c = blend(c, lin("#dd9cc0"), smooth(2.2, 5.4, k))
    c = blend(c, lin("#9f95cf"), smooth(5.0, 9.0, k))
    n = kit.Nodes("backdrop")
    col = n.attr("col").outputs["Color"]
    n.set(n.shader, "Base Color", col)
    n.set(n.shader, "Roughness", 1.0)
    n.set(n.shader, "Specular IOR Level", 0.0)
    n.set(n.shader, "Emission Color", col)
    n.set(n.shader, "Emission Strength", 0.62)
    n.set(n.shader, "Normal", n.bump(n.noise(26, 3), 0.03))
    ob = thing("backdrop", v, grid(len(line), len(zs)), n.mat, col=c)
    ob.visible_shadow = False


def cloud(at, size, seed):
    at = np.asarray(at, float)
    g = np.random.default_rng(seed)
    for i, (dx, dz, r) in enumerate(((0, 0, 0.62), (-0.72, -0.10, 0.44), (0.70, -0.08, 0.48), (0.32, 0.26, 0.42), (-0.36, 0.22, 0.38), (1.18, -0.2, 0.27), (-1.15, -0.2, 0.25))):
        cotton(at + np.array([dx, g.normal(0, 0.12), dz]) * size, r * size, "#fffaf4", seed * 10 + i, 0.78, 0.5)
    p = Piece("cloud", at)
    for dx in (-0.5, 0.55):
        p.string([(dx * size, 0, 0.3 * size), (dx * size * 1.02, 0, 9)], 0.012, yarn(40), col=lin(CREAM), soft=False, sides=5, name="thread")


def sun(at, r, towards):
    """A flat felt sun sewn on the cloth."""
    yaw = math.degrees(math.atan2(towards[1] - at[1], towards[0] - at[0]))
    p = Piece("sun", at, yaw)
    v, q = round_turned([(0, 0), (r, 0), (r, 0.12), (0, 0.16)], 0.05, 80, 0.08)
    n = kit.Nodes("sun")
    n.set(n.shader, "Base Color", kit.rgba("#ffcf74"))
    n.set(n.shader, "Emission Color", kit.rgba("#ffa23c"))
    n.set(n.shader, "Emission Strength", 0.95)
    n.set(n.shader, "Normal", n.bump(n.noise(18, 4), 0.05))
    p.put((v, q), n.mat, lift=-90, name="disc").visible_shadow = False
    # its rays are single stitches
    parts = []
    for k in range(20):
        a = k * 2 * math.pi / 20
        e = np.array([0, math.cos(a), math.sin(a)])
        r0, r1 = r * 1.14, r * (1.42 if k % 2 else 1.30)
        parts.append(tube(curve([e * r0 + [0.02, 0, 0], e * (r0 + r1) / 2 + [0.07, 0, 0], e * r1 + [0.02, 0, 0]], 0.05), 0.042, 7))
    s = join(parts)
    p.put(s, yarn(20), col=lin("#ffdf9e"), name="rays").visible_shadow = False


NUMBERS = {
    "0": [[(0.30 * math.cos(a), 0.5 * math.sin(a)) for a in np.linspace(0.3, 2 * math.pi + 0.2, 16)]],
    "1": [[(-0.16, 0.28), (0.04, 0.5), (0.05, 0.0), (0.05, -0.5)]],
    "5": [[(0.26, 0.48), (-0.2, 0.47), (-0.24, 0.08), (0.05, 0.14), (0.28, -0.14), (0.12, -0.46), (-0.24, -0.42)]],
}


def dial(at, r, faces):
    """Amber in a brass ring on a felt cloth. The seconds are stitches, the numbers are thread."""
    d = Piece("dial", at, faces)
    flat, front, up = d.out, -1.5 * r, math.radians(TILT)

    def tipped(v):
        y, z = v[:, 1] - front, v[:, 2]
        return flat(np.stack([v[:, 0], front + y * math.cos(up) - z * math.sin(up), y * math.sin(up) + z * math.cos(up)], 1))

    # it leans on a small pillow, so its face looks at the player
    pillow, pq = ball((1.25 * r, 0.62 * r, 0.52 * r), 22)
    place = flat(pillow + [0, 0.98 * r, 0.40 * r])
    thing("pillow", place, pq, felt(), col=lin("#c0abe0"))
    fuzz("pillow fuzz", place, pq, lin("#c0abe0"), per_area=1500, length=0.055, lie=0.82, radius=0.0030, tint=0.03, seed=89)
    d.out = tipped
    # the cloth under it, its edge cut in waves
    n, rows = 240, []
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    wave = 1 + 0.030 * np.abs(np.sin(a * 10)) ** 0.7
    for k, z in ((0.0, 0.05), (0.4, 0.055), (0.8, 0.055), (0.95, 0.055), (0.99, 0.035), (1.0, -0.03)):
        rows.append(np.stack([np.cos(a) * r * 1.50 * k * wave, np.sin(a) * r * 1.50 * k * wave, np.full(n, z)], 1))
    v = np.concatenate(rows)
    q = grid(n, len(rows), wrap_u=True)
    c = lin("#f6e6cf") * (1 + 0.08 * noise(v + 3, 6, 3))[:, None]
    d.put((v, q), felt(), col=c, name="cloth")
    fuzz("dial cloth fuzz", d.out(v), q, c, per_area=1500, length=0.055, lie=0.82, radius=0.0032, seed=88)
    parts, cols = [], []
    for k in range(20):
        t = math.pi / 2 - k * 2 * math.pi / 20
        big = k % 5 == 0
        r0, r1 = (1.10, 1.17) if big else (1.12, 1.23)
        e = np.array([math.cos(t), math.sin(t), 0])
        if big:
            text = str(k)
            for i, ch in enumerate(text):
                for line in NUMBERS[ch]:
                    pts = np.array([(x * 0.27 + (i - (len(text) - 1) / 2) * 0.21, y * 0.27, 0.075) for x, y in line]) * [r, r, 1] + e * r * 1.32
                    s = tube(curve(pts, 0.03), 0.030 * r, 8)
                    parts.append(s)
                    cols.append(np.broadcast_to(lin(PLUM), s[0].shape))
            continue
        s = tube(curve([e * r * r0 + [0, 0, 0.06], e * r * (r0 + r1) / 2 + [0, 0, 0.085], e * r * r1 + [0, 0, 0.06]], 0.03), 0.026 * r, 7)
        parts.append(s)
        cols.append(np.broadcast_to(lin("#c98f96"), s[0].shape))
    s = join(parts)
    d.put(s, yarn(), col=np.concatenate(cols), name="seconds")
    d.put(round_turned([(x * r, z) for x, z in ((0.93, 0.05), (1.03, 0.05), (1.04, 0.20), (0.985, 0.25), (0.935, 0.20), (0.93, 0.05))], 0.04, 96, 0.04), brass(), name="rim")
    body = [(x * r, z) for x, z in ((0, 0.05), (0.945, 0.05), (0.945, 0.16), (0.70, 0.235), (0.35, 0.265), (0, 0.272))]
    d.put(round_turned(body, 0.05, 96, 0.05), amber(), name="amber")
    # the run so far, a string pressed in the amber
    top = lambda x: float(np.interp(x, [0, 0.35, 0.70, 0.92], [0.272, 0.265, 0.235, 0.16]))
    t = math.pi / 2 - HAND / 20 * 2 * math.pi
    a = np.linspace(math.pi / 2, t, 80)
    d.string(np.stack([np.cos(a) * r * 0.76, np.sin(a) * r * 0.76, np.full(80, top(0.76))], 1), 0.040 * r, clay("#fff3d6", 0.4, 0), soft=False, name="so far")
    e, s = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
    hand = [(*(e * r * x), top(abs(x)) + 0.075) for x in (-0.20, 0.0, 0.35, 0.72)]
    line = curve(hand, 0.04)
    d.put(tube(line, np.linspace(0.075, 0.050, len(line)) * r, 14)[:2], clay("#fff3d6", 0.35, 0), name="hand")
    d.put(ball((0.17 * r, 0.17 * r, 0.12 * r), 18), brass(), at=(*(e * r * 0.76), top(0.76) + 0.09), name="grip")
    d.put(round_turned([(0, 0.26), (0.13 * r, 0.26), (0.13 * r, 0.40), (0, 0.42)], 0.03, 32), brass(), name="pin")


def screw(at, size, faces, lift=8):
    """The one screw, stuck in a small pin cushion."""
    p = Piece("pin cushion", at, faces)
    v, q = ball((0.62, 0.62, 0.40), 34)
    a = np.arctan2(v[:, 1], v[:, 0])
    rim = np.hypot(v[:, 0], v[:, 1])
    v = v * (1 - 0.085 * np.abs(np.cos(a * 3)) ** 10 * smooth(0.05, 0.3, rim))[:, None]
    v[:, 2] -= 0.12 * smooth(0.28, 0.0, rim) * (v[:, 2] > 0)
    v = v * size + [0, 0, 0.36 * size]
    base = lin("#ee93a0")
    c = blend(base * 0.88, base * 1.12, smooth(-0.4, 0.5, noise(v, 3, 9)))
    p.put((v, q), felt(), col=c, name="body")
    fuzz("cushion fuzz", p.out(v), q, c, per_area=1700, length=0.06, lie=0.8, radius=0.0034, seed=91)
    for k in range(6):
        t = math.pi / 6 + k * math.pi / 3 + math.pi / 6 * 0 + math.pi / 2 * 0
        t = k * math.pi / 3
        e = np.array([math.cos(t), math.sin(t)])
        pts = [(e[0] * x * size, e[1] * x * size, z * size) for x, z in ((0.06, 0.63), (0.30, 0.735), (0.50, 0.60), (0.585, 0.38), (0.50, 0.14))]
        p.string(pts, 0.026 * size, yarn(), col=lin(CREAM), name="seam")
    s = Piece("screw", p.out(np.array([[0, 0, 0.58 * size]]))[0], faces)
    k = size
    long = 0.78
    core = round_turned([(0, -0.1), (0.075, -0.1), (0.085, long), (0, long)], 0.01, 24)
    s.put((core[0] * k, core[1]), brass(), lift=lift, name="shaft")
    a = np.linspace(0, 2 * math.pi * 6.5, 240)
    helix = np.stack([np.cos(a) * 0.098, np.sin(a) * 0.098, -0.08 + a / a[-1] * (long - 0.10)], 1) * k
    v, q, _ = tube(helix, 0.027 * k, 7)
    s.put((v, q), brass(), lift=lift, name="thread")
    head, hq = round_turned([(0, 0), (0.12, 0), (0.29, 0.10), (0.29, 0.15), (0.16, 0.25), (0, 0.27)], 0.03, 64, 0.02)
    head = s.put(((head + [0, 0, long - 0.02]) * k, hq), brass(), lift=lift, name="head")
    slot, sq = rbox((0.80, 0.085, 0.30), 0.004, 0.05)
    cut = s.put(((slot + [0, 0, long + 0.27]) * k, sq), brass(), lift=lift, name="slot")
    cut.hide_render = True
    sawn = head.modifiers.new("slot", "BOOLEAN")
    sawn.object, sawn.operation, sawn.solver = cut, "DIFFERENCE", "EXACT"


def seen_at(camera, view, px, py, z):
    """The place at height z under one screen pixel, and how many pixels one metre has there."""
    w, h = view["screen"]
    t = math.tan(math.radians(view["fov"]) / 2)
    ray = camera.matrix_world.to_3x3() @ Vector(((px / w * 2 - 1) * t * w / h, (1 - py / h * 2) * t, -1))
    eye = camera.matrix_world.translation
    p = eye + ray * ((z - eye.z) / ray.z)
    return np.array(p), h / 2 / t / ((z - eye.z) / ray.z)


FIRS = {
    "desktop": [(-4.9, 4.9, 0.95), (-4.35, 5.35, 0.7), (-9.0, 6.2, 1.0), (-8.4, 5.7, 0.7), (6.0, 5.3, 1.0), (6.6, 5.6, 0.72), (10.35, 5.0, 0.95), (4.5, 8.4, 0.9), (5.0, 8.7, 0.7)],
    "phone": [(-7.9, -3.0, 0.85), (-8.2, -3.5, 0.6), (-8.1, 1.15, 0.75), (-8.4, 1.55, 0.55), (-10.8, 0.5, 0.9), (-10.9, -4.2, 0.8), (-8.2, 4.4, 0.7)],
}
FLOCK = {
    "desktop": [(0.1, 7.3, 0.95, 215), (-7.3, 6.7, 0.9, 330), (7.2, 4.15, 0.95, 235), (6.6, 4.3, 0.75, 290), (-7.0, 5.0, 0.75, 300)],
    "phone": [(-8.1, 0.85, 0.72, 10), (-8.25, 0.25, 0.6, -30), (-9.9, -1.7, 0.7, 20)],
}


def land_at(x, y):
    """The top of the land there, hills included. The fibres do not count."""
    hit, at, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), (x, y, 7.0), (0, 0, -1))
    return at.z if hit else town.WALL_LOW


def stage(name, view, camera):
    lights()
    backdrop()
    for i, (at, size, colour) in enumerate(HILLS):
        hill(at, size, colour, 40 + i * 3)
    bpy.context.view_layer.update()
    greens = ("#7fae8c", "#8fb87a", "#6f9f9a")
    for i, (x, y, high) in enumerate(FIRS[name]):
        town.fir((x, y, land_at(x, y) - 0.03), high, greens[i % 3], 60 + i)
    for i, (x, y, size, way) in enumerate(FLOCK[name]):
        town.sheep((x, y, land_at(x, y) - 0.02), size, way, 80 + i)
    faces = math.degrees(camera.matrix_world.to_euler().z)
    g = lambda px, py, z: seen_at(camera, view, px, py, z)
    if name == "desktop":
        p, m = g(1138, 676, -0.90)
        dial(p, 76 / m, faces + 4)
        p, m = g(1172, 478, -0.90)
        screw(p, 50 / m / 0.62, faces + 40)
        x, z = town.river_middle(8.55)
        town.yarn_ball((float(x) - 0.1, 8.6, float(z) + 0.62), 0.92, "#8fd0d2")
        sun((-1.0, 12.4, 2.45), 1.25, camera.location)
        cloud((-7.4, 9.0, 4.2), 0.80, 1)
        cloud((4.2, 9.6, 3.9), 0.95, 2)
        cloud((9.0, 8.2, 4.0), 0.70, 3)
    else:
        p, m = g(150, 768, -0.90)
        dial(p, 55 / m, faces + 4)
        p, m = g(322, 752, -0.90)
        screw(p, 42 / m / 0.62, faces + 40)
        sun((-15.6, 0.5, 2.55), 1.1, camera.location)
        cloud((-11.4, -2.8, 3.95), 0.62, 1)
        cloud((-11.0, 3.2, 4.1), 0.55, 2)
