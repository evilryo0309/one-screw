"""The town cut and folded from white card. Every place comes from town/layout.json and one print-moment file.

blender --background --factory-startup --python town.py -- <out folder> <view>[@2x] ... [name=value] ...

moment=<file> seconds=<where the dial stands> crash=<name in CRASHES, or none> amber=<part> show another moment.
live=<file> writes the shapes for the browser instead, every part at rest. pack.mjs makes the model file from them.
bounces=0 leaves out all bounced light. measure=1 prints how large each part is on the screen, and renders nothing.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import live  # noqa: E402
import paper  # noqa: E402
from paper import (  # noqa: E402
    TAU, amber, arc, bare, box, circle, dark, drawn, eye, finer, flap, folded, glass, group, lacquer, page, painted, pleats, rect, red, ribbon,
    rings, round_rect, shade, sheet, solid, tracing, upright, white,
)

args = sys.argv[sys.argv.index("--") + 1 :]
options = dict(a.split("=") for a in args if "=" in a)
out, *shots = [a for a in args if "=" not in a] or [None]
paper.LIVE = "live" in options
town = json.loads((HERE.parent.parent / "town" / "layout.json").read_text("utf8"))
moment = json.loads((HERE / options.get("moment", "moment.json")).read_text("utf8"))
if paper.LIVE:
    moment = live.at_rest(moment)
    options["crash"] = "none"
views = json.loads((HERE / "views.json").read_text("utf8"))
SECONDS = float(options.get("seconds", 12.72))
# what drives (amber), what it hits (red), where they touch, and the cracks: way, length, width, bend
CRASHES = {
    "second-lift": ("tram", "flour", (-0.74, -0.52, 0), ((204, 2.3, 0.36, 0.07), (236, 1.75, 0.3, -0.06), (262, 2.0, 0.32, 0.06), (36, 2.1, 0.34, -0.07), (62, 1.6, 0.26, 0.05), (176, 2.0, 0.24, 0.06))),
    "low-crate": ("flour", "crate", (-1.25, 0.6, 0), ((250, 1.9, 0.34, 0.06), (205, 1.8, 0.32, -0.06), (300, 1.7, 0.3, 0.06), (335, 1.6, 0.3, -0.05), (25, 1.5, 0.26, 0.05))),
    "late-boat": ("boat", "bridge", (1.05, -0.75, town["canal"]["water"]), ((272, 2.3, 0.34, 0.06), (292, 1.7, 0.28, -0.05), (250, 1.2, 0.26, 0.05), (325, 0.95, 0.24, 0.03), (20, 0.9, 0.22, 0.03))),
}
AMBER, RED, HIT, CRACKS = CRASHES.get(options.get("crash", "second-lift"), (options.get("amber"), None, None, ()))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
random.seed(7)

canal, WATER = town["canal"], town["canal"]["water"]
WEST, EAST = canal["x"]
RAIL = 0.04
SLIT = 0.034


# ---------------------------------------------------------------- the page: ground, hill, canal, beach, sea


def wavy(t, seed):
    return 0.16 * math.sin(t * 0.55 + seed) + 0.08 * math.sin(t * 1.35 + seed * 2.1)


def beach(y, i):
    """The edge of one layer of the shore."""
    # in a low window the game's buttons and its line stand on the land that closes the bay
    out = min(max((y - 4.5) / 4.5, 0), 1)
    return 5.5 + i * 0.5 + wavy(y, 0.4 + i * 0.22) + 0.01 * max(0, y) ** 2 + 4.5 * out**2 * (3 - 2 * out)


LAYERS = 3
STEP = -WATER / LAYERS
for i in range(LAYERS):
    back = i * 0.045
    top = -i * STEP
    west = [(-60, -40), (WEST + back, -40), (WEST + back, 40), (-60, 40)]
    sheet(f"west bank {i}", west, thick=STEP, mat=page(), at=(0, 0, top - STEP))
    ys = [k * 0.25 for k in range(-60, 61)]
    shore = [(beach(y, i), y) for y in ys]
    sheet(f"east bank {i}", [(EAST - back, -15), *shore, (EAST - back, 15)], thick=STEP, mat=page(), at=(0, 0, top - STEP))
box("deep", (-60, 60), (-60, 60), (WATER - 0.3, WATER - 0.06))


def sea():
    """The same cuts as in the canal, in rows that swing with the shore and lie further apart out at sea."""
    cuts = []
    for row in range(8):
        for k in range(-13, 14):
            y0 = (k + (0.5 if row % 2 else 0)) * 1.24
            x0 = 7.6 + row * 0.6 + 0.03 * row**2
            line = [(x0 + 0.8 * wavy(y, 1.1), y, 0.026 * math.sin(math.pi * i / 10)) for i in range(11) for y in [y0 + 0.78 * (i / 10 - 0.5)]]
            cuts.append([(x - w, y) for x, y, w in line] + [(x + w, y) for x, y, w in line[-2:0:-1]])
    sheet("sea", rect(4.5, 60, -40, 40), cuts, thick=0.03, mat=page(), at=(0, 0, WATER - 0.03))


sea()


def lens(x, y, long, wide):
    n = 9
    side = [(wide / 2 * math.sin(math.pi * i / n), -long / 2 + long * i / n) for i in range(n + 1)]
    return [(x + a, y + b) for a, b in side] + [(x - a, y + b) for a, b in side[-2:0:-1]]


def water():
    """The canal is one sheet, slit in rows and pulled a little, so it opens in ripples along the stream."""
    slits = []
    for i in range(4):
        for k in range(-10, 11):
            swell = 0.5 + 0.5 * math.sin(k * 1.3 + i * 2.1)
            y = (k + (0.5 if i % 2 else 0)) * 1.05 + 0.2 * swell
            slits.append(lens(WEST + 0.27 + i * 0.32, y, 0.62 + 0.2 * swell, 0.028 + 0.03 * swell))
    sheet("canal", rect(WEST - 0.2, EAST + 0.2, -15, 15), slits, 0.03, at=(0, 0, WATER - 0.03))


water()


def hill(k):
    """The country behind the town, one contour higher at each step."""
    d = 0.72 * k
    # on the phone the game's buttons and its line stand on the wide step
    west = (0, 0.55, 1.1, 3.8, 4.6)[k]
    left = [(-7.15 - west + wavy(y, 1 + k * 0.3), y) for y in [-14 + 0.4 * i for i in range(43)]]
    bend = 0.85 + d * 0.65
    middle = -7.15 - west + bend
    corner = arc(middle, 3.3 + d * 0.35, bend, 180, 90, 14)
    back = [(x, 4.15 + d + wavy(x, 2.2 + k * 0.35) * 0.9) for x in [middle + 0.2 + 0.35 * i for i in range(1, 30)]]
    end = -0.75 - k * 0.42
    back = [p for p in back if p[0] < end - 0.9]
    turn = arc(end - 0.8, back[-1][1] + 0.8, 0.8, -90, 0, 10)
    return [(-40, -14), *left, *corner, *back, *turn, (end, 14), (-40, 14)]


for k in range(5):
    sheet(f"contour {k}", hill(k), thick=0.085, mat=page(), at=(0, 0, k * 0.085))


# ---------------------------------------------------------------- the ways, punched and folded

ring, line = town["tracks"]["ring"]["points"], town["tracks"]["tram"]["points"]
on_ring = lambda s, p: not (abs(p[0] + 1.1) < 0.1 and abs(p[1] + 0.8) < 0.5)  # noqa: E731
on_line = lambda s, p: not (abs(p[0] + 1.1) < 0.5 or WEST - 0.02 < p[0] < EAST + 0.02 and abs(p[1] + 0.8) < 0.1)  # noqa: E731
for name, points, keep in (("ring", ring, on_ring), ("line", line, on_line)):
    for side in (-1, 1):
        lo, hi = sorted((side * 0.225, side * 0.46))
        ribbon(f"{name} edge", points, lo, hi, 0, RAIL, keep=keep)
        lo, hi = sorted((side * 0.27, side * 0.335))
        ribbon(f"{name} rail", points, lo, hi, RAIL, 0.06, keep=keep)
    fine = finer(points, SLIT)
    # one step in ten is left out, and that gap is the slit
    ribbon(f"{name} ties", fine, -0.23, 0.23, 0, RAIL - 0.004, keep=lambda s, p, keep=keep: keep(s, p) and round(s / SLIT) % 10 != 5)
with group("diamond", (-1.1, -0.8, 0)):
    box("plate", (-0.5, 0.5), (-0.5, 0.5), (0, RAIL))
    for a in (0, 90):
        for side in (-0.3, 0.3):
            for x0, x1 in ((-0.5, -0.38), (-0.22, 0.22), (0.38, 0.5)):
                box("rail", (x0, x1), (side - 0.032, side + 0.032), (RAIL, RAIL + 0.06), rot=(0, 0, math.radians(a)))
for x, y, faces in ((-4.4, 3.42, 90), (4.2, 3.22, 90), (-3.82, -0.8, 180)):
    with group("stop", (x, y, 0), faces):
        upright("buffer", rect(-0.42, 0.42, 0, 0.3), [rect(-0.3, 0.3, 0.12, 0.2)], 0.05, at=(0, 0, 0), faces=90)


def print_plan():
    """What the plan says about itself: how far the crane reaches, where the houses go, which way is north, how long a metre is."""
    c = town["crane"]["at"]
    # only on dry land
    reach = circle(c[0], c[1], 2.824, 160)
    drawn([p for p in [*reach[20:], *reach[:21]] if p[0] < 0.5], dash=(0.12, 0.08))
    drawn(circle(c[0], c[1], 0.68, 40), closed=True)
    drawn(circle(*town["mill"]["at"][:2], 1.12, 60), dash=(0.09, 0.06), closed=True)
    for name, (x0, x1, y0, y1) in (("bakery", (-0.84, 0.96, -1.14, 1.14)), ("beach hotel", (-0.92, 0.92, -0.84, 0.86)), ("boat house", (-1.1, 0.74, -0.64, 0.64))):
        x, y, _ = next(b["at"] for b in town["buildings"] if b["id"] == name)
        drawn(rect(x + x0, x + x1, y + y0, y + y1), dash=(0.09, 0.06), closed=True)
    # the frame of the sheet, with a mark at every two metres
    south, west = -6.3, -11.0
    drawn([(west, south), (WEST - 0.35, south)], 0.03)
    drawn([(west, south - 0.32), (WEST - 0.35, south - 0.32)])
    for i in range(6):
        x = WEST - 0.35 - 2 * i
        drawn([(x, south), (x, south - 0.32)])
    # a scale of three metres
    x0, y0 = -2.85, -5.0
    for i in range(3):
        for k in (0, 1):
            drawn([(x0 + i, y0 + 0.05 * k), (x0 + i + 1, y0 + 0.05 * k)], 0.01)
        if i % 2 == 0:
            drawn([(x0 + i, y0 + 0.025), (x0 + i + 1, y0 + 0.025)], 0.05)
        drawn([(x0 + i, y0), (x0 + i, y0 + 0.12)], 0.01)
    drawn([(x0 + 3, y0), (x0 + 3, y0 + 0.12)], 0.01)
    # north
    cx, cy, r = -4.05, -5.2, 0.62
    drawn(circle(cx, cy, r, 60), closed=True)
    drawn(circle(cx, cy, r * 0.88, 60), 0.008, closed=True)
    for i in range(8):
        a = TAU * i / 8
        far, near = (r * 1.32 if i == 2 else r * 1.0) if i % 2 == 0 else r * 0.62, r * 0.17
        tip = (cx + far * math.cos(a), cy + far * math.sin(a))
        sides = [(cx + near * math.cos(a + q), cy + near * math.sin(a + q)) for q in (-TAU / 8, TAU / 8)]
        drawn([sides[0], tip, sides[1]], 0.01)
        drawn([(cx, cy), tip], 0.01)


print_plan()


GROUND = [o for o in bpy.data.objects if o.type == "MESH"]

# ---------------------------------------------------------------- houses

HOUSE = {b["id"]: b for b in town["buildings"]}


def tree(x, y, r, z=0.0, turn=20):
    """Two discs slotted into each other."""
    with group("tree", (x, y, z), turn):
        for a in (0, 90):
            upright("disc", circle(0, r + 0.14, r, 40), thick=0.03, faces=a)
        rings("stem", [(0.03, 0), (0.025, 0.2)], 8)


def wall(name, w, h, holes, at, faces, gable=0.0):
    top = [(w / 2, h), (0, h + gable), (-w / 2, h)] if gable else [(w / 2, h), (-w / 2, h)]
    return upright(name, [(-w / 2, 0), (w / 2, 0), *top], holes, 0.04, at=at, faces=faces)


def feet(x0, x1, y0, y1, z, along=(1, 1, 1, 1)):
    """The tabs that a standing box is glued to the page with. South, east, north and west."""
    for (x, y, long, turn), many in zip(((0.5 * (x0 + x1), y0, x1 - x0, 180), (x1, 0.5 * (y0 + y1), y1 - y0, 270), (0.5 * (x0 + x1), y1, x1 - x0, 0), (x0, 0.5 * (y0 + y1), y1 - y0, 90)), along):
        for i in range(many):
            off = (i + 0.5 - many / 2) * long / many
            a = math.radians(turn)
            flap("foot", long / many * 0.72, 0.085, (x + off * math.cos(a), y + off * math.sin(a), z), (0, 0, a))


def tabs(at, z):
    """How a card thing is held together: a tab of one sheet stands out of a slot in the next. Each is x, y and where it faces."""
    for x, y, turn in at:
        with group("tab", (x, y, z), turn):
            sheet("slot", rect(-0.115, 0.115, -0.03, 0.03), thick=0.003, mat=shade(), at=(0, 0, 0.0))
            box("tab", (-0.095, 0.095), (-0.017, 0.017), (0, 0.032))


def arch(x, w, y0, y1):
    return [(x - w / 2, y0), (x + w / 2, y0), *arc(x, y1 - w / 2, w / 2, 0, 180, 10)]


def plinth(x0, x1, y0, y1, r=0.08):
    sheet("plinth", round_rect(x0, x1, y0, y1, r), thick=0.03)


def curl(at, turns, r, tall, wide=0.09):
    """Smoke: a strip of paper drawn over a blade."""
    n = int(turns * 26)
    verts = []
    for i in range(n + 1):
        t = i / n
        a, q = t * turns * TAU, r * (0.35 + 0.65 * t)
        x, y, z = q * math.cos(a), q * math.sin(a), t * tall
        verts += [(x, y, z), (x, y, z + wide * (0.4 + 0.6 * math.sin(math.pi * min(1, t * 1.1))))]
    folded("curl", verts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], 0.016, at=at)


def bakery():
    with painted("ruled"), group("bakery", HOUSE["bakery"]["at"]):
        plinth(-0.7, 0.82, -1.0, 1.0)
        doors = [arch(x, 0.3, 0.0 if x == 0 else 0.28, 0.72) for x in (-0.52, 0, 0.52)]
        wall("east", 1.7, 0.95, doors, (0.55, 0, 0.03), 90)
        wall("west", 1.7, 0.95, [], (-0.55, 0, 0.03), 90)
        for y in (-0.85, 0.85):
            wall("end", 1.1, 0.95, [arch(-0.22, 0.24, 0.3, 0.72), arch(0.22, 0.24, 0.3, 0.72)], (0, y, 0.03), 0)
        box("room", (-0.5, 0.5), (-0.8, 0.8), (0.04, 0.8), glass())
        feet(-0.57, 0.57, -0.87, 0.87, 0.03, (1, 0, 1, 2))
        # three folds of roof, like an oven's three loaves
        roof = []
        for k in range(3):
            y = -0.93 + k * 0.62
            roof += [(y, 0.98), (y + 0.31, 1.4)]
        pleats("roof", [*roof, (0.93, 0.98)], (-0.64, 0.64), 0.045)
        for k in range(3):
            y = -0.62 + k * 0.62
            solid("gable", [(x, y + d, z) for x in (-0.55, 0.55) for d, z in ((-0.29, 0.97), (0.29, 0.97), (0, 1.36))],
                  [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], edge=0)
        rings("chimney", [(0.12, 0.9), (0.12, 1.85), (0.16, 1.85), (0.16, 1.93), (0.1, 1.93), (0.1, 1.7)], 20, smooth=40, at=(-0.3, 0.32, 0))
        curl((-0.3, 0.32, 1.9), 2.6, 0.2, 0.75)


def lantern(at, r, tall):
    """A globe of pleated tracing paper between two rings of card."""
    n, rows, verts = 24, 8, []
    for k in range(rows + 1):
        t = k / rows
        out = r * (0.42 + 0.58 * math.sin(math.pi * (0.12 + 0.76 * t))) * (1 if k % 2 else 0.93)
        verts += [(out * math.cos(TAU * i / n), out * math.sin(TAU * i / n), tall * t) for i in range(n)]
    solid("globe", verts, [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(rows) for i in range(n)], tracing(), at, edge=0)
    sheet("ring", circle(0, 0, r * 0.72, 24), [circle(0, 0, r * 0.3, 16)], 0.03, at=(at[0], at[1], at[2] + tall - 0.01))


def station():
    with painted("squared"), group("station", HOUSE["station"]["at"]):
        plinth(-0.9, 0.9, -0.46, 0.46)
        sheet("platform", round_rect(-0.82, 0.82, -0.36, 0.4, 0.05), thick=0.1)
        for x in (-0.6, 0.02, 0.6):
            for y in (-0.26, 0.28):
                box("post", (x - 0.02, x + 0.02), (y - 0.02, y + 0.02), (0.1, 0.8))
        box("pane", (-0.58, 0.0), (0.075, 0.085), (0.1, 0.6), glass())
        upright("back", rect(-0.6, 0.02, 0, 0.68), [arch(-0.42, 0.2, 0, 0.42), arch(-0.14, 0.2, 0.18, 0.42)], 0.03, at=(0, 0.05, 0.1))
        sheet("roof", round_rect(-0.78, 0.78, -0.42, 0.44, 0.05), [circle(0.32, 0.0, 0.27)], 0.045, at=(0, 0, 0.8))
        lantern((0.32, 0.0, 0.62), 0.22, 0.5)


def boat_house():
    with group("boat house", HOUSE["boat house"]["at"]):
        plinth(-0.75, 0.6, -0.5, 0.5)
        for k in range(7):
            half = [(0.42, 0), (0.4, 0.3), (0.31, 0.62), (0.16, 0.88), (0, 1.02)]
            outer = half + [(-x, z) for x, z in half[-2::-1]]
            inner = [(x * 0.74, z * 0.87) for x, z in half]
            inner = inner + [(-x, z) for x, z in inner[-2::-1]]
            upright("rib", outer + inner[::-1], thick=0.045, at=(-0.45 + k * 0.15, 0, 0.03), faces=90)
        box("ridge", (-0.5, 0.5), (-0.03, 0.03), (0.98, 1.06))
        sheet("slip", rect(-0.95, -0.4, -0.2, 0.2), [rect(-0.9 + i * 0.12, -0.84 + i * 0.12, -0.13, 0.13) for i in range(4)], 0.03, at=(0, 0, 0.03))


def light():
    with group("harbour light", HOUSE["harbour light"]["at"]):
        sheet("quay", circle(0, 0, 0.4), thick=0.06)
        sheet("step", circle(0, 0, 0.29), thick=0.05, at=(0, 0, 0.06))
        rings("tower", [(0.2, 0.1), (0.115, 1.0)], 10, turn=TAU / 20)
        with group("door", (0, 0, 0.11), 18):
            for z, h in ((0.05, 0.2), (0.42, 0.11), (0.68, 0.1)):
                for a in (-108, 0):
                    r = (0.2 - (z + h / 2) * 0.094) * math.cos(TAU / 20) + 0.002
                    with group("window", (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z), a + 90):
                        sheet("window", arch(0, 0.075, 0, h), thick=0.01, mat=glass(), rot=(math.radians(95), 0, 0))
        sheet("gallery", circle(0, 0, 0.23), thick=0.03, at=(0, 0, 1.0))
        rail = [(0.215 * math.cos(TAU * i / 40), 0.215 * math.sin(TAU * i / 40)) for i in range(40)]
        for x, y in rail[::4]:
            box("rod", (x - 0.007, x + 0.007), (y - 0.007, y + 0.007), (1.03, 1.12))
        rings("lamp", [(0.1, 1.03), (0.1, 1.24)], 10, glass())
        for i in range(10):
            box("fin", (0.085, 0.115), (-0.008, 0.008), (1.03, 1.24), rot=(0, 0, i * TAU / 10))
        verts = [(0, 0, 1.42)] + [(q * math.cos(TAU * i / 20), q * math.sin(TAU * i / 20), 1.23) for i, q in enumerate([0.17, 0.13] * 10)]
        folded("cap", verts, [(0, 1 + i, 1 + (i + 1) % 20) for i in range(20)], 0.016)


def hotel():
    with painted("squared"), group("beach hotel", HOUSE["beach hotel"]["at"]):
        plinth(-0.78, 0.78, -0.7, 0.72)
        floors = ((-0.6, 0.6, -0.55, 0.55, 0.0), (-0.6, 0.36, -0.36, 0.55, 0.34), (-0.6, 0.12, -0.17, 0.55, 0.68))
        for x0, x1, y0, y1, z in floors:
            z += 0.03
            sheet("slab", rect(x0 - 0.05, x1 + 0.07, y0 - 0.07, y1 + 0.03), thick=0.04, at=(0, 0, z + 0.3))
            box("rooms", (x0 + 0.08, x1 - 0.1), (y0 + 0.1, y1 - 0.02), (z, z + 0.3), shade())
            n = round((x1 - x0) / 0.2)
            for i in range(n + 1):
                x = x0 + (x1 - x0) * i / n
                box("fin", (x - 0.016, x + 0.016), (y0, y0 + 0.14), (z, z + 0.3))
            m = round((y1 - y0) / 0.2)
            for i in range(m + 1):
                y = y0 + (y1 - y0) * i / m
                box("fin", (x1 - 0.14, x1), (y - 0.016, y + 0.016), (z, z + 0.3))
            box("west", (x0, x0 + 0.04), (y0, y1), (z, z + 0.3))
            box("north", (x0, x1), (y1 - 0.04, y1), (z, z + 0.3))


# the three that wait for something, each with a lamp of its own
LAMPED = {}
for name, build in (("bakery", bakery), ("station", station), ("light", light)):
    before = set(bpy.data.objects)
    build()
    LAMPED[name] = set(bpy.data.objects) - before
boat_house()
hotel()


# ---------------------------------------------------------------- machines


def mill():
    m = town["mill"]
    with group("mill", m["at"]):
        sheet("terrace", circle(0, 0, 0.98, 8), thick=0.05)
        tabs([(0.83 * math.cos(TAU * (i + 0.5) / 8), 0.83 * math.sin(TAU * (i + 0.5) / 8), 45 * i + 112.5) for i in range(8)], 0.05)
        rings("tower", [(0.76, 0.05), (0.5, 2.3)], 8, turn=TAU / 16)
        rings("walk", [(0.72, 0.86), (0.86, 0.9), (0.86, 0.94), (0.7, 0.94)], 8, turn=TAU / 16)
        rings("cap", [(0.6, 2.3), (0.6, 2.38), (0.4, 2.72), (0.2, 2.93)], 8, turn=TAU / 16)
        for a in (-90, -45, 0, 45, 90, -135):
            for z, w, h in ((0.2, 0.13, 0.36), (1.2, 0.08, 0.26), (1.7, 0.07, 0.22)):
                r = (0.76 - (z + h / 2 - 0.05) / 2.25 * 0.26) * math.cos(TAU / 16)
                with group("window", (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z), a + 90):
                    sheet("window", arch(0, w * 2, 0, h), thick=0.012, mat=shade(), at=(0, 0.004, 0), rot=(math.radians(90 + 6.6), 0, 0))
                    # the piece cut out of the window still hangs on its fold
                    with group("flap", (0, 0, 0), rot=(math.radians(90 + 6.6), 0, 0)):
                        sheet("flap", arch(-w, w * 2, 0, h), thick=0.014, at=(0, 0, 0), rot=(0, math.radians(-118), 0))
        eye((0, 0, 2.93), r=0.2)
    with group("hub", m["hub"], m["faces"]):
        rings("axle", [(0.075, -0.45), (0.075, 0.1), (0.12, 0.1), (0.12, 0.16)], 16, smooth=40, rot=(0, math.pi / 2, 0))
        for q in range(4):
            with group("sail", rot=(math.radians(moment["mill"]["turned"] + 90 * q), 0, 0)):
                # local y runs out along the arm, z across it: stand the card up in that plane, with a small twist
                with group("cloth", (0.04, 0, 0), rot=(math.pi / 2, 0, math.pi / 2)):
                    holes = [rect(0.35 + 0.245 * i, 0.35 + 0.245 * i + 0.195, 0.06 + 0.2 * j, 0.06 + 0.2 * j + 0.155) for i in range(4) for j in range(2)]
                    sheet("sail", rect(0.3, 1.35, 0.0, 0.46), holes, 0.03, rot=(math.radians(-9), 0, 0))
                box("arm", (0, 0.05), (0, 1.35), (-0.035, 0.035))


def truss(length, tall, n, margin=0.035):
    """Triangles cut out of a strip."""
    holes, w = [], (length - 2 * margin) / n
    for i in range(n):
        x0, x1 = margin + i * w, margin + (i + 1) * w
        a, b, c = margin, tall - margin, (x0 + x1) / 2
        g = 0.02
        holes.append([(x0 + g, a), (x1 - g, a), (c, b)] if i % 2 == 0 else [(x0 + g, b), (c, a), (x1 - g, b)])
    return holes


def crane():
    c = town["crane"]
    faces = moment["crane"]["faces"]
    reach = 2.824
    with group("crane", c["at"]):
        sheet("base", circle(0, 0, 0.56), thick=0.06)
        box("cab", (-0.36, 0.36), (-0.36, 0.36), (0.06, 0.42))
        sheet("step", rect(-0.42, 0.42, -0.42, 0.42), thick=0.04, at=(0, 0, 0.42))
        tabs([(0, -0.31, 0), (0, 0.31, 0), (0.31, 0, 90), (-0.31, 0, 90)], 0.46)
        # The hole is on a tongue beside the cab. On top of the arm it was too near the signal's for a finger.
        with group("tongue", (0, 0, 0), 30):
            sheet("tongue", round_rect(0.36, 0.84, -0.22, 0.22, 0.08, 6), thick=0.04, at=(0, 0, 0.42))
            box("prop", (0.72, 0.76), (-0.12, 0.12), (0, 0.42))
            eye((0.62, 0, 0.46), r=0.2)
        for a in range(4):
            with group("leg", (0, 0, 0.46), 90 * a):
                upright("side", rect(0, 1.8, -0.19, 0.19), [[(x, y - 0.19) for x, y in h] for h in truss(1.8, 0.38, 5)], 0.04, at=(0, 0, 0)).parent.rotation_euler = (0, -math.pi / 2, 0)
                # the outline ran along x; the turn above stands it up, and this moves it out to its side
                bpy.context.scene.collection.objects[-1].location.y = 0.19
    with group("arm", c["at"], faces):
        rings("table", [(0.3, 2.24), (0.3, 2.3)], 24, smooth=40)
        for side in (-0.13, 0.13):
            upright("jib", rect(0, reach + 0.62, 0, 0.26), truss(reach + 0.62, 0.26, 13), 0.035, at=(-0.6, side, 2.3))
        sheet("top", rect(-0.6, reach, -0.15, 0.15), [rect(x, x + 0.2, -0.07, 0.07) for x in [0.36 + 0.3 * i for i in range(8)]], 0.03, at=(0, 0, 2.56))
        box("weight", (-0.86, -0.5), (-0.2, 0.2), (2.14, 2.62))
        trolley = math.hypot(1.3 + 1.4, 2.54 - 2.9)
        box("trolley", (trolley - 0.12, trolley + 0.12), (-0.18, 0.18), (2.2, 2.29))
        rings("rope", [(0.014, 1.75), (0.014, 2.2)], 6)
        with group("hook", (trolley, 0, 0)):
            rings("rope", [(0.014, 1.75), (0.014, 2.2)], 6)
            rings("hook", [(0.09, 1.6), (0.09, 1.75)], 16, smooth=40)


def crate():
    with group("crate", moment["crane"]["crate"]):
        box("crate", (-0.28, 0.28), (-0.28, 0.28), (0.0, 0.46))
        for a in (0, 90):
            sheet("band", rect(-0.3, 0.3, -0.045, 0.045), thick=0.02, at=(0, 0, 0.46), rot=(0, 0, math.radians(a)))
            for s in (-1, 1):
                box("strap", (-0.045, 0.045), (s * 0.28, s * 0.3), (0, 0.47), rot=(0, 0, math.radians(a)))


def signal():
    s = town["signal"]
    with group("signal", s["at"]):
        sheet("foot", circle(0, 0, 0.24), thick=0.05)
        rings("post", [(0.06, 0), (0.045, 2.2)], 12, smooth=40)
        # The hole is on a bracket half way up. On top of the mast it was too near the flour cart's for a finger, and
        # nearer to the mast the crane hides it.
        with group("bracket", (0, 0, 1.05), 11):
            sheet("bracket", [(0.02, -0.08), *arc(0.7, 0, 0.21, -120, 120, 24), (0.02, 0.08)], thick=0.04, at=(0, 0, -0.04))
            upright("gusset", [(0.04, -0.62), (0.04, -0.04), (0.62, -0.04)], [[(0.09, -0.46), (0.09, -0.09), (0.46, -0.09)]], 0.04)
            eye((0.7, 0, 0), r=0.17)
    with group("arm", next(b["at"] for b in moment["boxes"] if b["piece"] == "arm"), s["faces"]):
        with group("tilt", rot=(0, -math.radians(moment["signal"]), 0)):
            outline = [(-0.16, -0.1), (0.62, -0.1), (0.62, -0.26), (1.1, 0), (0.62, 0.26), (0.62, 0.1), (-0.16, 0.1)]
            upright("arm", outline, [circle(0.68, 0, 0.07, 24)], 0.04)


def bridge():
    b = town["bridge"]
    x, y, _ = b["hinge"]
    x0, x1 = b["deck"]["x"]
    opened = moment["bridge"]
    with group("bridge", (x, y, 0)):
        for side in (-0.65, 0.65):
            upright("post", [(-0.5, 0), (0.12, 0), (0.12, 1.27), (-0.12, 1.27)], [[(-0.28, 0.13), (-0.03, 0.13), (-0.03, 0.8)]], 0.09, at=(0, side, 0))
        # one screw, one hole
        eye((0, 0.65, 1.27), r=0.17)
        with group("leaf", rot=(0, -math.radians(opened), 0)):
            long = x1 - x0
            slots = [rect(0.1 + i * 0.26, 0.1 + i * 0.26 + 0.13, -0.24, 0.24) for i in range(6)]
            sheet("deck", rect(0, long, -0.6, 0.6), slots, 0.06, at=(0, 0, -0.03))
            for s in (-0.3, 0.3):
                box("rail", (0, long), (s - 0.032, s + 0.032), (0.03, 0.115))
            for s in (-0.6, 0.6):
                upright("girder", rect(0, long, -0.12, 0.13), truss_at(long, 0.25, 7, -0.12), 0.03, at=(0, s, 0))


def truss_at(length, tall, n, y):
    return [[(a, b + y) for a, b in h] for h in truss(length, tall, n)]


def tram():
    t, mat = moment["tram"], white()
    with group("tram", (*t["at"][:2], RAIL + 0.03), t["faces"]):
        plan = lambda g, r: round_rect(-0.98 + g, 0.98 - g, -0.48 + g, 0.48 - g, r, 10)  # noqa: E731
        sheet("skirt", plan(0.05, 0.3), thick=0.12, mat=mat, at=(0, 0, 0.03))
        sheet("tub", plan(0, 0.34), [plan(0.05, 0.3)], 0.36, mat, at=(0, 0, 0.12), edge=0.01)
        sheet("floor", plan(0.03, 0.3), thick=0.03, mat=mat, at=(0, 0, 0.16))
        for x in (-0.72, -0.36, 0, 0.36, 0.72):
            for y in (-0.455, 0.455):
                w = 0.05
                if abs(x) > 0.7:
                    y *= 0.97
                box("post", (x - w / 2, x + w / 2), (y - 0.02, y + 0.02), (0.46, 0.84), mat)
        for x in (-0.945, 0.945):
            for y in (-0.14, 0.14):
                box("post", (x - 0.02, x + 0.02), (y - 0.025, y + 0.025), (0.46, 0.84), mat)
        for x in (-0.55, -0.18, 0.18, 0.55):
            box("seat", (x - 0.03, x + 0.03), (-0.36, 0.36), (0.18, 0.62), mat)
        sheet("roof", plan(-0.03, 0.36), thick=0.07, mat=mat, at=(0, 0, 0.83), edge=0.012)
        tabs([(x, y, 0) for x in (-0.54, 0, 0.54) for y in (-0.38, 0.38)], 0.9)
        slots = [rect(x - 0.09, x + 0.09, -0.12, 0.12) for x in (-0.5, 0.5)]
        sheet("light", round_rect(-0.68, 0.68, -0.24, 0.24, 0.2), [*slots, circle(0, 0, 0.11, 32)], 0.1, mat, at=(0, 0, 0.9), edge=0.01)
        sheet("hole", circle(0, 0, 0.14, 32), thick=0.008, mat=dark(), at=(0, 0, 0.9))


def flour():
    t = moment["flour"]
    with group("flour", (*t["at"][:2], RAIL + 0.03), t["faces"]):
        box("frame", (-0.72, 0.72), (-0.3, 0.3), (0.05, 0.14))
        for x in (-0.45, 0.45):
            for y in (-0.3, 0.3):
                rings("wheel", [(0.13, -0.025), (0.13, 0.025)], 20, smooth=40, at=(x, y, 0.14), rot=(math.pi / 2, 0, 0))
        lo, hi = ((0.55, 0.27), 0.16), ((0.8, 0.48), 0.52)
        verts = [(sx * a, sy * b, z) for (a, b), z in (lo, hi) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        folded("tub", verts, [(0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 0.04)
        profile = ((0.27, 0.1), (0.37, 0.2), (0.41, 0.36), (0.38, 0.53), (0.26, 0.67), (0.11, 0.765), (0.11, 0.8), (0.165, 0.885), (0.13, 0.9))
        verts, sides = [], 16
        for k, (r, z) in enumerate(profile):
            for i in range(sides):
                gather = 1 + (0.0, 0.02, 0.025, 0.04, 0.07, 0.1, 0.1, 0.1, 0.1)[k] * (1 if i % 2 else -1)
                a = TAU * i / sides
                verts.append((-0.3 + r * gather * math.cos(a) * 1.08, r * gather * math.sin(a), z))
        faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(len(profile) - 1) for i in range(sides)]
        folded("sack", verts, faces, 0.02, bare())
        rings("string", [(0.135, 0.755), (0.135, 0.8)], 12, at=(-0.3, 0, 0))
        sheet("deck", rect(0.18, 0.74, -0.4, 0.4), thick=0.04, at=(0, 0, 0.48))
        tabs([(0.46, -0.32, 0), (0.46, 0.32, 0)], 0.52)
        eye((0.36, 0.0, 0.52), r=0.17)


def boat():
    t = moment["boat"]
    with group("boat", (t["at"][0], t["at"][1], WATER), t["faces"]):
        # the boat every child can fold: two pointed sides, and the peak of the hat it was before
        n = 12
        for side in (-1, 1):
            verts = []
            for i in range(n + 1):
                u = -1 + 2 * i / n
                bow = 1 - abs(u) ** 1.7
                sheer = 0.44 + 0.26 * abs(u) ** 1.6
                verts += [(u * 0.62, side * 0.3 * bow, 0.0), (u * 0.89, side * 0.46 * bow, sheer)]
            folded("side", verts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], 0.03)
        deck = []
        for side in (1, -1):
            for i in range(n + 1):
                u = side * (-1 + 2 * i / n)
                deck.append((u * 0.78, side * 0.385 * (1 - abs(u) ** 1.7)))
        sheet("deck", [p for i, p in enumerate(deck) if i not in (n, 2 * n + 1)], thick=0.03, at=(0, 0, 0.28))
        for side in (-1, 1):
            folded("peak", [(-0.06, side * 0.2, 0.3), (0.76, side * 0.1, 0.42), (0.36, 0.0, 1.08)], [(0, 1, 2)], 0.028)
        eye((0.36, 0, 1.07), r=0.14)


BUILDS = {"mill": [mill], "crane": [crane], "crate": [crate], "signal": [signal], "bridge": [bridge], "tram": [tram], "flour": [flour], "boat": [boat]}
# how the two things stand once they have run into each other: about the point where they touch
KNOCK = {"amber": (0, 4, 5), "red": (-9, 7, 13)}
made = {}
for part, builds in BUILDS.items():
    colour = "amber" if part == AMBER else "red" if part == RED else "cream"
    before = set(bpy.data.objects)
    with painted(colour):
        for build in builds:
            build()
    made[part] = set(bpy.data.objects) - before
    if HIT and colour in KNOCK and part != "bridge":
        with group(f"{part} knocked", (*HIT[:2], 0.1), rot=tuple(map(math.radians, KNOCK[colour]))) as push:
            pass
        bpy.context.view_layer.update()
        for thing in made[part]:
            if thing.parent is None:
                thing.parent = push
                thing.location = thing.location - push.location


# ---------------------------------------------------------------- trees, people, sunshades


def person(x, y, faces=0.0, tall=0.42, z=0.0, extra=None):
    """One small figure cut out of card. The sun draws the rest of it."""
    with group("person", (x, y, z), faces):
        s = tall / 0.36
        half = [(0.03, 0), (0.035, 0.12), (0.075, 0.13), (0.055, 0.25), (0.03, 0.275), (0.045, 0.3), (0.045, 0.33), (0.025, 0.355)]
        outline = [(a * s, b * s) for a, b in half] + [(-a * s, b * s) for a, b in half[::-1]]
        upright("person", outline, thick=0.022)
        if extra:
            extra(s)


def shade_from_sun(x, y, r=0.32, tilt=(8, -10)):
    with group("sunshade", (x, y, 0), rot=(math.radians(tilt[0]), math.radians(tilt[1]), 0)):
        rings("pole", [(0.016, 0), (0.016, 0.5)], 8)
        verts = [(0, 0, 0.62)]
        for i in range(16):
            a = TAU * i / 16
            verts.append((r * math.cos(a), r * math.sin(a), 0.44 if i % 2 else 0.47))
        folded("shade", verts, [(0, 1 + i, 1 + (i + 1) % 16) for i in range(16)], 0.016)


for x, y, r in ((-3.0, 0.35, 0.34), (3.0, 0.75, 0.34), (-6.1, -2.75, 0.34), (3.35, 5.5, 0.5), (4.35, 5.05, 0.36)):
    tree(x, y, r, turn=random.uniform(0, 80))
for x, y, r, k in ((-4.1, 5.05, 0.5, 1), (-3.2, 5.2, 0.66, 1), (-7.3, 0.4, 0.42, 0), (-7.3, -2.5, 0.36, 0)):
    tree(x, y, r, 0.085 * (k + 1), random.uniform(0, 80))
for x, y, f in ((-3.6, -1.6, 40), (-3.38, -1.72, 60), (-0.45, -2.75, 45), (-4.98, -0.45, 50), (3.35, -1.95, 30), (5.1, 1.2, 50), (5.3, 1.35, 35)):
    person(x, y, f, 0.42 + random.uniform(-0.05, 0.03))
for x, y, tilt in ((5.2, 2.85, (8, -10)), (5.55, 1.95, (-6, 9))):
    shade_from_sun(x, y, tilt=tilt)


# ---------------------------------------------------------------- the crash: the page tears, and it is red below


def crack(way, long, wide, bend):
    """One tear that runs out from the crash. Its two sides, from the wide end to the point."""
    n = max(4, round(long / 0.13))
    left, right = [], []
    a = math.radians(way)
    for i in range(n + 1):
        t = i / n
        r = 0.1 + t * long
        off = bend * math.sin(math.pi * t) + (0.022 if i % 2 else -0.022) * (1 - t)
        half = wide / 2 * (1 - t) ** 0.75 * random.uniform(0.8, 1.2)
        c, q = math.cos(a), math.sin(a)
        left.append((r * c - (off + half) * q, r * q + (off + half) * c))
        right.append((r * c - (off - half) * q, r * q + (off - half) * c))
    return left, right


def lip(side, out, level):
    """The torn edge stands up and curls back."""
    n = len(side) - 1
    verts, faces = [], []
    for i, (x, y) in enumerate(side):
        ox, oy = out[i][0] - x, out[i][1] - y
        size = math.hypot(ox, oy)
        d = min(0.085, 0.3 * size) * random.uniform(0.75, 1.15)
        ox, oy = (-ox / size * d, -oy / size * d) if size > 1e-6 else (0, 0)
        verts += [(x, y, level), (x + ox * 0.5, y + oy * 0.5, level + d * 0.75), (x + ox * 1.2, y + oy * 1.2, level + d * 0.95)]
        if i:
            j, k = 3 * (i - 1), 3 * i
            faces += [(j, k, k + 1, j + 1), (j + 1, k + 1, k + 2, j + 2)]
    folded("lip", verts, faces, 0.012, bare())


def tear(x, y, level, ground):
    """Slits, like the water and the sleepers, but these were not cut on purpose."""
    prisms = []
    for way, long, wide, bend in CRACKS:
        left, right = crack(way, long, wide, bend)
        outline = [(x + a, y + b) for a, b in [*left, *right[-2::-1]]]
        sheet("red below", outline, thick=0.05, mat=red(), at=(0, 0, level - 0.062), edge=0.001)
        prisms.append(sheet("cutter", outline, thick=0.6, mat=red(), at=(0, 0, level - 0.05), edge=0.001))
        with group("lips", (x, y, 0)):
            lip(left, right, level)
            lip(right, left, level)
    bpy.context.view_layer.update()
    lo, hi = level - 0.02, level + 0.15
    for thing in ground:
        corners = [thing.matrix_world @ Vector(c) for c in thing.bound_box]
        if max(c.z for c in corners) < lo or min(c.z for c in corners) > hi:
            continue
        for prism in prisms:
            near = [prism.matrix_world @ Vector(c) for c in prism.bound_box]
            if all(min(c[i] for c in corners) < max(c[i] for c in near) and max(c[i] for c in corners) > min(c[i] for c in near) for i in (0, 1)):
                cut = thing.modifiers.new("torn", "BOOLEAN")
                cut.operation, cut.object, cut.solver, cut.use_hole_tolerant = "DIFFERENCE", prism, "EXACT", True
    for prism in prisms:
        prism.hide_render = True


if HIT:
    tear(*HIT, GROUND)


# ---------------------------------------------------------------- the dial, the screw and the sun


def screw():
    """The one thing here that is not paper."""
    n, tall, pitch = 24 if paper.LIVE else 40, 0.86, 0.115
    verts, faces = [], []
    rows = int(tall / pitch * (10 if paper.LIVE else 14))
    for k in range(rows + 1):
        z = tall * k / rows
        point = min(1.0, 0.12 + z / 0.26)
        for i in range(n):
            a = i / n
            f = (z / pitch - a) % 1.0
            crest = max(0.0, 1 - abs(f - 0.5) / 0.32)
            r = 0.082 * point + 0.052 * crest * min(1, 0.4 + point) * (1 if z < 0.7 else max(0, 1 - (z - 0.7) / 0.04))
            verts.append((r * math.cos(TAU * a), r * math.sin(TAU * a), z))
    for k in range(rows):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, k * n + n + j, k * n + n + i))
    solid("thread", verts, faces, lacquer(), edge=0, smooth=50)
    rings("neck", [(0.085, tall - 0.12), (0.1, tall - 0.02), (0.25, tall + 0.06), (0.25, tall + 0.1)], 48, lacquer(), smooth=30)
    for side in (0, 180):
        half = arc(0, 0, 0.25, 12, 168, 30)
        sheet("head", half, thick=0.09, mat=lacquer(), at=(0, 0, tall + 0.09), rot=(0, 0, math.radians(side + 25)), edge=0.02)


def band(r0, r1, a0, a1, jag=(0.0, 0.0), n=60):
    """A strip of a ring between two angles. A torn end has teeth."""
    teeth = [(r0 + (r1 - r0) * i / 6, (0.5 if i % 2 else -0.5) * 1.0) for i in range(7)]
    out = [(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    end = [(r, a1 + k * jag[1]) for r, k in teeth[::-1]]
    back = [(r0, a1 + (a0 - a1) * i / n) for i in range(n + 1)]
    start = [(r, a0 + k * jag[0]) for r, k in teeth]
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in [*out, *end[1:-1], *back, *start[1:-1]]]


def dial(at, up, scale, start, sweep):
    """A folding fan on the screw. It opens one pleat for each second, and the screw's shadow lies on its last edge."""
    total = town["clock"]["seconds"]
    angle = lambda t: start - sweep * t / total  # noqa: E731
    spot = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))  # noqa: E731
    now = angle(SECONDS)
    with group("dial", at, up, scale=scale):
        # the card it lies on
        rim = [spot(1.16, start + 5 - (sweep + 10) * i / 70) for i in range(71)]
        a0, a1 = start + 5 + 90, start - sweep - 5 - 90
        knob = [spot(0.24, a1 - (a1 + 360 - a0) * i / 30) for i in range(31)]
        sheet("card", [*rim, *knob], thick=0.022, mat=page())
        ends = [(start + 3, now), (now - 5, start - sweep - 3)] if HIT else [(start + 3, start - sweep - 3)]
        for i, (b0, b1) in enumerate(ends):
            slits = []
            for t in range(total + 1):
                a = angle(t)
                if not b1 + 3 < a < b0 - 1.5:
                    continue
                (r0, r1, w) = (1.03, 1.1, 0.011) if t % 5 == 0 else (1.05, 1.09, 0.006)
                u, v = spot(1, a)
                slits.append([(r * u - q * v, r * v + q * u) for r, q in ((r0, -w), (r1, -w), (r1, w), (r0, w))])
            torn = (3.2 if i == 1 else 0, 3.2 if HIT and i == 0 else 0)
            # the seconds that never came lie loose
            loose = {"at": (*spot(0.045, now - 40), 0.03), "rot": (0, 0, math.radians(-2.5))} if i == 1 else {"at": (0, 0, 0.022)}
            sheet("scale", band(1.015, 1.14, b0, b1, torn), slits, 0.03, edge=0.002, **loose)
        if HIT:
            sheet("red below", band(1.02, 1.135, now + 3, now - 13, (3, 3), 12), thick=0.012, mat=red(), at=(0, 0, 0.022), edge=0.001)
        count = max(1, round(SECONDS)) * 2
        inner, lo, hi = 0.13, 0.035, 0.105
        verts = []
        for i in range(count + 1):
            a = start + (now - start) * i / count
            z = hi if i % 2 else lo
            verts += [(*spot(inner, a), 0.05 + (z - 0.05) * 0.2), (*spot(0.985, a), z)]
        folded("fan", verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(count)], 0.007, amber())
        rings("hub", [(0.15, 0.022), (0.15, 0.1), (0.13, 0.12)], 40, amber(), smooth=40)
        with group("screw", (0, 0, 0.08), rot=(math.radians(-SCREW_LEANS), 0, 0), scale=SCREW):
            screw()


def look_from(view):
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    camera.location = view["at"]
    camera.rotation_euler = (Vector(view["lookAt"]) - Vector(view["at"])).to_track_quat("-Z", "Y").to_euler()
    camera.data.sensor_fit = "VERTICAL"
    camera.data.angle = math.radians(view["fov"])
    camera.data.clip_start, camera.data.clip_end = 10, 400
    return camera


def box_of(part, things, camera):
    """How large the part itself is on the screen, in CSS pixels. The camera check knows only plain boxes."""
    bpy.context.view_layer.update()
    seen = []
    graph = bpy.context.evaluated_depsgraph_get()
    for thing in things:
        if thing.type == "MESH":
            data = thing.evaluated_get(graph)
            seen += [world_to_camera_view(scene, camera, data.matrix_world @ v.co) for v in data.data.vertices]
    wide, tall = (max(c[i] for c in seen) - min(c[i] for c in seen) for i in (0, 1))
    print(f"{part:7} {wide * scene.render.resolution_x:4.0f} x {tall * scene.render.resolution_y:4.0f} px")


def on_page(view, x, y, z):
    """The point of the level z that a pixel shows."""
    eye_at = Vector(view["at"])
    ahead = (Vector(view["lookAt"]) - eye_at).normalized()
    right = ahead.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(ahead)
    scale = view["screen"][1] / 2 / math.tan(math.radians(view["fov"]) / 2)
    ray = ahead + right * ((x - view["screen"][0] / 2) / scale) + up * ((view["screen"][1] / 2 - y) / scale)
    return eye_at + ray * ((z - eye_at.z) / ray.z)


# where the dial lies on each screen: its pin in pixels, its size, the way of the shadow at 0 s, and how far it turns
DIAL = {"phone": (195, 664, 2.87, -13, 154), "desktop": (1203, 486, 1.73, -73, 100)}
SUN_HEIGHT = float(options.get("sun", 27))
SCREW, SCREW_LEANS = 0.6, 14


def shadow_way(hand):
    """The screw leans back a little, so its shadow is not quite where the sun points. This is where the sun must point."""
    lean = math.radians(SCREW_LEANS)
    long = math.cos(lean) / math.tan(math.radians(SUN_HEIGHT))
    return hand - math.degrees(math.asin(math.sin(lean) * math.cos(math.radians(hand)) / long))


def light_up(up, start, sweep):
    """One sun. It goes round with the dial and never comes to the viewer's side, so each front stays in shade."""
    hand = start - sweep * SECONDS / town["clock"]["seconds"]
    assert -178 < hand < -2, "the sun is on the viewer's side"
    shadow = math.radians(up + shadow_way(hand))
    high = math.radians(SUN_HEIGHT)
    to = Vector((math.cos(shadow) * math.cos(high), math.sin(shadow) * math.cos(high), -math.sin(high)))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.rotation_euler = to.to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = float(options.get("power", 4.85))
    sun.data.angle = math.radians(0.9)
    sun.data.color = (1.0, 0.975, 0.94)
    scene.collection.objects.link(sun)
    return sun


world = scene.world = bpy.data.worlds.new("sky")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.80, 0.90, 1.0, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = float(options.get("sky", 0.3))

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
scene.cycles.samples = int(options.get("samples", 96))
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = int(options.get("bounces", 6))
scene.cycles.sample_clamp_indirect = 4
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = float(options.get("exposure", 0))
scene.render.image_settings.file_format = "PNG"

if paper.LIVE:
    town_things = set().union(*made.values())
    before = set(bpy.data.objects)
    screw()
    made["screw"] = set(bpy.data.objects) - before
    made["ground"] = set(GROUND)
    made |= LAMPED
    made["houses"] = before - town_things - made["ground"].union(*LAMPED.values())
    live.write(options["live"], made)
    sys.exit()

for shot in shots:
    name, _, factor = shot.partition("@")
    view = views[name]
    before = set(bpy.data.objects)
    up = 90 if name == "phone" else 0
    x, y, size, start, sweep = DIAL[name]
    dial(on_page(view, x, y, 0.02), up, size, start, sweep)
    light_up(up, start, sweep)
    scene.camera = look_from(view)
    scene.render.resolution_x, scene.render.resolution_y = view["screen"]
    scene.render.resolution_percentage = int(float(factor.rstrip("x") or 1) * 100)
    scene.render.filepath = str(Path(out).resolve() / f"{shot}.png")
    if "measure" in options:
        for part, things in made.items():
            box_of(part, things, scene.camera)
        continue
    bpy.ops.render.render(write_still=True)
    for thing in set(bpy.data.objects) - before:
        bpy.data.objects.remove(thing)
print("triangles", sum(len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.loop_triangles) or 0 for o in bpy.data.objects if o.type == "MESH"))
