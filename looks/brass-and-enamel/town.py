"""The brass-and-enamel town, built from town/layout.json and one saved moment.

blender --background --factory-startup --python looks/brass-and-enamel/town.py -- <phone|desktop> <out.png> [scale] [samples]
"""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from kit import *  # noqa: E402,F403

args = sys.argv[sys.argv.index("--") + 1 :]
view_name, out = args[0], args[1]
scale = float(args[2]) if len(args) > 2 else 1
samples = int(args[3]) if len(args) > 3 else 96
crop = [float(v) for v in args[4].split(",")] if len(args) > 4 else None

town = json.loads((HERE.parent.parent / "town" / "layout.json").read_text("utf8"))
moment = json.loads((HERE / "moment.json").read_text("utf8"))
NOW = 9.0
CRASH = 12.72
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
random.seed(4)

LAND = enamel("celadon", (0.135, 0.245, 0.205))
STREET = enamel("ivory street", (0.52, 0.475, 0.385), wear=0.5)
CRUST = enamel("crust", (0.46, 0.165, 0.030), wear=0)
SAND = enamel("sand", (0.60, 0.47, 0.30), wear=0.4)
IVORY = enamel("ivory", (0.72, 0.665, 0.54))
GREEN = enamel("bottle green", (0.018, 0.088, 0.070), rough=0.34, coat=0.3, coat_rough=0.25)
RED = enamel("vermilion", (0.56, 0.036, 0.020))
NAVY = enamel("navy", (0.022, 0.050, 0.145))
INK = enamel("ink", (0.012, 0.020, 0.035), wear=0)
WHITE = enamel("white", (0.76, 0.735, 0.67), wear=0.2)
BRASS = brass(tarnish=0.6)
TURNED = brass("turned brass", tarnish=0.6, pattern="turned")
TURNED_BRIGHT = brass("turned bright brass", (0.87, 0.565, 0.265), 0.2, "turned", tarnish=0.4)
BRONZE = brass("bronze", (0.36, 0.215, 0.10), 0.34)
BRIGHT = brass("bright brass", (0.87, 0.565, 0.265), 0.18, tarnish=0.5)
FLOOR = guilloche("movement floor", (0.050, 0.075, 0.082), (0.022, 0.036, 0.042), "rays", (-0.7, -0.05), 0.10)
BRUSHED = brass("brushed brass", (0.70, 0.43, 0.185), 0.34, "brushed")
STEEL = brass("steel", (0.60, 0.60, 0.61), 0.2, tarnish=0.3)
BLUED = brass("blued steel", (0.040, 0.080, 0.34), 0.18, tarnish=0.0)
RUBY = plain("ruby", (0.36, 0.005, 0.022), 0.08, 0.0, 1.0)
HEDGE = enamel("hedge", (0.030, 0.105, 0.062), wear=0.6, rough=0.38)
GLASS = plain("glass", (0.018, 0.045, 0.055), 0.06, 0.0, 1.0)
LAMP = plain("lamp", (1.0, 0.50, 0.08), 0.2, 0, 1.0, 1.2)
WATER = guilloche("water", (0.030, 0.30, 0.40), (0.006, 0.10, 0.17), "waves")
CENTRE = (-0.7, -0.05)
AMBER = guilloche("amber", (1.0, 0.44, 0.04), (0.60, 0.17, 0.008), "rays", CENTRE, 0.30, (7.36, 8.72))
TIMBER = enamel("timber", (0.30, 0.14, 0.055), wear=0, rough=0.35)
BENCH = pool_of_light("bench", (0.40, 0.385, 0.35), (0.115, 0.125, 0.135), (1.0, -0.6), 8.0, 21.0)

tray, canal = town["tray"], town["canal"]
tracks = town["tracks"]


# ---------------------------------------------------------------- the movement and the amber dial

BASE = tray["z"][0]
SUN = Vector((0.72, 0.30, 0.62))
VIEW = town["views"][view_name]
UP = (Vector(VIEW["lookAt"][:2]) - Vector(VIEW["at"][:2])).normalized()


def ring_plate(name, r0, r1, z, mat, bevel=0.03):
    b = bevel
    return lathe(name, [(r0, z[0]), (r0, z[1] - b), (r0 + b * 0.4, z[1] - b * 0.3), (r0 + b, z[1]), (r1 - b, z[1]),
                        (r1 - b * 0.4, z[1] - b * 0.3), (r1, z[1] - b), (r1, z[0]), (r0, z[0])], mat, (*CENTRE, 0), 256)


def movement():
    drum("movement plate", 7.2, (BASE - 0.12, BASE), FLOOR, (*CENTRE, 0), 200)
    ring_plate("inner bezel", 7.12, 7.36, (BASE - 0.1, BASE + 0.16), BRIGHT, 0.05)
    ring_plate("dial", 7.36, 8.72, (BASE - 0.1, BASE + 0.07), AMBER, 0.02)
    ring_plate("outer bezel", 8.72, 8.86, (BASE - 0.1, BASE + 0.13), BRIGHT, 0.04)
    grip = [(CENTRE[0] + k * math.cos(a), CENTRE[1] + k * math.sin(a)) for i in range(2160) for a in [TAU * i / 2160] for k in [9.07 + 0.035 * abs(math.cos(a * 135))]]
    ring_plate("grip lid", 8.84, 9.03, (BASE - 0.1, BASE + 0.07), BRIGHT, 0.05)
    plate("grip", [grip, circle(*CENTRE, 8.84, 200)], (BASE - 0.36, BASE + 0.03), BRASS, 0.012)
    drum("case", 8.95, (BASE - 0.5, BASE - 0.34), BRUSHED, (*CENTRE, 0), 200, 0.05)

    top = BASE + 0.075
    for i in range(100):
        a = math.radians((i / 5 - NOW) * 18)
        whole = i % 5 == 0
        r0, r1 = (8.40, 8.70) if whole else (8.52, 8.70)
        w = 0.036 if whole else 0.020
        bar = box("mark", (r0, r1), mid(w * 2), (top - 0.02, top + 0.02), INK, 0.006)
        bar.location = (*CENTRE, 0)
        bar.rotation_euler.z = a
    for t in range(20):
        a = math.radians((t - NOW) * 18)

        def place(u, v, a=a):
            return (CENTRE[0] + 7.93 * math.cos(a) + u * UP.y + v * UP.x, CENTRE[1] + 7.93 * math.sin(a) - u * UP.x + v * UP.y)

        number(str(t), 0.62, top + 0.005, 0.055, INK, place)
    a = math.radians((CRASH - NOW) * 18)
    with group("crash mark", (*CENTRE, top), math.degrees(a)):
        plate("crash", [[(7.42, 0), (8.0, -0.17), (8.68, -0.17), (8.68, 0.17), (8.0, 0.17)]], (0, 0.05), RED, 0.02)

    with group("index", (*CENTRE, BASE)):
        plate("cradle", [[(8.50, 0), (8.92, -0.24), *arc(9.38, 0, 0.52, -2.2, 2.2, 32), (8.92, 0.24)]], (0.09, 0.22), BRIGHT, 0.03)
        drum("cradle foot", 0.42, (-0.5, 0.1), BRASS, (9.40, 0, 0))
    the_screw((CENTRE[0] + 9.38, CENTRE[1], BASE + 0.22))

    z = BASE + 0.08
    gear("barrel", 1.28, 60, (z + 0.12, z + 0.24), TURNED, (-0.55, -5.05, 0), 6, jewel=RUBY, turn=0.1)
    gear("third", 0.98, 44, (z + 0.02, z + 0.12), TURNED_BRIGHT, (1.75, -4.95, 0), 5, jewel=RUBY, turn=0.05)
    gear("sea one", 0.92, 40, (z + 0.02, z + 0.14), TURNED_BRIGHT, (5.12, 1.62, 0), 5, jewel=RUBY)
    gear("sea two", 0.80, 36, (z + 0.02, z + 0.14), TURNED, (5.10, -2.28, 0), 5, jewel=RUBY, turn=0.3)
    gear("back one", 1.20, 54, (z + 0.02, z + 0.14), TURNED, (-2.6, 4.95, 0), 6, jewel=RUBY)
    gear("back two", 1.05, 48, (z + 0.12, z + 0.24), TURNED_BRIGHT, (-0.35, 5.0, 0), 5, jewel=RUBY)
    gear("back three", 0.95, 42, (z + 0.02, z + 0.14), TURNED, (2.5, 4.55, 0), 5, jewel=RUBY)
    gear("window east", 0.86, 40, (-0.62, -0.50), TURNED_BRIGHT, (2.95, 1.42, 0), 5, jewel=RUBY, turn=0.2)
    gear("window east pinion", 0.50, 22, (-0.60, -0.44), TURNED, (2.92, 0.02, 0), 4, jewel=RUBY)
    gear("window south", 1.02, 48, (-0.60, -0.48), TURNED_BRIGHT, (-2.75, -1.75, 0), 6, jewel=RUBY)
    gear("window north", 0.80, 36, (-0.60, -0.48), TURNED_BRIGHT, (-0.72, 2.72, 0), 5, jewel=RUBY)
    balance((-3.65, -4.85))


def balance(at):
    """The balance wheel with its spiral spring, the part of a watch people know."""
    z = BASE + 0.2
    with group("balance", (*at, 0), 25):
        plate("balance rim", [circle(0, 0, 1.18), circle(0, 0, 1.02)], (z, z + 0.14), BRIGHT, 0.02)
        plate("balance bar", [rrect(mid(2.1), mid(0.16), 0.05)], (z + 0.02, z + 0.11), BRIGHT, 0.02)
        for i in range(12):
            a = TAU * (i + 0.5) / 12
            drum("timing screw", 0.05, (0, 0.12), STEEL, (1.17 * math.cos(a), 1.17 * math.sin(a), z + 0.07), rot=(0, Q, a))
        spiral = [((0.14 + 0.62 * k / 260) * math.cos(TAU * 5.5 * k / 260), (0.14 + 0.62 * k / 260) * math.sin(TAU * 5.5 * k / 260), z + 0.2) for k in range(261)]
        wire("spring", spiral, 0.014, STEEL)
        drum("balance hub", 0.13, (z, z + 0.26), BRASS)
        drum("balance jewel", 0.075, (z + 0.255, z + 0.28), RUBY)


def the_screw(at):
    """The one screw. Blued steel, and nothing else in the town is this blue."""
    with group("the screw", at, 28):
        r = 0.36
        lathe("shank", [(0, 0), (0.17, 0), (0.17, 0.42), (0, 0.42)], BLUED, seg=32)
        for i in range(5):
            z = 0.05 + i * 0.085
            lathe("thread", [(0.16, z - 0.035), (0.215, z), (0.16, z + 0.035)], BLUED, seg=32)
        lathe("under head", [(0, 0.40), (0.2, 0.40), (r, 0.52), (r, 0.56), (0, 0.56)], BLUED, seg=64)
        gap = 0.075
        lean = math.acos(gap / r)
        for k in (0, math.pi):
            plate("head", [arc(0, 0, r, k + Q - lean, k + Q + lean, 28)], (0.55, 0.70), BLUED, 0.035, 4)


# ---------------------------------------------------------------- the town plate

WINDOWS = {
    "east": rrect((2.36, 3.46), (-0.22, 2.12), 0.5),
    "south": rrect((-3.68, -1.82), (-2.12, -1.42), 0.34),
    "north": rrect((-1.62, 0.18), (1.98, 2.98), 0.48),
}


def land():
    x0, x1 = tray["x"]
    y0, y1 = tray["y"]
    c0, c1 = canal["x"]
    r = tray["corner"]
    west = arc(x0 + r, y0 + r, r, 2 * Q, 3 * Q, 10) + [(c0, y0), (c0, y1)] + arc(x0 + r, y1 - r, r, Q, 2 * Q, 10)
    east = [(c1, y1), (c1, y0)] + arc(x1 - r, y0 + r, r, -Q, 0, 10) + arc(x1 - r, y1 - r, r, 0, Q, 10)

    def inset(points, d):
        cx, cy = (min(p[0] for p in points) + max(p[0] for p in points)) / 2, (min(p[1] for p in points) + max(p[1] for p in points)) / 2
        hx, hy = max(p[0] for p in points) - cx, max(p[1] for p in points) - cy
        return [(cx + (p[0] - cx) * (hx - d) / hx, cy + (p[1] - cy) * (hy - d) / hy) for p in points]

    for name, shape, holes in (("west", west, ("south", "north")), ("east", east, ("east",))):
        cut = [WINDOWS[h] for h in holes]
        plate(name + " plate", [shape] + cut, (-0.17, -0.012), BRASS, 0.03, 3)
        plate(name + " enamel", [inset(shape, 0.075)] + [inset(c, -0.09) for c in cut], (-0.05, 0.0), LAND, 0.008)
    for name, shape in WINDOWS.items():
        plate(name + " bezel", [inset(shape, -0.09), inset(shape, 0.02)], (-0.2, 0.03), BRIGHT, 0.02, 3)

    # canal: a brass trough with walls, and water that is enamel over cut waves
    plate("water", [[(c0, y0), (c1, y0), (c1, y1), (c0, y1)]], (canal["floor"], canal["water"]), WATER, 0.01)
    for x, s in ((c0, -1), (c1, 1)):
        box("canal wall", mid(0.09, x + s * 0.0), (y0, y1), (canal["floor"], -0.03), BRUSHED, 0.012)
        for a, b in quay_runs():
            box("quay", mid(0.17, x + s * 0.045), (a, b), (-0.08, 0.035), BRIGHT, 0.02)
    for y, s in ((y0, -1), (y1, 1)):
        box("weir", (c0 - 0.04, c1 + 0.04), mid(0.09, y + s * 0.03), (canal["floor"], canal["water"] + 0.07), BRIGHT, 0.02)
    for x, y in ((-6.0, -2.95), (2.36, -3.20), (4.80, 2.98), (-6.05, 0.45), (-3.15, 3.02), (0.18, 3.1)):
        drum("washer", 0.17, (0, 0.012), BRASS, (x, y, 0))
        screw("plate screw", (x, y, 0.01), 0.125, STEEL, random.random() * 3)
    for x in (-6.0, -3.4, -0.9, 2.6, 4.6):
        for y in (-2.95, 2.9):
            lathe("pillar", [(0.0, BASE), (0.2, BASE), (0.2, BASE + 0.1), (0.13, BASE + 0.16), (0.13, -0.32), (0.2, -0.26), (0.2, -0.16), (0, -0.16)], BRIGHT, (x, y, 0))


def quay_runs():
    a, b = town["bridge"]["deck"]["y"]
    y0, y1 = tray["y"]
    return (y0 + 0.02, a - 0.06), (b + 0.06, y1 - 0.02)


def near(p, points, skip=lambda i: False):
    return min((math.dist(p[:2], q[:2]) for i, q in enumerate(points) if not skip(i)), default=9)


def rails():
    c0, c1 = canal["x"]
    ring, tram = tracks["ring"]["points"], tracks["tram"]["points"]
    lines = {"ring": ring, "tram": tram}
    on_deck = lambda p: c0 - 0.04 < p[0] < c1 + 0.04 and abs(p[1] + 0.8) < 0.3
    half = 0.46
    level = {"ring": 0.004, "tram": 0.010}
    for name, points in lines.items():
        n = len(points)
        runs, run = [], []
        for p in points:
            if on_deck(p):
                if len(run) > 1:
                    runs.append(run)
                run = []
            else:
                run.append(p)
        runs.append(run)
        for run in runs:
            z = level[name]
            pts = [(p[0], p[1], z + 0.004 * i / n) for i, p in enumerate(run)]
            sweep(name + " bed", pts, [(-half, -0.03), (half, -0.03), (half, 0.006), (half - 0.006, 0.012), (-half + 0.006, 0.012), (-half, 0.006)], STREET)
        others = [q for other, qs in lines.items() if other != name for q in qs if not on_deck(q)]
        for side in (-1, 1):
            keep = []
            for i, p in enumerate(points):
                a, b = points[max(i - 1, 0)], points[min(i + 1, n - 1)]
                d = (Vector(b[:2]) - Vector(a[:2])).normalized()
                e = (p[0] - d.y * side * (half + 0.012), p[1] + d.x * side * (half + 0.012), 0.012)
                gap = near(e, others) < half + 0.02 or on_deck(p) or near(e, points, lambda j, i=i: abs(j - i) < 25) < half - 0.03
                if gap:
                    if len(keep) > 1:
                        wire("bed wire", keep, 0.024, BRIGHT)
                    keep = []
                else:
                    keep.append(e)
            if len(keep) > 1:
                wire("bed wire", keep, 0.024, BRIGHT)
        for run in runs:
            for side in (-0.29, 0.29):
                sweep(name + " rail", [(p[0], p[1], 0) for p in run], [(side - 0.032, 0), (side + 0.032, 0), (side + 0.026, 0.06), (side - 0.026, 0.06)], BRIGHT)
        for i in range(2, n - 2, 3):
            p = points[i]
            if on_deck(p) or near(p, others) < 0.62 or (name == "ring" and i > n - 12):
                continue
            a, b = points[i - 1], points[i + 1]
            bar = box("sleeper", mid(0.055), mid(0.74), (0, 0.028), BRONZE, 0.006)
            bar.location = (p[0], p[1], 0)
            bar.rotation_euler.z = math.atan2(b[1] - a[1], b[0] - a[0])
    drum("diamond", 0.60, (0, 0.030), BRUSHED, (-1.1, -0.8, 0), 64)
    px, py, _ = town["crane"]["plate"]["at"]
    drum("crate plate", 0.60, (0, 0.030), BRUSHED, (px, py, 0), 64)
    for cx, cy in ((-1.1, -0.8), (px, py)):
        for i in range(4):
            a = TAU * (i + 0.5) / 4
            screw("frog screw", (cx + 0.49 * math.cos(a), cy + 0.49 * math.sin(a), 0.03), 0.05, STEEL, i, 0.02)
    for x, y, along in ((-3.72, -0.8, 0), (4.2, 3.12, Q)):
        with group("buffer", (x, y, 0), math.degrees(along)):
            box("buffer beam", mid(0.1), mid(0.74), (0.12, 0.27), BRASS, 0.02)
            for s in (-0.29, 0.29):
                box("buffer leg", mid(0.1), mid(0.09, s), (0, 0.2), BRASS, 0.01)
                drum("buffer pad", 0.075, (0, 0.06), STEEL, (0.05 if x < 0 else -0.05, s, 0.2), rot=(0, Q if x < 0 else -Q, 0))


# ---------------------------------------------------------------- buildings


def pane(x, y, z, faces, w, h, bars=(1, 1), frame=None, arch=False):
    """A window: a brass frame standing a little out of the wall, dark glass, thin bars."""
    with group("window", (x, y, z), faces):
        shape = lambda k: ([(-w / 2 - k, -h / 2 - k), (w / 2 + k, -h / 2 - k)] + arc(0, h / 2 - w / 2, w / 2 + k, 0, math.pi, 14)) if arch else rrect(mid(w + 2 * k), mid(h + 2 * k), 0.012 + k * 0.3, 3)
        for name, outlines, d, mat in (("frame", [shape(0.032), shape(0)], (-0.01, 0.035), frame or BRIGHT), ("glass", [shape(0.004)], (-0.01, 0.012), GLASS)):
            p = plate(name, outlines, d, mat, 0.008)
            p.rotation_euler = (Q, 0, Q)
            p.location = ((d[0] + d[1]) / 2, 0, 0)
        for i in range(1, bars[0] + 1):
            box("bar", (0, 0.024), mid(0.016, -w / 2 + w * i / (bars[0] + 1)), mid(h), frame or BRIGHT, 0)
        for i in range(1, bars[1] + 1):
            box("bar", (0, 0.024), mid(w), mid(0.016, -h / 2 + h * i / (bars[1] + 1)), frame or BRIGHT, 0)


def door(x, y, faces, w, h, mat):
    with group("door", (x, y, 0), faces):
        box("door frame", (-0.01, 0.03), mid(w + 0.07), (0, h + 0.04), BRIGHT, 0.008)
        box("door leaf", (0, 0.045), mid(w), (0.015, h), mat, 0.008)
        box("door panel", (0.04, 0.055), mid(w * 0.6), (h * 0.5, h * 0.88), GLASS, 0.004)
        ball("knob", 0.022, (0.06, w * 0.32, h * 0.42), BRIGHT)
        box("step", (0, 0.13), mid(w + 0.14), (0, 0.035), BRASS, 0.01)


def gable(l, w, z, rise, mat, over=0.09):
    """Ridge along x."""
    a, b = l / 2 + over, w / 2 + over
    t = 0.06
    verts = [(s * a, y, h) for s in (-1, 1) for y, h in ((-b, z - 0.05), (0, z + rise), (b, z - 0.05), (b, z - 0.05 - t), (0, z + rise - t), (-b, z - 0.05 - t))]
    n = 6
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    hull("roof", verts, faces, mat, 0.012)
    k = l / 2
    hull("gable wall", [(s * k, y, h) for s in (-1, 1) for y, h in ((-w / 2, z - 0.03), (w / 2, z - 0.03), (0, z + rise - 0.05))],
         [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], IVORY, 0)
    seams = max(3, round(2 * a / 0.17))
    for i in range(seams + 1):
        x = -a + 0.02 + (2 * a - 0.04) * i / seams
        for s in (-1, 1):
            wire("seam", [(x, s * (b - 0.004), z - 0.046), (x, 0, z + rise + 0.004)], 0.011, mat, resolution=1)
    wire("ridge", [(-a - 0.02, 0, z + rise + 0.012), (a + 0.02, 0, z + rise + 0.012)], 0.03, BRIGHT)
    for s in (-1, 1):
        ball("finial", 0.045, (s * (a + 0.02), 0, z + rise + 0.012), BRIGHT)


def base_band(l, w, h=0.1):
    plate("plinth", [rrect(mid(l + 0.05), mid(w + 0.05), 0.03)], (0, h), GREEN, 0.012)


def awning(x, y, z, faces, w, deep):
    with group("awning", (x, y, z), faces):
        n = max(5, round(w / 0.13) | 1)
        for i in range(n):
            a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
            m = GREEN if i % 2 == 0 else WHITE
            hull("stripe", [(0, a, 0), (0, b, 0), (deep, a, -deep * 0.55), (deep, b, -deep * 0.55), (0, a, -0.03), (0, b, -0.03), (deep, a, -deep * 0.55 - 0.03), (deep, b, -deep * 0.55 - 0.03)],
                 [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m, 0)
            drop = plate("scallop", [arc(0, 0, (b - a) / 2, math.pi, TAU, 10)], (0, 0.022), m, 0.004)
            drop.rotation_euler = (Q, 0, Q)
            drop.location = (deep, (a + b) / 2, -deep * 0.55 - 0.012)


def pretzel(at, size, slope):
    """The bakery's sign, lying on the roof so both cameras see it."""
    half = [(0.25, -0.40), (0.13, -0.16), (-0.03, 0.05), (-0.14, 0.26), (-0.32, 0.37), (-0.50, 0.22), (-0.50, -0.05), (-0.34, -0.32), (0.0, -0.45)]
    knots = half + [(-u, v) for u, v in reversed(half[:-1])]
    points = []
    for i in range(len(knots) - 1):
        p = [Vector(knots[max(0, min(j, len(knots) - 1))]) for j in range(i - 1, i + 3)]
        for k in range(8):
            t = k / 8
            points.append(0.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t ** 2 + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3))
    points.append(Vector(knots[-1]))
    lift = lambda i: 0.05 if i < 16 else 0.035 if i > len(points) - 18 else 0.0
    out = Vector((math.sin(slope), 0, math.cos(slope)))
    up = Vector((-math.cos(slope), 0, math.sin(slope)))
    wire("pretzel", [Vector(at) + up * (q.y * size) + Vector((0, q.x * size, 0)) + out * (0.16 + lift(i)) for i, q in enumerate(points)], 0.052, CRUST, resolution=6)


def buildings():
    by = {b["id"]: b for b in town["buildings"]}

    b = by["bakery"]
    l, w, h = b["size"]
    with group("bakery", b["at"], b["faces"]):
        base_band(l, w)
        box("walls", mid(l), mid(w), (0, h - 0.30), IVORY, 0.03)
        with group("roof", (0, 0, 0), 90):
            gable(w, l, h - 0.30, 0.42, GREEN)
        door(l / 2, -0.52, 0, 0.27, 0.62, GREEN)
        pane(l / 2, 0.22, 0.46, 0, 0.78, 0.42, (2, 0))
        awning(l / 2, 0.22, 0.86, 0, 0.98, 0.24)
        for x in (-0.27, 0.27):
            pane(x, -w / 2, 0.55, -90, 0.22, 0.4, (1, 1), arch=True)
        pretzel((0.33, 0.0, h - 0.03), 0.78, math.atan2(0.47, 0.64))
        box("stack", mid(0.2, -0.3), mid(0.2, 0.5), (h - 0.2, h + 0.28), IVORY, 0.015)
        drum("pot", 0.075, (h + 0.27, h + 0.40), BRIGHT, (-0.3, 0.5, 0))

    b = by["station"]
    l, w, h = b["size"]
    with group("station", b["at"], b["faces"]):
        base_band(l, w, 0.08)
        box("walls", mid(l), mid(w), (0, h - 0.22), IVORY, 0.025)
        with group("roof", (0, 0, 0), 90):
            gable(w, l, h - 0.22, 0.26, GREEN, 0.08)
        door(l / 2, 0, 0, 0.22, 0.44, GREEN)
        for y in (-0.33, 0.33):
            pane(l / 2, y, 0.32, 0, 0.17, 0.26, (1, 1))
            pane(y * 0.5, w / 2, 0.34, 90, 0.17, 0.26, (1, 1))
        with group("clock", (0.10, 0.16, h - 0.06), 0):
            drum("clock case", 0.17, (-0.02, 0.10), BRIGHT, (0.0, 0, 0.13), rot=(0, 0.95, 0.75))
            drum("clock face", 0.135, (0.10, 0.112), WHITE, (0.0, 0, 0.13), rot=(0, 0.95, 0.75))
            for turn, r in ((0.5, 0.11), (2.7, 0.08)):
                with group("hand", (0, 0, 0.13), rot=(0, 0.95, 0.75)):
                    hand = box("clock hand", (0, r), mid(0.026), (0.112, 0.122), INK, 0)
                    hand.rotation_euler.z = turn

    b = by["boat house"]
    l, w, h = b["size"]
    with group("boat house", b["at"], b["faces"]):
        base_band(l, w, 0.08)
        box("walls", mid(l), mid(w), (0, h - 0.24), IVORY, 0.025)
        barrel = [(w / 2 + 0.07) * math.cos(math.pi * i / 16) for i in range(17)]
        outline = [(y, h - 0.27 + 0.36 * math.sin(math.pi * i / 16)) for i, y in enumerate(barrel)]
        verts = [(s * (l / 2 + 0.07), y, z) for s in (-1, 1) for y, z in outline]
        k = len(outline)
        hull("barrel roof", verts, [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)], GREEN, 0.012)
        for i in range(6):
            x = -(l / 2 + 0.05) + (l + 0.10) * i / 5
            wire("rib", [(x, y, z + 0.004) for y, z in outline], 0.013 if 0 < i < 5 else 0.022, GREEN if 0 < i < 5 else BRIGHT, resolution=2)
        box("big door", (l / 2 - 0.01, l / 2 + 0.03), mid(0.56), (0.0, 0.46), GREEN, 0.01)
        for y in (-0.14, 0.14):
            box("big door panel", (l / 2, l / 2 + 0.04), mid(0.2, y), (0.24, 0.40), GLASS, 0.006)
        pane(0, w / 2, 0.32, 90, 0.3, 0.24, (1, 0))
        pane(0, -w / 2, 0.32, -90, 0.3, 0.24, (1, 0))

    b = by["harbour light"]
    s, _, h = b["size"]
    with group("harbour light", b["at"]):
        lathe("foot", [(0, 0), (0.27, 0), (0.27, 0.07), (0.24, 0.10), (0, 0.10)], BRIGHT)
        lathe("tower", [(0.215, 0.09), (0.185, 0.33)], IVORY)
        lathe("tower band", [(0.186, 0.33), (0.165, 0.55)], GREEN)
        lathe("tower top", [(0.166, 0.55), (0.15, 0.76)], IVORY)
        lathe("gallery", [(0, 0.75), (0.24, 0.77), (0.24, 0.81), (0, 0.81)], BRIGHT)
        wire("rail", [(*q, 0.89) for q in circle(0, 0, 0.225, 32)], 0.010, BRIGHT, True)
        for i in range(8):
            a = TAU * i / 8
            wire("post", [(0.225 * math.cos(a), 0.225 * math.sin(a), 0.8), (0.225 * math.cos(a), 0.225 * math.sin(a), 0.89)], 0.008, BRIGHT)
        drum("lantern", 0.115, (0.81, 1.02), LAMP)
        for i in range(6):
            a = TAU * i / 6
            wire("lantern bar", [(0.12 * math.cos(a), 0.12 * math.sin(a), 0.81), (0.12 * math.cos(a), 0.12 * math.sin(a), 1.02)], 0.011, BRIGHT)
        lathe("lantern cap", [(0, 1.01), (0.17, 1.01), (0.16, 1.05), (0.06, 1.16), (0.03, 1.19), (0, 1.24)], GREEN)

    b = by["beach hotel"]
    l, w, h = b["size"]
    with group("beach hotel", b["at"], b["faces"]):
        base_band(l, w)
        box("walls", mid(l), mid(w), (0, 0.80), IVORY, 0.03)
        plate("cornice", [rrect(mid(l + 0.1), mid(w + 0.1), 0.05)], (0.76, 0.82), BRIGHT, 0.015)
        box("mansard", mid(l + 0.02), mid(w + 0.02), (0.82, 1.09), GREEN, 0.02, 0.76)
        plate("roof deck", [rrect(mid(l * 0.80), mid(w * 0.80), 0.04), rrect(mid(l * 0.72), mid(w * 0.72), 0.03)], (1.08, 1.13), BRIGHT, 0.01)
        plate("roof floor", [rrect(mid(l * 0.73), mid(w * 0.73), 0.03)], (1.05, 1.095), STREET, 0.005)
        for side, deg, wide in (("sea", -90, l), ("front", 180, w), ("back", 90, l), ("town", 0, w)):
            far = w / 2 if side in ("sea", "back") else l / 2
            with group(side + " side", (0, 0, 0), deg):
                for i in range(3):
                    y = (i - 1) * wide * 0.30
                    pane(far, y, 0.60, 0, 0.17, 0.23, (1, 0))
                    if not (i == 1 and side in ("sea", "town")):
                        pane(far, y, 0.27, 0, 0.17, 0.25, (1, 0))
                    with group("dormer", (far - 0.045, y, 0.94)):
                        box("dormer box", (-0.1, 0.035), mid(0.17), (-0.09, 0.075), IVORY, 0.01)
                        pane(0.035, 0, 0, 0, 0.085, 0.10, (0, 0))
                        box("dormer lid", (-0.12, 0.065), mid(0.22), (0.07, 0.10), BRIGHT, 0.01)
                if side in ("sea", "town"):
                    door(far, 0, 0, 0.2, 0.36, GREEN)
                    awning(far, 0, 0.475, 0, 0.36, 0.15)
        with group("umbrella", (0.15, 0.12, 1.09)):
            umbrella(0.27, 0.26)
        with group("umbrella two", (-0.2, -0.17, 1.09)):
            umbrella(0.22, 0.22)


def umbrella(r, h):
    wire("pole", [(0, 0, 0), (0, 0, h + 0.03)], 0.012, BRIGHT)
    n = 8
    for i in range(n):
        a, b = TAU * i / n, TAU * (i + 1) / n
        c = [(r * math.cos(t), r * math.sin(t)) for t in (a, b)]
        hull("gore", [(0, 0, h), (*c[0], h - r * 0.42), (*c[1], h - r * 0.42), (0, 0, h - 0.02), (*c[0], h - r * 0.42 - 0.02), (*c[1], h - r * 0.42 - 0.02)],
             [(0, 1, 2), (3, 5, 4), (1, 4, 5, 2), (0, 3, 4, 1), (0, 2, 5, 3)], GREEN if i % 2 else WHITE, 0)
    ball("tip", 0.02, (0, 0, h + 0.03), BRIGHT)


def topiary(x, y, r):
    """A clipped tree turned from enamelled metal: a fluted egg on a brass stem."""
    lathe("tree foot", [(0, 0), (r * 0.62, 0), (r * 0.62, 0.035), (0.04, 0.06), (0.032, 0.16), (0, 0.16)], BRIGHT, (x, y, 0), 28)
    seg, rows, tall = 72, 18, r * 2.5
    bm = bmesh.new()
    rings = []
    for j in range(1, rows):
        t = j / rows
        k = r * 1.02 * math.sin(math.pi * t ** 0.72) ** 0.80
        rings.append([bm.verts.new((k * f * math.cos(a), k * f * math.sin(a), 0.12 + tall * t)) for i in range(seg) for a in [TAU * i / seg + t * 0.9] for f in [0.90 + 0.10 * abs(math.sin(a * 4.5 - t * 4.05))]])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    finish(bm, "tree", HEDGE, angle=60).location = (x, y, 0)
    ball("tree tip", r * 0.13, (x, y, 0.12 + tall), BRIGHT)


def pads():
    """Paved cells round the buildings, each one a flat enamel cell inside a brass wire."""
    cells = [
        ("bakery pad", rrect((-6.42, -4.98), (-2.0, -0.02), 0.16), STREET),
        ("mill pad", circle(-5.72, 2.22, 0.98, 64), STREET),
        ("station pad", rrect((-3.86, -2.74), (-0.30, 0.62), 0.12), STREET),
        ("hotel pad", rrect((3.42, 4.98), (-3.32, -1.92), 0.16), STREET),
        ("boat pad", rrect((2.34, 3.56), (2.32, 3.26), 0.12), STREET),
        ("light pad", circle(0.1, -3.0, 0.36, 48), STREET),
        ("beach", rrect((4.75, 5.05), (-0.60, 2.62), 0.13), SAND),
    ]
    for name, shape, mat in cells:
        plate(name, [shape], (-0.03, 0.010), mat, 0.004)
        wire(name + " wire", [(*p, 0.010) for p in shape], 0.022, BRIGHT, True)


def garden():
    for x, y, r in ((-6.15, -2.35, 0.24), (-5.55, -2.75, 0.30), (-5.1, 0.35, 0.22), (-5.85, 0.62, 0.27), (-0.35, -2.05, 0.25), (-0.25, -1.65, 0.17),
                    (2.55, -2.0, 0.27), (2.95, -2.9, 0.22), (2.5, -2.55, 0.19), (4.90, -0.25, 0.17), (4.90, 0.35, 0.17), (4.90, 0.95, 0.17),
                    (-3.4, 2.75, 0.2), (2.4, 2.65, 0.18), (3.45, 2.35, 0.16)):
        topiary(x, y, r)
    with group("beach", (4.90, 1.95, 0)):
        umbrella(0.27, 0.42)


# ---------------------------------------------------------------- everything that moves


def wheels(xs, half, r, z=None):
    for x in xs:
        for s in (-1, 1):
            drum("wheel", r, (0, 0.06), BRIGHT, (x, s * half, z or r + 0.045), rot=(-s * Q, 0, 0), seg=28)
            drum("wheel boss", r * 0.4, (0.05, 0.085), STEEL, (x, s * half, z or r + 0.045), rot=(-s * Q, 0, 0), seg=20)


def tram():
    m = moment["tram"]
    l, w, h = town["movers"]["tram"]["size"]
    with group("tram", m["at"], m["faces"]):
        plate("chassis", [rrect(mid(l - 0.02), mid(w * 0.80), 0.2)], (0.11, 0.21), BRASS, 0.02)
        wheels((-0.55, 0.55), 0.38, 0.125)
        body = lambda k, r=0.26: rrect(mid(l - 0.10 - 2 * k), mid(w * 0.86 - 2 * k), r - k)
        plate("body", [body(0)], (0.19, 0.60), RED, 0.03, 4)
        plate("belt", [body(-0.018)], (0.585, 0.635), BRIGHT, 0.015, 3)
        plate("skirt line", [body(-0.012)], (0.22, 0.25), BRIGHT, 0.01)
        plate("glass band", [body(0.035)], (0.62, 0.93), GLASS, 0.005)
        for s in (-1, 1):
            for i in range(7):
                x = -0.72 + 1.44 * i / 6
                box("pillar", mid(0.055, x), mid(0.03, s * (w * 0.43 - 0.022)), (0.62, 0.93), RED, 0.008)
        for s in (-1, 1):
            for y in (-0.17, 0.17):
                box("end pillar", mid(0.03, s * (l / 2 - 0.072)), mid(0.05, y), (0.62, 0.93), RED, 0.008)
        plate("eaves", [body(-0.035)], (0.92, 0.985), WHITE, 0.025, 4)
        plate("roof", [body(0.05)], (0.97, 1.045), RED, 0.035, 4)
        plate("clerestory", [rrect(mid(1.25), mid(0.36), 0.12)], (1.03, 1.115), WHITE, 0.02, 3)
        plate("clerestory lid", [rrect(mid(1.31), mid(0.42), 0.14)], (1.105, 1.145), RED, 0.015, 3)
        for s in (-1, 1):
            drum("lamp ring", 0.085, (0, 0.05), BRIGHT, (s * (l / 2 - 0.06), 0, 0.43), rot=(0, s * Q, 0))
            drum("lamp glass", 0.062, (0.045, 0.06), LAMP, (s * (l / 2 - 0.06), 0, 0.43), rot=(0, s * Q, 0))
            box("bumper", mid(0.06, s * (l / 2 - 0.03)), mid(0.56), (0.14, 0.22), BRIGHT, 0.02)
            for k in (-1, 1):
                x0, x1 = (0.06, 0.70) if k > 0 else (-0.70, -0.06)
                wire("panel line", [(x, s * (w * 0.43 + 0.002), z) for x, z in rrect((x0, x1), (0.31, 0.53), 0.05, 4)], 0.009, BRIGHT, True)


def sack(at, turn, k=1.0):
    with group("sack", at, turn):
        bag = ball("flour sack", 0.21 * k, (0, 0, 0.17 * k), WHITE, 0.85)
        bag.scale = (1.15, 0.95, 1)
        lathe("neck", [(0.10 * k, 0.30 * k), (0.05 * k, 0.36 * k), (0.09 * k, 0.43 * k), (0, 0.41 * k)], WHITE, seg=20)
        wire("tie", [(*q, 0.36 * k) for q in circle(0, 0, 0.055 * k, 20)], 0.016, BRIGHT, True)


def flour():
    m = moment["flour"]
    l, w, h = town["movers"]["flour"]["size"]
    with group("flour cart", m["at"], m["faces"]):
        plate("chassis", [rrect(mid(l - 0.04), mid(0.78), 0.12)], (0.17, 0.27), BRASS, 0.02)
        wheels((-0.5, 0.0, 0.5), 0.37, 0.13)
        box("bumper", mid(0.06, l / 2 - 0.03), mid(0.62), (0.16, 0.25), BRIGHT, 0.02)
        with group("boiler", (0.10, 0, 0.50), rot=(0, Q, 0)):
            lathe("boiler", [(0, 0), (0.235, 0), (0.235, 0.56), (0.20, 0.60), (0, 0.60)], NAVY)
            for z in (0.1, 0.46):
                lathe("boiler band", [(0.236, z - 0.022), (0.25, z - 0.015), (0.25, z + 0.015), (0.236, z + 0.022)], BRIGHT)
            drum("boiler door", 0.15, (0.59, 0.63), BRIGHT)
            drum("boiler lamp", 0.065, (0.62, 0.66), LAMP)
        lathe("chimney", [(0.06, 0.70), (0.06, 0.88), (0.10, 0.96), (0.075, 0.96), (0, 0.90)], BRIGHT, (0.52, 0, 0))
        ball("dome", 0.085, (0.28, 0, 0.74), BRIGHT)
        box("cab", (-0.22, 0.13), mid(0.72), (0.26, 0.84), NAVY, 0.025)
        for s in (-1, 1):
            pane(-0.045, s * 0.36, 0.64, s * 90, 0.17, 0.2, (0, 0))
            pane(0.13, s * 0.20, 0.66, 0, 0.14, 0.17, (0, 0))
        plate("cab roof", [rrect((-0.28, 0.20), mid(0.84), 0.07)], (0.83, 0.90), NAVY, 0.025, 3)
        plate("cab roof trim", [rrect((-0.30, 0.22), mid(0.88), 0.08)], (0.82, 0.85), BRIGHT, 0.012, 3)
        for y, z in ((mid(0.05, 0.36), 0.50), (mid(0.05, -0.36), 0.50)):
            box("bed side", (-0.77, -0.22), y, (0.26, z), NAVY, 0.015)
        box("bed end", (-0.77, -0.72), mid(0.72), (0.26, 0.5), NAVY, 0.015)
        wire("bed rail", [(-0.24, 0.36, 0.51), (-0.745, 0.36, 0.51), (-0.745, -0.36, 0.51), (-0.24, -0.36, 0.51)], 0.02, BRIGHT)
        sack((-0.49, 0.12, 0.30), 20, 1.15)
        sack((-0.47, -0.17, 0.29), -35, 0.95)


def boat():
    m = moment["boat"]
    l, w, h = town["movers"]["boat"]["size"]
    with group("boat", m["at"], m["faces"]):
        rows = []
        n = 48
        for i in range(n + 1):
            t = math.sin(Q * i / n)
            x = -l / 2 + 0.03 + (l - 0.06) * t
            bow = max(0, (t - 0.5) / 0.5)
            stern = max(0, (0.22 - t) / 0.22)
            half = (w / 2 - 0.03) * math.sqrt(max(0, 1 - bow ** 2.6)) * (1 - 0.32 * stern ** 2)
            sheer = 0.40 + 0.13 * bow ** 2 + 0.03 * stern
            rows.append((x, max(half, 0.012), sheer))
        for name, lo, hi, mat in (("hull red", 0.0, 0.42, RED), ("hull white", 0.42, 1.0, WHITE)):
            bm = bmesh.new()
            grid = []
            for x, half, sheer in rows:
                line = []
                for k in range(5):
                    f = lo + (hi - lo) * k / 4
                    z = -0.06 + (sheer + 0.06) * f
                    line.append((x * (0.94 + 0.06 * f), half * (0.76 + 0.24 * f ** 0.7), z))
                grid.append([bm.verts.new(p) for p in line] + [bm.verts.new((p[0], -p[1], p[2])) for p in line])
            for a, b in zip(grid, grid[1:]):
                for s in (0, 5):
                    for k in range(4):
                        bm.faces.new((a[s + k], b[s + k], b[s + k + 1], a[s + k + 1]))
            for g in (grid[0], grid[-1]):
                for k in range(4):
                    bm.faces.new((g[k], g[k + 1], g[5 + k + 1], g[5 + k]))
            finish(bm, name, mat)
        deck = [(x * 0.995, half * 0.97) for x, half, _ in rows]
        plate("deck", [deck + [(x, -y) for x, y in reversed(deck)]], (0.30, 0.345), TIMBER, 0.004)
        for y in (-0.30, -0.18, -0.06, 0.06, 0.18, 0.30):
            box("plank line", (-0.82, 0.62 if abs(y) < 0.2 else 0.4), mid(0.010, y), (0.34, 0.350), BRASS, 0)
        rim = [(x, half, s + 0.005) for x, half, s in rows]
        wire("gunwale", rim + [(x, -y, z) for x, y, z in reversed(rim)], 0.028, BRIGHT, True)
        line = [(x * 0.965, half * 0.90 + 0.004, -0.06 + (s + 0.06) * 0.42) for x, half, s in rows]
        wire("hull line", line + [(x, -y, z) for x, y, z in reversed(line)], 0.013, BRIGHT, True)
        plate("cabin", [rrect((-0.02, 0.52), mid(0.56), 0.10)], (0.34, 0.74), WHITE, 0.02, 3)
        for s in (-1, 1):
            for x in (0.13, 0.37):
                with group("porthole", (x, s * 0.28, 0.56), rot=(-s * Q, 0, 0)):
                    drum("porthole ring", 0.075, (0, 0.025), BRIGHT, seg=28)
                    drum("porthole glass", 0.052, (0.02, 0.03), GLASS, seg=28)
        for y in (-0.13, 0.13):
            pane(0.52, y, 0.58, 0, 0.17, 0.16, (0, 0))
        plate("cabin roof", [rrect((-0.08, 0.58), mid(0.66), 0.12)], (0.73, 0.79), NAVY, 0.025, 3)
        drum("funnel", 0.11, (0.78, 1.0), RED, (0.16, 0, 0))
        lathe("funnel band", [(0.111, 0.90), (0.12, 0.905), (0.12, 0.945), (0.111, 0.95)], WHITE, (0.16, 0, 0))
        lathe("funnel lip", [(0.08, 0.99), (0.125, 0.985), (0.125, 1.03), (0.08, 1.035), (0.075, 0.97)], BRIGHT, (0.16, 0, 0))
        wire("mast", [(0.70, 0, 0.35), (0.70, 0, 0.98)], 0.016, BRIGHT)
        ball("mast lamp", 0.035, (0.70, 0, 0.99), LAMP)
        for s in (-1, 1):
            drum("bollard", 0.035, (0.34, 0.44), BRIGHT, (-0.80, s * 0.2, 0), seg=20)


def crate():
    m = moment["crane"]
    l, w, h = town["crane"]["crate"]["size"]
    with group("crate", m["crate"], m["faces"]):
        box("crate core", mid(l - 0.05), mid(w - 0.05), (0.02, h - 0.02), TIMBER, 0.01)
        for s in (-1, 1):
            for q in (-1, 1):
                box("corner post", mid(0.07, s * (l / 2 - 0.035)), mid(0.07, q * (w / 2 - 0.035)), (0, h), BRIGHT, 0.012)
                for z in (0.035, h - 0.035):
                    box("crate rail", mid(l - 0.1), mid(0.05, q * (w / 2 - 0.028)), mid(0.07, z), BRIGHT, 0.01)
                    box("crate rail", mid(0.05, q * (l / 2 - 0.028)), mid(w - 0.1), mid(0.07, z), BRIGHT, 0.01)
        for y in (-0.12, 0, 0.12):
            box("lid gap", mid(l - 0.14), mid(0.012, y), (h - 0.025, h - 0.017), NAVY, 0)
        wire("eye", [(0.06 * math.cos(a), 0, h + 0.02 + 0.06 * math.sin(a)) for a in [math.pi * i / 12 for i in range(13)]], 0.016, STEEL)


def bridge():
    b = town["bridge"]
    x0, x1 = b["deck"]["x"]
    y0, y1 = b["deck"]["y"]
    span, wide = x1 - x0, y1 - y0
    hx, hy, hz = b["hinge"]
    fx, fy, fz = b["frame"]
    with group("bridge leaf", (hx, hy, hz), rot=(0, -math.radians(moment["bridge"]), 0)):
        plate("leaf deck", [rrect((0.02, span - 0.02), mid(wide - 0.10), 0.04)], (-0.045, 0.012), IVORY, 0.01)
        for s in (-1, 1):
            box("leaf girder", (0, span), mid(0.09, s * (wide / 2 - 0.05)), (-0.11, 0.10), BRIGHT, 0.015)
            sweep("leaf rail", [(0.0, 0, 0), (span, 0, 0)], [(s * 0.29 - 0.03, 0), (s * 0.29 + 0.03, 0), (s * 0.29 + 0.025, 0.06), (s * 0.29 - 0.025, 0.06)], BRIGHT)
        plate("leaf belly", [rrect((0.05, span - 0.03), mid(wide - 0.16), 0.03)], (-0.075, -0.04), WHITE, 0.008)
        for i in range(3):
            x = 0.24 + i * 0.42
            half, deep, thick = wide / 2 - 0.10, 0.20, 0.19
            plate("chevron", [[(x, -half), (x + thick, -half), (x + thick + deep, 0), (x + thick, half), (x, half), (x + deep, 0)]], (-0.092, -0.07), NAVY, 0.006)
        box("leaf lip", (span - 0.07, span + 0.02), mid(wide), (-0.10, 0.03), BRIGHT, 0.015)
    with group("bridge frame", (hx, hy, hz)):
        for s in (-1, 1):
            y = s * (fy / 2 - 0.065)
            box("frame post", mid(fx), mid(0.13, y), (0, fz - 0.1), WHITE, 0.02)
            box("frame foot", mid(fx + 0.10), mid(0.2, y), (0, 0.10), BRIGHT, 0.02)
            box("frame collar", mid(fx + 0.04), mid(0.16, y), (1.0, 1.05), BRIGHT, 0.01)
            drum("sheave", 0.17, (-0.03, 0.03), BRIGHT, (0.02, y - s * 0.0, fz - 0.12), rot=(Q, 0, 0))
            tip = (span * math.cos(math.radians(moment["bridge"])), s * (wide / 2 - 0.05), span * math.sin(math.radians(moment["bridge"])))
            wire("chain", [(0.10, y, fz - 0.02), tip], 0.014, STEEL)
        box("frame beam", mid(fx * 0.8), mid(fy), (fz - 0.17, fz - 0.02), WHITE, 0.02)
        plate("frame badge", [circle(0, 0, 0.11, 40)], (0, 0.03), BRIGHT, 0.01).rotation_euler = (0, Q, 0)
        bpy.context.scene.collection.objects["frame badge"].location = (fx * 0.42, 0, fz - 0.095)


def crane():
    c = town["crane"]
    base, high = c["base"], c["height"]
    arm = math.dist(c["swing"]["points"][0][:2], c["at"][:2])
    with group("crane foot", c["at"]):
        plate("crane plinth", [rrect(mid(base), mid(base), 0.14)], (0, 0.16), IVORY, 0.03, 3)
        lathe("slew ring", [(0, 0.15), (0.40, 0.15), (0.40, 0.23), (0.36, 0.26), (0, 0.26)], BRIGHT)
        for i in range(4):
            a = TAU * (i + 0.5) / 4
            screw("plinth screw", (0.50 * math.cos(a), 0.50 * math.sin(a), 0.16), 0.05, STEEL, i, 0.02)
    with group("crane arm", c["at"], moment["crane"]["faces"]):
        box("crane house", (-0.34, 0.24), mid(0.56), (0.26, 0.80), NAVY, 0.03)
        plate("house roof", [rrect((-0.40, 0.30), mid(0.66), 0.08)], (0.79, 0.86), WHITE, 0.025, 3)
        for s in (-1, 1):
            pane(-0.05, s * 0.28, 0.58, s * 90, 0.30, 0.22, (1, 0))
        pane(0.24, 0, 0.58, 0, 0.34, 0.24, (1, 0))
        box("mast", mid(0.27), mid(0.27), (0.85, high - 0.16), NAVY, 0.025, 0.74)
        for z in (1.2, 1.65, 2.1):
            k = 1 - 0.26 * (z - 0.85) / (high - 1.0)
            box("mast band", mid(0.30 * k + 0.01), mid(0.30 * k + 0.01), mid(0.05, z), BRIGHT, 0.01)
        top = high - 0.10
        reach = arm + 0.10
        for s in (-1, 1):
            box("jib beam", (-0.60, reach), mid(0.075, s * 0.13), mid(0.13, top), RED, 0.012)
        cells = 9
        for i in range(cells):
            a, b = 0.2 + (reach - 0.25) * i / cells, 0.2 + (reach - 0.25) * (i + 1) / cells
            s = 1 if i % 2 else -1
            wire("jib lace", [(a, -s * 0.11, top + 0.01), (b, s * 0.11, top + 0.01)], 0.022, BRIGHT)
        box("weight", (-0.62, -0.30), mid(0.36), (top - 0.21, top + 0.06), NAVY, 0.03)
        drum("mast cap", 0.17, (top + 0.04, top + 0.10), BRIGHT)
        drum("jib wheel", 0.10, (-0.05, 0.05), STEEL, (arm, 0, top), rot=(Q, 0, 0))
        wire("rope", [(arm, 0, top - 0.08), (arm, 0, 1.75)], 0.02, STEEL)
        drum("hook block", 0.10, (1.55, 1.76), RED, (arm, 0, 0), seg=24)
        wire("hook", [(arm + 0.06 * math.cos(a), 0, 1.50 + 0.07 * math.sin(a)) for a in [Q - 5.0 * i / 16 for i in range(17)]], 0.018, STEEL)


def mill():
    m = town["mill"]
    h = m["height"]
    with group("mill", m["at"], m["faces"]):
        n = 8
        r0, r1 = m["base"] / 2 / math.cos(math.pi / n) * 0.98, 0.50
        at = lambda z: r0 + (r1 - r0) * z / (h - 0.05)
        half = math.pi / n
        lathe("mill foot", [(0, 0), (r0 + 0.02, 0), (r0 + 0.02, 0.14), (r0 - 0.03, 0.17), (0, 0.17)], GREEN, seg=n, start=half)
        body = lathe("mill body", [(at(0.1), 0.1), (at(h - 0.05), h - 0.05)], IVORY, seg=n, start=half)
        body.data.set_sharp_from_angle(angle=0.3)
        for i in range(n):
            a = half + TAU * i / n
            wire("mill edge", [(at(z) * math.cos(a), at(z) * math.sin(a), z) for z in (0.15, h - 0.06)], 0.020, BRIGHT)
        lathe("gallery", [(at(0.95), 0.93), (at(0.95) + 0.20, 0.95), (at(0.95) + 0.20, 1.0), (at(0.95) - 0.05, 1.0)], BRIGHT, seg=n, start=half)
        ring = at(0.95) + 0.18
        wire("gallery rail", [(ring * math.cos(half + TAU * i / n), ring * math.sin(half + TAU * i / n), 1.16) for i in range(n)], 0.014, BRIGHT, True)
        for i in range(2 * n):
            a = half + TAU * i / (2 * n)
            k = ring * (1 if i % 2 == 0 else math.cos(half))
            wire("gallery post", [(k * math.cos(a), k * math.sin(a), 0.99), (k * math.cos(a), k * math.sin(a), 1.16)], 0.011, BRIGHT)
        flat = lambda z: at(z) * math.cos(half)
        door(flat(0.3) + 0.0, 0, 0, 0.3, 0.6, GREEN)
        for deg in (0, -90, 45, -45, 90):
            with group("mill side", (0, 0, 0), deg):
                pane(flat(1.62), 0, 1.62, 0, 0.17, 0.30, (1, 1), arch=True)
        lathe("cap ring", [(0, h - 0.07), (0.60, h - 0.07), (0.60, h + 0.0), (0, h + 0.0)], BRIGHT)
        lathe("cap", [(0.56, h - 0.01), (0.55, h + 0.10), (0.47, h + 0.27), (0.32, h + 0.40), (0.14, h + 0.47), (0, h + 0.485)], GREEN)
        for i in range(10):
            a = TAU * i / 10
            wire("cap rib", [(r * math.cos(a), r * math.sin(a), z) for r, z in ((0.56, h), (0.555, h + 0.10), (0.475, h + 0.275), (0.325, h + 0.405), (0.14, h + 0.475))], 0.012, BRIGHT)
        ball("cap knob", 0.07, (0, 0, h + 0.52), BRIGHT)
    hub = Vector(m["hub"])
    with group("sails", hub, rot=(math.radians(moment["mill"]["turned"] + 14), 0, math.radians(m["faces"]))):
        drum("axle", 0.09, (-0.55, 0.05), STEEL, rot=(0, Q, 0))
        drum("hub", 0.17, (-0.04, 0.10), BRIGHT, rot=(0, Q, 0))
        drum("hub cap", 0.085, (0.09, 0.14), RUBY, rot=(0, Q, 0))
        reach = m["sails"]
        for q in range(4):
            with group("sail", (0, 0, 0), rot=(q * Q, 0, 0)):
                box("spar", mid(0.05, 0.02), mid(0.07), (0.05, reach), BRIGHT, 0.012)
                sail = box("sail panel", mid(0.022), (0.03, 0.36), (0.30, reach - 0.02), RED, 0.006)
                for k in range(6):
                    z = 0.30 + (reach - 0.33) * k / 5
                    box("sail bar", mid(0.045), (0.0, 0.385), mid(0.028, z), BRIGHT, 0.006)
                box("sail hem", mid(0.045), (0.355, 0.39), (0.29, reach - 0.01), BRIGHT, 0.008)


def signal():
    s = town["signal"]
    h, arm = s["height"], s["arm"]
    with group("signal post", s["at"], s["faces"]):
        lathe("signal foot", [(0, 0), (0.25, 0), (0.25, 0.06), (0.17, 0.12), (0.10, 0.22), (0, 0.22)], BRIGHT)
        lathe("signal mast", [(0.085, 0.2), (0.065, h - 0.1)], WHITE, seg=24)
        for z in (0.75, 1.3):
            lathe("signal band", [(0.075, z - 0.1), (0.092, z - 0.095), (0.09, z + 0.095), (0.075, z + 0.1)], NAVY, seg=24)
        lathe("signal cap", [(0.07, h - 0.12), (0.12, h - 0.10), (0.12, h - 0.06), (0.05, h), (0, h + 0.06)], BRIGHT, seg=24)
    with group("signal arm", (s["at"][0], s["at"][1], h - 0.35), rot=(0, -math.radians(moment["signal"]), math.radians(s["faces"]))):
        for side in (-1, 1):
            blade = plate("arm blade", [[(-0.24, -0.07), (0.72, -0.13), *arc(arm - 0.20, 0, 0.20, -2.1, 2.1, 24), (0.72, 0.13), (-0.24, 0.07)]], (0, 0.035), RED, 0.012)
            blade.rotation_euler = (Q, 0, 0)
            blade.location = (0, -0.10, 0)
            break
        for y in (-0.125, -0.075):
            disc = plate("arm eye", [circle(arm - 0.20, 0, 0.105, 40)], (0, 0.012), WHITE, 0.004)
            disc.rotation_euler = (Q, 0, 0)
            disc.location = (0, y, 0)
        drum("arm pivot", 0.09, (-0.02, 0.17), BRIGHT, rot=(Q, 0, 0))


def key():
    k = town["key"]
    l, w, t = k["size"]
    with group("key", k["at"], k["faces"]):
        drum("key shaft", 0.13, (-0.25, 0.42), BRIGHT, rot=(0, Q, 0))
        drum("key collar", 0.20, (0.04, 0.14), BRASS, rot=(0, Q, 0))
        wing = []
        for s in (-1, 1):
            wing += [(0.62, s * 0.41, 0.33)]
        for x, y, r in wing:
            shape = circle(x, y, r, 48)
            plate("key wing", [shape, circle(x, y, 0.17, 40)], mid(t * 0.8), BRIGHT, 0.045, 4)
        plate("key heart", [rrect((0.32, 0.86), mid(0.34), 0.10)], mid(t * 0.8), BRIGHT, 0.045, 4)
    box("key block", (tray["x"][1] - 0.22, tray["x"][1] + 0.02), mid(0.7, k["at"][1]), (BASE, -0.17), BRASS, 0.03)


# ---------------------------------------------------------------- light and cameras


def light():
    plate("bench", [rrect((-60, 60), (-60, 60), 1)], (BASE - 0.6, BASE - 0.5), BENCH, 0.01)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 6.2
    sun.data.color = (1.0, 0.90, 0.75)
    sun.data.angle = math.radians(1.2)
    sun.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)
    # Two tall window panes. In the browser they are baked into the reflection picture.
    for at, size, power, rgb in (((-16, -10, 20), (7, 12), 1300, (0.92, 0.96, 1.0)), ((-20, 0, 20), (7, 12), 1300, (0.92, 0.96, 1.0)),
                                              ((6, 24, 16), (18, 6), 1500, (1.0, 0.93, 0.84))):
        lamp = bpy.data.lights.new("window", "AREA")
        lamp.shape = "RECTANGLE"
        lamp.size, lamp.size_y = size
        lamp.energy = power
        lamp.color = rgb
        thing = bpy.data.objects.new("window light", lamp)
        thing.visible_diffuse = False
        thing.location = at
        thing.rotation_euler = Vector(at).to_track_quat("Z", "Y").to_euler()
        scene.collection.objects.link(thing)
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    coord = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    tree.links.new(coord.outputs["Generated"], split.inputs[0])
    tree.links.new(split.outputs[2], ramp.inputs[0])
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = 0.0, (0.30, 0.27, 0.24, 1)
    stops[1].position, stops[1].color = 1.0, (0.58, 0.72, 0.95, 1)
    mid_stop = stops.new(0.35)
    mid_stop.color = (0.80, 0.80, 0.80, 1)
    tree.links.new(ramp.outputs[0], tree.nodes["Background"].inputs[0])
    tree.nodes["Background"].inputs[1].default_value = 0.62


def camera():
    eye = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(eye)
    eye.location = VIEW["at"]
    eye.rotation_euler = (Vector(VIEW["lookAt"]) - Vector(VIEW["at"])).to_track_quat("-Z", "Y").to_euler()
    eye.data.sensor_fit = "VERTICAL"
    eye.data.angle = math.radians(VIEW["fov"])
    eye.data.clip_end = 300
    scene.camera = eye
    r = scene.render
    r.resolution_x, r.resolution_y = VIEW["screen"]
    r.resolution_percentage = round(scale * 100)
    if crop:
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = crop[0], crop[2], 1 - crop[3], 1 - crop[1]


movement()
land()
rails()
buildings()
pads()
garden()
tram()
flour()
boat()
crate()
bridge()
crane()
mill()
signal()
key()
light()
camera()

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
scene.cycles.device = "GPU"
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 6
scene.cycles.sample_clamp_indirect = 6
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.view_settings.exposure = 0.0
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(Path(out).resolve())
bpy.ops.render.render(write_still=True)
