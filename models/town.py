"""Every part of the tin town, folded from the printed sheets at the sizes in town/layout.json.

What stands still is built in its place. Each thing that moves is built round its own pivot, facing +x, and the page
puts it where the simulation says.
"""
import json
import math
from pathlib import Path

import bmesh
from mathutils import Matrix

from tin import BLUED, BRASS, STEEL, circle, cut, dense, drum, group, key, lacquer, loft, metal, panel, put, ring, rounded, tabs, thing, wheel, wire

HERE = Path(__file__).parent
TOWN = json.loads((HERE / "../town/layout.json").resolve().read_text("utf8"))
CREAM, RED, NAVY, YELLOW, ORANGE, INK = "#f4ead0", "#d62718", "#1c3563", "#f8b90f", "#ef7413", "#1f2536"
BLUE, BOTTLE, SLATE, SAGE, AMBER, HEM = "#1f66ba", "#1f5a43", "#8d9a9f", "#9db09a", "#f9a51a", "#e9c777"
KEY_FACES = 53  # only what drives has a key, and every key shows its flat side to both cameras


def enamel(colour, wear=1.0, gloss=0.22):
    return lacquer("enamel " + colour, colour=colour, wear=wear, gloss=gloss)


def printed(sheet, wear=1.0, **more):
    return lacquer("print " + sheet, sheet, wear=wear, **more)


def tray():
    (x0, x1), (y0, y1) = TOWN["tray"]["x"], TOWN["tray"]["y"]
    low, r = TOWN["tray"]["z"][0], TOWN["tray"]["corner"]
    c0, c1 = TOWN["canal"]["x"]
    top, side = printed("tray", 0.6, emboss=0.03, ripple=0.10, gloss=0.30), printed("apron", 1.0, emboss=0.03)
    trim, stone = enamel(HEM, 0.7), printed("quay", 0.7)
    tops = []

    def bank(name, corners, inner):
        def outline(inset):
            pts = []
            for (cx, cy), a0, round_ in corners:
                rr = (r if round_ else 0.012) - (inset if round_ else 0)
                ox = cx + (-1 if a0 in (270, 0) else 1) * (r if round_ else 0.012)
                oy = cy + (-1 if a0 in (0, 90) else 1) * (r if round_ else 0.012)
                pts += [(ox + math.cos(math.radians(a0 + 90 * i / 12)) * rr, oy + math.sin(math.radians(a0 + 90 * i / 12)) * rr) for i in range(13)]
            return pts

        edge = outline(0)
        length = sum(math.dist(a, b) for a, b in zip(edge, edge[1:] + edge[:1]))
        rows = [(low + 0.05, edge), (-0.07, edge), (-0.02, outline(0.02)), (0, outline(0.07))]
        loft(name, rows, side, repeat=round(length), v=[0, 0.97, 0.99, 1])
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("print")
        face = bm.faces.new([bm.verts.new((*p, 0)) for p in outline(0.07)])
        for loop in face.loops:
            loop[uv].uv = ((loop.vert.co.x - x0) / (x1 - x0), (loop.vert.co.y - y0) / (y1 - y0))
        tops.append(thing(name + " top", bm, top))
        wire(name + " foot", [(p[0], p[1], low + 0.055) for p in outline(-0.03)], 0.055, trim, closed=True)
        lip = [(p[0], p[1], 0.012) for p in outline(0.045) if abs(p[0] - inner) > 0.2]
        lip += [(inner, y0 + 0.045, 0.012), (inner, y1 - 0.045, 0.012)]
        around = lambda p: math.atan2(p[1] - (y0 + y1) / 2, p[0] - inner)
        lip.sort(key=lambda p: around(p) % (2 * math.pi) if inner == c0 else around(p))
        wire(name + " lip", lip, 0.045, trim)

    bank("west", [((x0, y0), 180, True), ((c0, y0), 270, False), ((c0, y1), 0, False), ((x0, y1), 90, True)], c0)
    bank("east", [((c1, y0), 180, False), ((x1, y0), 270, True), ((x1, y1), 0, True), ((c1, y1), 90, False)], c1)

    # the canal is one long sheet, folded down at both ends
    level = TOWN["canal"]["water"]
    path = [(y0 + 0.004, low + 0.06), (y0 + 0.008, level - 0.12), (y0 + 0.035, level - 0.03), (y0 + 0.11, level), (y1 - 0.11, level), (y1 - 0.035, level - 0.03), (y1 - 0.004, low + 0.06)]
    along = [0.0]
    for a, b in zip(path, path[1:]):
        along.append(along[-1] + math.dist(a, b))
    for name, part in (("water front", range(0, 3)), ("water top", range(3, 4)), ("water back", range(4, 6))):
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("print")
        rows = {i: [bm.verts.new((x, path[i][0], path[i][1])) for x in (c0, c1)] for i in range(part.start, part.stop + 1)}
        for i in part:
            f = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
            for loop, c in zip(f.loops, ((0, along[i]), (1, along[i]), (1, along[i + 1]), (0, along[i + 1]))):
                loop[uv].uv = (c[0], c[1] / along[-1])
        made = thing(name, bm, printed("water", 0.3, gloss=0.10, emboss=0.05, ripple=0.16), 60)
        if name == "water top":
            tops.append(made)
    for y in (y0 - 0.03, y1 + 0.03):
        wire("water foot", [(c0 - 0.05, y, low + 0.055), (c1 + 0.05, y, low + 0.055)], 0.055, trim)
    for x in (c0 - 0.005, c1 + 0.005):
        for y in (y0 - 0.005, y1 + 0.005):
            wire("bank hem", [(x, y, low + 0.06), (x, y, 0.02)], 0.045, trim)
    for name, x, a, b in (("quay west", c0 + 0.012, y0 + 0.02, y1 - 0.02), ("quay east", c1 - 0.012, y1 - 0.02, y0 + 0.02)):
        panel(name, [(x, a, level), (x, b, level), (x, b, -0.03), (x, a, -0.03)], stone, uvs=((0, 0), (3.45, 0), (3.45, 1), (0, 1)), back_too=False)
    for x in (c0 - 0.015, c1 + 0.015):
        for a, b in ((y0 - 0.01, -1.42), (-0.18, y1 + 0.01)):
            wire("quay edge", [(x, a, 0.015), (x, b, 0.015)], 0.034, enamel(CREAM, 1.4))
    return tops


def rails():
    c0, c1 = TOWN["canal"]["x"]
    steel = STEEL()
    for name, track in TOWN["tracks"].items():
        pts = track["points"]
        for side in (-0.3, 0.3):
            line = []
            for i, p in enumerate(pts):
                a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
                d = math.dist(a, b)
                line.append((p[0] - (b[1] - a[1]) / d * side, p[1] + (b[0] - a[0]) / d * side, 0.02))
            parts = [line] if name == "ring" else [[p for p in line if p[0] > c1 + 0.02], [p for p in line if p[0] < c0 - 0.02]]
            if name == "tram":
                parts[0].append((c1 + 0.015, *parts[0][-1][1:]))
                parts[1].insert(0, (c0 - 0.015, *parts[1][0][1:]))
            for part in parts:
                wire(name + " rail", thin(part), 0.034, steel, squash=1.25)
    for x, y, faces in ((4.2, 3.2, 90), (-3.8, -0.8, 180), (-4.4, 3.34, 90)):
        stop = group("stop", (x, y, 0), faces)
        plate = cut("buffer", rounded(0.86, 0.2, 0.05, 4), [], 0.05, printed("buffer", 1.2), 0.01)
        plate.parent = stop
        plate.rotation_euler = (math.radians(90), 0, math.radians(90))
        plate.location = (0, 0, 0.17)
        for s in (-0.3, 0.3):
            put(drum("post", 0.04, 0, 0.2, steel, 12), (-0.03, s, 0), parent=stop)


def thin(line, bend=math.radians(2)):
    """The same line without the points that a straight run does not need."""
    kept = [line[0]]
    for a, b, c in zip(line, line[1:], line[2:]):
        turn = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
        if abs(math.remainder(turn, 2 * math.pi)) > bend or math.dist(kept[-1], b) > 0.9:
            kept.append(b)
    return [*kept, line[-1]]


def house(name, tag, walls, ridge, hip=0.0, over=0.07, hem=CREAM):
    b = next(b for b in TOWN["buildings"] if b["id"] == name)
    l, w, _ = b["size"]
    home = group(name, b["at"], b["faces"])
    X, Y = l / 2, w / 2
    front, side, roof = printed(tag + "-front", 1.0), printed(tag + "-side", 1.0), printed(tag + "-roof", 1.0, emboss=0.03)
    shut = {"back_too": False}
    made = [
        panel("front", [(X, -Y, 0), (X, Y, 0), (X, Y, walls), (X, -Y, walls)], front, **shut),
        panel("back", [(-X, Y, 0), (-X, -Y, 0), (-X, -Y, walls), (-X, Y, walls)], front, **shut),
    ]
    for s in (-1, 1):
        a, c = (-X, X) if s < 0 else (X, -X)
        if hip:
            made.append(panel("side", [(a, s * Y, 0), (c, s * Y, 0), (c, s * Y, walls), (a, s * Y, walls)], side, **shut))
        else:
            made.append(panel("gable", [(a, s * Y, 0), (c, s * Y, 0), (c, s * Y, walls), (0, s * Y, ridge), (a, s * Y, walls)], side, uvs=((0, 0), (1, 0), (1, walls / ridge), (0.5, 1), (0, walls / ridge)), **shut))
    drop = over * (ridge - walls) / X
    e, g = X + over, Y + over
    for s in (-1, 1):
        lo, hi = -g * s, g * s
        k = (Y - hip) if hip else g
        inset = (g - k) / (2 * g)
        made.append(panel("roof", [(s * e, lo, walls - drop), (s * e, hi, walls - drop), (0, k * s, ridge + 0.02), (0, -k * s, ridge + 0.02)], roof, 0.03, uvs=((0, 0), (1, 0), (1 - inset, 1), (inset, 1))))
        if hip:
            made.append(panel("roof end", [(s * e, s * g, walls - drop), (-s * e, s * g, walls - drop), (0, s * k, ridge + 0.02)], roof, 0.03, uvs=((0.1, 0), (0.9, 0), (0.5, 1))))
        # the sheet is rolled under along the eaves
        made.append(wire("eave", [(s * e, -g, walls - drop - 0.012), (s * e, g, walls - drop - 0.012)], 0.024, enamel(hem, 1.6)))
    k = (Y - hip) if hip else g + 0.01
    made.append(wire("ridge", [(0, -k, ridge + 0.03), (0, k, ridge + 0.03)], 0.036, enamel(hem, 1.6)))
    if hip:
        for sx in (-1, 1):
            for sy in (-1, 1):
                made.append(wire("hip", [(0, sy * k, ridge + 0.03), (sx * e, sy * g, walls - drop + 0.012)], 0.026, enamel(hem, 1.6)))
    else:
        for sx in (-1, 1):
            for sy in (-1, 1):
                made.append(wire("verge", [(0, sy * g, ridge + 0.01), (sx * e, sy * g, walls - drop - 0.005)], 0.022, enamel(hem, 1.6)))
    spots = [((X, y, 0), 0) for y in (-w * 0.33, w * 0.33)] + [((-X, y, 0), 180) for y in (-w * 0.33, w * 0.33)]
    spots += [((x, s * Y, 0), s * 90) for x in (-l * 0.28, l * 0.28) for s in (-1, 1)]
    made.append(dense(tabs("tabs", spots, metal("bright tin", (0.80, 0.77, 0.70), 0.42, 0.25)), 0.4))
    for m in made:
        m.parent = home
    return home, (X, walls, ridge)


def pretzel(parent, at, tilt, r):
    """A pretzel stamped out of tin, lying on the bakery's roof."""
    baked = lacquer("pretzel", colour="#a85c1c", wear=0.6, gloss=0.2)
    bend = lambda p, q, u, v, t: tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p, q, u, v))
    half = [((0.42, -0.80), (-0.25, -0.35), (-1.45, 0.05), (-0.95, 0.70)), ((-0.95, 0.70), (-0.62, 1.12), (-0.12, 0.85), (0.0, 0.42))]
    pts = [bend(*c, i / 14) for c in half for i in range(15)][:-1]
    line = [(-x, y) for x, y in pts] + [(0.0, 0.42)] + pts[::-1]
    spot = group("pretzel", at, 0, 0, parent)
    spot.rotation_euler = (0, math.radians(tilt), 0)
    # y of the pretzel runs up the slope
    made = wire("pretzel", [(-y * r, x * r, 0.05 + 0.02 * math.cos(3 * x)) for x, y in line], r * 0.20, baked, sides=10)
    made.parent = spot


def buildings():
    bakery, (half, walls, ridge) = house("bakery", "bakery", 0.90, 1.34)
    pretzel(bakery, (half * 0.52, 0, walls + (ridge - walls) * 0.50 + 0.03), math.degrees(math.atan2(ridge - walls, half)), 0.28)
    stack = loft("chimney", [(0.95, rounded(0.24, 0.24, 0.02, 2)), (1.56, rounded(0.24, 0.24, 0.02, 2))], printed("chimney", 1.0), caps=(None, enamel(INK)))
    band = loft("chimney band", [(1.49, rounded(0.29, 0.29, 0.03, 2)), (1.57, rounded(0.29, 0.29, 0.03, 2))], enamel(CREAM, 1.4), caps=(None, enamel(INK)))
    for m in (stack, band):
        put(m, (-0.27, 0.52, 0), parent=bakery)
    house("station", "station", 0.60, 0.96)
    house("boat house", "boat-house", 0.52, 0.88)
    house("beach hotel", "hotel", 0.80, 1.04, hip=0.40, over=0.05)
    light = group("light", next(b for b in TOWN["buildings"] if b["id"] == "harbour light")["at"], -60)
    blue = enamel(BLUE, 1.3)
    loft("light base", [(0, ring(0.3)), (0.05, ring(0.3)), (0.07, ring(0.28))], enamel(CREAM), caps=(None, enamel(CREAM))).parent = light
    loft("light tower", [(0.06, ring(0.245)), (0.86, ring(0.165))], printed("light", 1.0)).parent = light
    loft("light deck", [(0.85, ring(0.17)), (0.87, ring(0.24)), (0.91, ring(0.24)), (0.92, ring(0.2))], enamel(CREAM, 1.4), caps=(None, enamel(CREAM))).parent = light
    loft("lamp", [(0.92, ring(0.12, 24)), (1.12, ring(0.12, 24))], enamel("#ffc04a", 0.2, 0.1)).parent = light
    for i in range(6):
        a = math.radians(60 * i)
        wire("bar", [(math.cos(a) * 0.125, math.sin(a) * 0.125, 0.92), (math.cos(a) * 0.125, math.sin(a) * 0.125, 1.12)], 0.01, enamel(NAVY), sides=6).parent = light
    loft("light cap", [(1.11, ring(0.17)), (1.13, ring(0.175)), (1.2, ring(0.13)), (1.26, ring(0.06)), (1.32, ring(0.022)), (1.36, ring(0.022)), (1.38, ring(0.008))], blue, caps=(None, blue)).parent = light


def trees():
    leaf = printed("tree", 1.0, emboss=0.02)
    for x, y, h in ((-6.2, 0.12, 0.70), (-6.1, -2.5, 0.78), (-5.45, -2.95, 0.55), (-1.15, 2.9, 0.68), (3.2, 1.35, 0.68), (-2.9, -1.72, 0.60)):
        spot = group("tree", (x, y, 0), 20 + 40 * x)
        r = h * 0.36
        crown = [(math.cos(a) * r * (1 + 0.07 * math.cos(7 * a)), h * 0.62 + math.sin(a) * r * 1.05 * (1 + 0.07 * math.cos(7 * a))) for a in (math.radians(-75 + i * 330 / 42) for i in range(43))]
        shape = [(0.035, 0.0), (0.035, h * 0.25), *crown, (-0.035, h * 0.25), (-0.035, 0.0)]
        for turn in (0, 90):
            leafy = cut("leaf", shape, [], 0.02, leaf, 0.004, ((-h * 0.42, 0), (h * 0.42, h * 1.04)))
            leafy.rotation_euler = (math.radians(90), 0, math.radians(turn))
            leafy.parent = spot


def big_key():
    k = TOWN["key"]
    # the ears lie flat, so the camera above sees the whole key
    made = key("town key", 1.24, None)
    made.rotation_euler = (math.radians(90), 0, math.radians(90))
    made.location = k["at"]


def upright(name, size, parent, at, body_faces=0.0):
    k = key(name, size, parent)
    k.location, k.rotation_euler = at, (0, 0, math.radians(KEY_FACES - body_faces))
    return k


def tram():
    car = group("tram")
    body, ink = printed("tram", 0.8, emboss=0.03, gloss=0.17), enamel(INK, 1.0)
    f = lambda k: rounded(1.86 - k, 0.88 - k, 0.24 - k / 2)
    loft("tram skirt", [(0.1, f(0.12)), (0.2, f(0.1))], ink).parent = car
    loft("tram body", [(0.17, f(0.01)), (0.45, f(0)), (0.73, f(0.03))], body).parent = car
    roof = printed("tram-roof", 0.8, emboss=0.05, gloss=0.15)
    top = loft("tram roof", [(0.70, f(-0.05)), (0.735, f(-0.07)), (0.765, f(-0.05)), (0.81, f(0.08)), (0.845, f(0.26))], roof, caps=(None, roof), smooth=60)
    top.parent = car
    flat_print(top, 1.93, 0.95)
    wire("tram gutter", [(*p, 0.735) for p in f(-0.07)], 0.02, enamel(CREAM, 1.4), closed=True).parent = car
    for x in (-0.95, 0.95):
        b = loft("buffer", [(0, ring(0.05, 16)), (0.03, ring(0.05, 16)), (0.05, ring(0.03, 16))], STEEL(), caps=(None, STEEL()))
        b.parent = car
        b.rotation_euler = (0, math.radians(90 if x > 0 else -90), 0)
        b.location = (x * 0.97, 0, 0.27)
    for x in (-0.52, 0.52):
        for y in (-0.36, 0.36):
            wheel("tram wheel", 0.17, 0.09, STEEL(), BRASS(), car, (x, y, 0.2))
    upright("tram key", 0.62, car, (0, 0, 0.84), 180)


def flat_print(made, length, wide):
    """The print runs over a whole pressed top, not only the flat of it."""
    made.data.materials[0] = made.data.materials[-1]
    layer = made.data.uv_layers["print"].data
    for l in made.data.loops:
        v = made.data.vertices[l.vertex_index].co
        layer[l.index].uv = (v.x / length + 0.5, v.y / wide + 0.5)


def flour():
    cart = group("flour")
    ink, yellow = enamel(INK, 1.0), enamel(YELLOW, 1.0)
    loft("cart frame", [(0.13, rounded(1.48, 0.74, 0.1)), (0.26, rounded(1.5, 0.78, 0.1))], ink, caps=(None, ink)).parent = cart
    nose = lambda k: rounded(0.36 - k, 0.82 - k, 0.1 - k / 2)
    parts = [loft("cart nose", [(0.22, nose(0)), (0.56, nose(0.02))], printed("cart-nose", 0.8)), loft("nose lid", [(0.54, nose(-0.03)), (0.57, nose(-0.04)), (0.60, nose(-0.01)), (0.635, nose(0.12))], yellow, caps=(None, yellow), smooth=60)]
    for p in parts:
        put(p, (0.56, 0, 0), parent=cart)
    x0, x1, y, z0, z1 = -0.75, 0.37, 0.42, 0.25, 0.60
    side, end = printed("cart-side", 0.8), printed("cart-end", 0.8)
    out = 0.045
    for m in (
        panel("side r", [(x0, -y, z0), (x1, -y, z0), (x1, -y - out, z1), (x0, -y - out, z1)], side, 0.022),
        panel("side l", [(x1, y, z0), (x0, y, z0), (x0, y + out, z1), (x1, y + out, z1)], side, 0.022),
        panel("tail", [(x0, y, z0), (x0, -y, z0), (x0 - out, -y - out, z1), (x0 - out, y + out, z1)], end, 0.022),
        panel("head", [(x1, -y, z0), (x1, y, z0), (x1, y + out, z1), (x1, -y - out, z1)], end, 0.022),
        panel("floor", [(x0, -y, z0 + 0.01), (x1, -y, z0 + 0.01), (x1, y, z0 + 0.01), (x0, y, z0 + 0.01)], enamel("#b98754"), back_too=False),
        wire("bed hem", [(x1, -y - out, z1), (x0 - out, -y - out, z1), (x0 - out, y + out, z1), (x1, y + out, z1)], 0.024, yellow, closed=True),
    ):
        m.parent = cart
    for x in (-0.45, 0.45):
        for s in (-0.34, 0.34):
            wheel("cart wheel", 0.17, 0.09, STEEL(), BRASS(), cart, (x, s, 0.2))
    upright("cart key", 0.50, cart, (0.56, 0, 0.62), 0)


def sack():
    """One plump sack pressed in two tin halves, with an ear at each corner. Its foot is the floor of the cart."""
    def pillow(k, ear):
        a, b, pts = 0.45 - k, 0.355 - k, []
        for i in range(56):
            t = 2 * math.pi * i / 56 + math.pi
            c, s = math.cos(t), math.sin(t)
            square = (abs(c) ** 3.4 + abs(s) ** 3.4) ** (-1 / 3.4)
            pull = 1 + ear * abs(math.sin(2 * t)) ** 10
            pts.append((c * square * a * pull, s * square * b * pull))
        return pts

    half = [(0.02, 0.09, 0.0), (0.10, 0.03, 0.02), (0.20, 0.0, 0.07), (0.235, -0.012, 0.13), (0.25, -0.012, 0.13), (0.285, 0.0, 0.07), (0.36, 0.045, 0.02), (0.43, 0.12, 0.0), (0.475, 0.20, 0.0), (0.495, 0.27, 0.0)]
    made = loft("sack", [(z, pillow(k, ear)) for z, k, ear in half], enamel("#faf4e2", 0.5), caps=(None, printed("sack", 0.35, emboss=0.02)), smooth=80)
    flat_print(made, 0.94, 0.75)
    made.parent = group("sack")


def boat():
    ship = group("boat")

    def hull(k, lift=0.0):
        pts = []
        L, W = 0.87 - k * 0.5, 0.45 - k
        for i in range(21):  # the right side, from the middle of the stern to the bow
            t = i / 20
            if t < 0.2:
                a = t / 0.2 * math.pi / 2
                pts.append((-L + 0.16 * (1 - math.cos(a)), -W * math.sin(a) ** 0.8))
            else:
                u = (t - 0.2) / 0.8
                pts.append((-L + 0.16 + (2 * L - 0.16) * u, -W * (1 - max(0, (u - 0.35) / 0.65) ** 2.1)))
        left = [(x, -y) for x, y in pts[1:-1]][::-1]
        return [(x, y, lift * max(0, x) ** 2 + lift * 0.25 * max(0, -x) ** 2) for x, y in pts + left]

    wood = printed("deck", 0.7)
    loft("hull", [(-0.03, hull(0.10)), (0.12, hull(0.03, 0.05)), (0.40, hull(0.0, 0.16))], printed("hull", 0.8)).parent = ship
    wire("rail", [(p[0], p[1], 0.40 + p[2]) for p in hull(0.0, 0.16)], 0.03, enamel(CREAM, 1.4), closed=True).parent = ship
    loft("deck", [(0.30, hull(0.05)), (0.345, hull(0.03))], wood, caps=(None, wood)).parent = ship
    cab = lambda k: rounded(0.5 - k, 0.6 - k, 0.1 - k / 2)
    blue = enamel(BLUE, 1.0)
    for m in (loft("cabin", [(0.34, cab(0)), (0.68, cab(0.02))], printed("boat-cabin", 0.8)), loft("cabin roof", [(0.67, cab(-0.05)), (0.70, cab(-0.07)), (0.73, cab(-0.02)), (0.76, cab(0.12))], blue, caps=(None, blue), smooth=60)):
        put(m, (0.2, 0, 0), parent=ship)
    for z0, z1, c in ((0.75, 0.86, BLUE), (0.86, 0.96, CREAM), (0.96, 1.08, INK)):
        put(loft("funnel", [(z0, ring(0.11, 28)), (z1, ring(0.11, 28))], enamel(c, 1.0), caps=(None, enamel(INK))), (0.04, 0, 0), parent=ship)
    upright("boat key", 0.46, ship, (0.34, 0, 0.75), -90)
    for x, y in ((0.62, 0), (-0.78, 0.2), (-0.78, -0.2)):
        put(drum("bollard", 0.035, 0.34, 0.44, BRASS(), 12), (x, y, 0), parent=ship)


def crate():
    c = TOWN["crane"]["crate"]["size"]
    s, h = c[0] / 2 - 0.02, c[2] - 0.02
    print_ = printed("crate", 0.7)
    made = group("crate")
    q = [(-s, -s), (s, -s), (s, s), (-s, s)]
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        panel("crate side", [(*a, 0.0), (*b, 0.0), (*b, h), (*a, h)], print_, 0.03, back_too=False).parent = made
    panel("crate lid", [(*p, h) for p in q], print_, 0.03, back_too=False).parent = made


def bridge_size():
    b = TOWN["bridge"]
    return b["deck"]["x"][1] - b["deck"]["x"][0], b["deck"]["y"][1] - b["deck"]["y"][0]


def leaf():
    span, wide = bridge_size()
    made = group("leaf")
    under, deck = printed("bridge-under", 0.9, emboss=0.04, gloss=0.4), printed("bridge-deck", 0.8, emboss=0.03)
    w = wide / 2 - 0.02
    panel("under", [(0, w, -0.06), (span, w, -0.06), (span, -w, -0.06), (0, -w, -0.06)], under, 0.02, back_too=False).parent = made
    panel("deck", [(0, -w, 0.0), (span, -w, 0.0), (span, w, 0.0), (0, w, 0.0)], deck, 0.02, back_too=False).parent = made
    trim = enamel(YELLOW, 1.4)
    for s in (-1, 1):
        wire("leaf hem", [(0.0, s * w, -0.03), (span, s * w, -0.03)], 0.042, trim).parent = made
        wire("leaf rail", [(0.02, s * 0.3, 0.02), (span, s * 0.3, 0.02)], 0.036, STEEL(), squash=1.2).parent = made
    wire("leaf nose", [(span, -w, -0.03), (span, w, -0.03)], 0.042, trim).parent = made


def bridge_frame():
    b = TOWN["bridge"]
    _, fy, fz = b["frame"]
    frame = group("bridge frame", b["hinge"])
    post, beam, navy = printed("bridge-post", 1.0), printed("bridge-beam", 1.0), enamel(NAVY, 1.2)
    for s in (-1, 1):
        at = (-0.02, s * (fy / 2 + 0.005), 0)
        put(loft("post", [(0, rounded(0.2, 0.15, 0.025, 3)), (fz - 0.16, rounded(0.2, 0.15, 0.025, 3))], post, repeat=2, caps=(None, post)), at, parent=frame)
        put(loft("post foot", [(0, rounded(0.36, 0.26, 0.05, 3)), (0.06, rounded(0.36, 0.26, 0.05, 3)), (0.08, rounded(0.3, 0.2, 0.04, 3))], navy, caps=(None, navy)), at, parent=frame)
        put(wheel("pulley", 0.13, 0.05, BRASS(), BRASS(), frame, (-0.02, s * (fy / 2 + 0.11), fz - 0.12)), (-0.02, s * (fy / 2 + 0.11), fz - 0.12)).rotation_euler = (math.radians(-90 * s), 0, 0)
    plate = cut("beam", rounded(fy + 0.2, 0.3, 0.05, 4), [], 0.18, beam, 0.02)
    plate.rotation_euler = (math.radians(90), 0, math.radians(90))
    plate.location = (-0.02, 0, fz - 0.13)
    plate.parent = frame


def crane_foot():
    foot = group("crane foot", TOWN["crane"]["at"])
    loft("crane drum", [(0, ring(0.45)), (0.03, ring(0.45)), (0.05, ring(0.43)), (0.27, ring(0.43)), (0.30, ring(0.40))], printed("crane-drum", 1.0), caps=(None, enamel(SLATE, 1.0))).parent = foot


def crane_reach():
    c = TOWN["crane"]
    return math.dist(c["swing"]["points"][0][:2], c["at"][:2])


def crane():
    c = TOWN["crane"]
    top = group("crane")
    cab = lambda k: rounded(0.74 - k, 0.62 - k, 0.08 - k / 2)
    orange, ink = enamel(ORANGE, 1.0), enamel(INK, 1.0)
    parts = [
        loft("crane cab", [(0.30, cab(0)), (0.92, cab(0.02))], printed("crane-cab", 0.8)),
        loft("crane roof", [(0.90, cab(-0.05)), (0.93, cab(-0.07)), (0.96, cab(-0.03)), (0.99, cab(0.14))], orange, caps=(None, orange), smooth=60),
        loft("crane mast", [(0.97, rounded(0.32, 0.32, 0.03, 3)), (2.32, rounded(0.24, 0.24, 0.03, 3))], printed("crane-mast", 0.8), repeat=4, caps=(None, orange)),
    ]
    arm = crane_reach()
    tip, back, mid = arm + 0.1, -0.62, c["height"] - 0.10
    n = 7
    for s in (-1, 1):
        low = [(back, -0.10), (tip - 0.05, -0.07), (tip, -0.03), (tip, 0.07), (tip - 0.05, 0.11), (back, 0.12)]
        holes = [circle(0.34 + i * (tip - 0.66) / (n - 1), 0.012, 0.066 - i * 0.003, 16) for i in range(n)]
        web = cut("crane web", low, holes, 0.024, printed("crane-arm", 0.9, emboss=0), 0.005)
        web.rotation_euler = (math.radians(90), 0, 0)
        web.location = (0, s * 0.11, mid)
        parts.append(web)
    parts.append(put(cut("crane flange", [(back, -0.125), (tip - 0.04, -0.125), (tip - 0.04, 0.125), (back, 0.125)], [circle(0.40 + i * (tip - 0.78) / 5, 0, 0.055, 16) for i in range(6)], 0.022, orange, 0.005), (0, 0, mid + 0.115)))
    parts.append(put(loft("weight", [(-0.19, rounded(0.38, 0.36, 0.05, 3)), (0.14, rounded(0.38, 0.36, 0.05, 3))], ink, caps=(ink, ink)), (back + 0.15, 0, mid)))
    parts.append(wheel("sheave", 0.1, 0.06, BRASS(), BRASS(), None, (arm, 0, mid)))
    for p in parts:
        p.parent = top


def hook():
    """The block and the hook. Zero is where the rope ends."""
    made = group("hook")
    put(drum("hook block", 0.075, -0.10, 0.08, enamel(ORANGE), 20), parent=made)
    wire("hook", [(0, 0, -0.08), (0, 0, -0.15), (0.02, 0, -0.185)] + [(math.sin(a) * 0.085, 0, -0.27 + math.cos(a) * 0.085) for a in (math.radians(20 + 25 * i) for i in range(1, 11))], 0.032, BRASS()).parent = made


def rod():
    """One metre of steel rope from zero along +x. The page stretches it for the crane's rope and the bridge's chains."""
    wire("rod", [(0, 0, 0), (0.5, 0, 0), (1, 0, 0)], 0.013, STEEL(), sides=6).parent = group("rod")


def mill_tower():
    m = TOWN["mill"]
    tower = group("mill", m["at"], m["faces"])
    eight = lambda r: ring(r / math.cos(math.pi / 8), 8, math.pi / 8)
    sage = enamel(SAGE, 1.3)
    loft("mill tower", [(0.0, eight(0.72)), (0.58, eight(0.68)), (2.3, eight(0.47))], printed("mill", 0.8, emboss=0.025), v=[0, 0.252, 1]).parent = tower
    loft("mill step", [(0, eight(0.78)), (0.05, eight(0.78)), (0.07, eight(0.74))], enamel(CREAM, 1.2), caps=(None, enamel(CREAM))).parent = tower
    loft("gallery", [(0.60, eight(0.68)), (0.62, eight(0.84)), (0.66, eight(0.84)), (0.67, eight(0.70))], sage).parent = tower
    cap = printed("mill-cap", 1.0)
    loft("mill cap", [(2.27, ring(0.56, 32)), (2.31, ring(0.58, 32)), (2.45, ring(0.55, 32)), (2.68, ring(0.42, 32)), (2.86, ring(0.22, 32)), (2.95, ring(0.05, 32))], cap, repeat=2, caps=(None, cap), smooth=60).parent = tower
    wire("cap hem", [(*p, 2.31) for p in ring(0.585, 40)], 0.028, enamel(CREAM, 1.4), closed=True).parent = tower
    loft("finial", [(2.92, ring(0.03, 16)), (2.98, ring(0.065, 16)), (3.05, ring(0.065, 16)), (3.10, ring(0.02, 16))], BRASS(), caps=(None, BRASS()), smooth=80).parent = tower


def sails():
    m = TOWN["mill"]
    hub = group("sails")
    shaft = drum("shaft", 0.05, -0.55, 0.08, STEEL(), 16)
    boss = loft("boss", [(-0.03, ring(0.17, 28)), (0.06, ring(0.17, 28)), (0.10, ring(0.12, 28)), (0.12, ring(0.04, 28))], BRASS(), caps=(BRASS(), BRASS()), smooth=60)
    for p in (shaft, boss):
        p.rotation_euler = (0, math.radians(90), 0)
        p.parent = hub
    R, low, high = m["sails"], -0.17, 0.29
    cloth = printed("sail", 0.9, emboss=0.01)
    for q in range(4):
        spin = group("sail", parent=hub)
        spin.rotation_euler = (math.radians(90 * q), 0, 0)
        holes = []
        n, x0, gap = 4, 0.33, 0.06
        cell = (R - 0.05 - x0 - gap * (n - 1)) / n
        for c in range(n):
            for lo, hi in ((low + 0.045, 0.035), (0.085, high - 0.045)):
                x = x0 + c * (cell + gap)
                holes.append([(x, lo), (x + cell, lo), (x + cell, hi), (x, hi)])
        blade = cut("blade", [(0.26, low), (R - 0.02, low), (R, low + 0.02), (R, high - 0.02), (R - 0.02, high), (0.26, high)], holes, 0.026, cloth, 0.005, ((0.2, low), (R, high)))
        # x of the blade runs out along the spoke, its face looks along +x of the hub
        blade.matrix_local = Matrix(((0, 0.18, 1, 0.03), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        blade.parent = spin
        wire("spoke", [(0.05, 0.0, 0.0), (0.05, R * 0.97, 0.0)], 0.03, enamel(BOTTLE, 1.2)).parent = spin


def signal_post():
    s = TOWN["signal"]
    base = group("signal", s["at"], s["faces"])
    ink = enamel(INK, 1.1)
    loft("signal foot", [(0, ring(0.30)), (0.04, ring(0.30)), (0.06, ring(0.27)), (0.20, ring(0.17)), (0.22, ring(0.12))], ink, caps=(None, ink), smooth=40).parent = base
    loft("signal post", [(0.2, rounded(0.17, 0.17, 0.03, 3)), (s["height"] - 0.05, rounded(0.14, 0.14, 0.03, 3))], printed("signal-post", 1.1), caps=(None, ink)).parent = base
    loft("signal cap", [(s["height"] - 0.07, ring(0.10, 24)), (s["height"] - 0.03, ring(0.12, 24)), (s["height"] + 0.06, ring(0.03, 24)), (s["height"] + 0.09, ring(0.03, 24))], ink, caps=(ink, ink)).parent = base


def arm():
    s = TOWN["signal"]
    arm = group("arm")
    blade = cut("arm", [(0.0, -0.11), (s["arm"] - 0.02, -0.15), (s["arm"], -0.13), (s["arm"], 0.13), (s["arm"] - 0.02, 0.15), (0.0, 0.11), (-0.10, 0.06), (-0.10, -0.06)], [], 0.036, printed("signal-arm", 0.9), 0.008, ((0, -0.15), (s["arm"], 0.15)))
    blade.rotation_euler = (math.radians(90), 0, 0)
    blade.parent = arm
    pin = drum("arm pin", 0.06, -0.05, 0.07, BRASS(), 20)
    pin.rotation_euler = (math.radians(90), 0, 0)
    pin.parent = arm


def dial():
    """The time dial: a tin clock face in a brass rim, one metre from its middle to the edge of the face."""
    body = group("dial")
    navy, brass = enamel(NAVY, 0.4), BRASS()
    n = 72
    loft("dial case", [(0, ring(1.10, n)), (0.05, ring(1.15, n)), (0.20, ring(1.15, n)), (0.25, ring(1.10, n))], navy, smooth=60).parent = body
    loft("dial rim", [(0.22, ring(1.12, n)), (0.285, ring(1.11, n)), (0.31, ring(1.06, n)), (0.29, ring(1.005, n)), (0.235, ring(0.985, n))], brass, smooth=70).parent = body
    face = printed("dial", 0.2, emboss=0.012, gloss=0.26, ripple=0.03)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("print")
    plate = bm.faces.new([bm.verts.new((*p, 0.24)) for p in ring(0.995, n)])
    for loop in plate.loops:
        loop[uv].uv = (loop.vert.co.x / 2 + 0.5, loop.vert.co.y / 2 + 0.5)
    dense(thing("dial face", bm, face), 1.75).parent = body


def hand():
    """The hand, pointing along +x, with the amber knob a thumb can take."""
    made = group("hand")
    ink, brass = enamel(INK, 0.6), BRASS()
    cut("needle", [(-0.16, -0.05), (0.0, -0.058), (0.80, -0.022), (0.80, -0.06), (0.955, 0.0), (0.80, 0.06), (0.80, 0.022), (0.0, 0.058), (-0.16, 0.05)], [], 0.035, ink, 0.01).parent = made
    knob = loft("knob", [(0.0, ring(0.20, 40)), (0.05, ring(0.215, 40)), (0.13, ring(0.215, 40)), (0.175, ring(0.18, 40)), (0.18, ring(0.12, 40))], lacquer("amber knob", colour="#ffb52e", wear=0.2, gloss=0.12), caps=(None, lacquer("amber knob", colour="#ffb52e", wear=0.2, gloss=0.12)), smooth=60)
    wire("knob ring", [(*p, 0.05) for p in ring(0.22, 36)], 0.024, brass, closed=True).parent = made
    knob.parent = made


def mark():
    """The red tab on the rim that says when the crash comes, pointing in along -x from the edge of the face."""
    made = group("mark")
    cut("mark", [(0.70, 0.0), (0.97, -0.105), (0.97, 0.105)], [], 0.03, enamel(RED, 0.4), 0.008).parent = made


def screw():
    """The one screw, lying along +x with its head at the start: a slotted head and a real thread, in blued steel."""
    made = group("screw")
    steel = BLUED()
    bm = bmesh.new()
    turns, per, r0, r1, pitch = 8, 24, 0.125, 0.185, 0.118
    rows = []
    for i in range(turns * per + 1):
        a = 2 * math.pi * i / per
        x = i / per * pitch
        fade = min(1, (turns * pitch - x) / 0.26 + 0.03)
        rows.append([bm.verts.new((x + dx, math.cos(a) * r * fade, math.sin(a) * r * fade)) for dx, r in ((0, r0), (pitch * 0.42, r1), (pitch * 0.56, r1), (pitch * 0.999, r0))])
    for p, q in zip(rows, rows[1:]):
        for k in range(3):
            bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts = [dense(thing("thread", bm, steel, 40), 0.7)]
    shank = loft("shank", [(-0.35, ring(0.128, 28)), (0.72, ring(0.128, 28)), (0.96, ring(0.06, 28)), (1.03, ring(0.012, 28))], steel, caps=(None, steel), smooth=60)
    shank.rotation_euler = (0, math.radians(90), 0)
    parts.append(shank)
    slot = 0.046
    for s in (-1, 1):  # two half domes leave the slot between them
        a0 = math.asin(slot / 0.40)
        half = [(math.cos(t), math.sin(t)) for t in (a0 + (math.pi - 2 * a0) * i / 28 for i in range(29))]
        rows = [(z, [(x * r, s * max(y * r, slot)) for x, y in (half if s > 0 else half[::-1])]) for z, r in ((0, 0.385), (0.03, 0.40), (0.09, 0.395), (0.15, 0.36), (0.20, 0.30), (0.235, 0.21), (0.25, 0.10))]
        dome = loft("head", rows, steel, caps=(None, steel), smooth=50)
        dome.rotation_euler = (0, math.radians(-90), 0)
        dome.location = (-0.33, 0, 0)
        parts.append(dome)
    plug = drum("slot floor", 0.385, 0, 0.085, steel, 32)
    plug.rotation_euler = (0, math.radians(-90), 0)
    plug.location = (-0.33, 0, 0)
    parts.append(plug)
    roll = group("roll", (0, 0, 0.27), parent=made)
    roll.rotation_euler = (math.radians(38), math.radians(8.5), 0)
    for p in parts:
        p.parent = roll


STANDING = (rails, buildings, trees, big_key, bridge_frame, crane_foot, mill_tower, signal_post)
MOVING = (tram, flour, sack, boat, crate, leaf, crane, hook, rod, sails, arm, dial, hand, mark, screw)
