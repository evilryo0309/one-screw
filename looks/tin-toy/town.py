"""Every part of the tin town, folded from the printed sheets at the places in town/layout.json."""
import json
import math
from pathlib import Path

from mathutils import Matrix

from tin import BRASS, STEEL, circle, cut, drum, group, key, lacquer, loft, metal, panel, put, ring, rounded, tabs, thing, wheel, wire

HERE = Path(__file__).parent
TOWN = json.loads((HERE / "../../town/layout.json").resolve().read_text("utf8"))
MOMENT = json.loads((HERE / "moment.json").read_text("utf8"))
CREAM, RED, NAVY, YELLOW, ORANGE, INK = "#f4e4c0", "#d3281c", "#173067", "#f6b51c", "#ee7718", "#1b2036"


def enamel(colour, wear=1.0, gloss=0.22):
    return lacquer("enamel " + colour, colour=colour, wear=wear, gloss=gloss)


def printed(sheet, wear=1.0, **more):
    return lacquer("print " + sheet, sheet, wear=wear, **more)


def tray():
    (x0, x1), (y0, y1) = TOWN["tray"]["x"], TOWN["tray"]["y"]
    low, r = TOWN["tray"]["z"][0], TOWN["tray"]["corner"]
    c0, c1 = TOWN["canal"]["x"]
    top, side = printed("tray", 0.75, emboss=0.035, ripple=0.13), printed("apron", 1.0, emboss=0.03)
    trim, stone = enamel(YELLOW, 1.5), printed("quay", 0.8)

    def bank(name, corners, inner):
        def outline(inset):
            pts = []
            for (cx, cy), a0, round_ in corners:
                rr = (r if round_ else 0.012) - (inset if round_ else 0)
                ox = cx + (-1 if a0 in (270, 0) else 1) * (r if round_ else 0.012)
                oy = cy + (-1 if a0 in (0, 90) else 1) * (r if round_ else 0.012)
                pts += [(ox + math.cos(math.radians(a0 + 90 * i / 10)) * rr, oy + math.sin(math.radians(a0 + 90 * i / 10)) * rr) for i in range(11)]
            return pts
        edge = outline(0)
        length = sum(math.dist(a, b) for a, b in zip(edge, edge[1:] + edge[:1]))
        rows = [(low + 0.05, edge), (-0.07, edge), (-0.02, outline(0.02)), (0, outline(0.07))]
        made = loft(name, rows, side, repeat=round(length), v=[0, 0.97, 0.99, 1], caps=(None, top))
        layer = made.data.uv_layers[0].data
        for p in made.data.polygons:
            if p.material_index == 1:
                for li in p.loop_indices:
                    v = made.data.vertices[made.data.loops[li].vertex_index].co
                    layer[li].uv = ((v.x - x0) / (x1 - x0), (v.y - y0) / (y1 - y0))
        wire(name + " foot", [(p[0], p[1], low + 0.055) for p in outline(-0.03)], 0.055, trim, closed=True)
        lip = [(p[0], p[1], 0.012) for p in outline(0.045) if abs(p[0] - inner) > 0.2]
        lip += [(inner, y0 + 0.045, 0.012), (inner, y1 - 0.045, 0.012)]
        around = lambda p: math.atan2(p[1] - (y0 + y1) / 2, p[0] - inner)
        lip.sort(key=lambda p: around(p) % (2 * math.pi) if inner == c0 else around(p))
        wire(name + " lip", lip, 0.042, trim)

    bank("west", [((x0, y0), 180, True), ((c0, y0), 270, False), ((c0, y1), 0, False), ((x0, y1), 90, True)], c0)
    bank("east", [((c1, y0), 180, False), ((x1, y0), 270, True), ((x1, y1), 0, True), ((c1, y1), 90, False)], c1)

    # the canal is one long sheet, folded down at both ends
    level = TOWN["canal"]["water"]
    path = [(y0 - 0.06, low + 0.1), (y0 - 0.05, level - 0.12), (y0 - 0.02, level - 0.03), (y0 + 0.06, level), (y1 - 0.06, level), (y1 + 0.02, level - 0.03), (y1 + 0.05, low + 0.1)]
    import bmesh
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    along = [0.0]
    for a, b in zip(path, path[1:]):
        along.append(along[-1] + math.dist(a, b))
    rows = [[bm.verts.new((x, y, z)) for x in ((c0 - 0.03, c1 + 0.03) if y < y0 or y > y1 else (c0, c1))] for y, z in path]
    for i in range(len(rows) - 1):
        f = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
        for loop, c in zip(f.loops, ((0, along[i]), (1, along[i]), (1, along[i + 1]), (0, along[i + 1]))):
            loop[uv].uv = (c[0], c[1] / along[-1])
    thing("water", bm, printed("water", 0.5, gloss=0.12, emboss=0.05, ripple=0.18), 60)
    wire("water foot", [(c0 - 0.02, y0 - 0.09, low + 0.055), (c1 + 0.02, y0 - 0.09, low + 0.055)], 0.055, trim)
    for x in (c0 - 0.03, c1 + 0.03):
        wire("water hem", [(x, y0 - 0.045, low + 0.06), (x, y0 - 0.035, level - 0.02), (x, y0 + 0.02, level + 0.01)], 0.045, trim)
    for name, x, a, b in (("quay west", c0 + 0.012, y0 + 0.02, y1 - 0.02), ("quay east", c1 - 0.012, y1 - 0.02, y0 + 0.02)):
        panel(name, [(x, a, level), (x, b, level), (x, b, -0.03), (x, a, -0.03)], stone, uvs=((0, 0), (3.45, 0), (3.45, 1), (0, 1)))
    for x in (c0 - 0.015, c1 + 0.015):
        for a, b in ((y0 + 0.05, -1.42), (-0.18, y1 - 0.05)):
            wire("quay edge", [(x, a, 0.015), (x, b, 0.015)], 0.03, enamel(CREAM, 1.6))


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
            for part in parts:
                wire(name + " rail", part, 0.036, steel, squash=1.25)
    for x, y, faces in ((4.2, 3.2, 90), (-3.8, -0.8, 180), (-4.4, 3.34, 90)):
        stop = group("stop", (x, y, 0), faces)
        plate = cut("buffer", rounded(0.86, 0.2, 0.05, 4), [], 0.05, lacquer("buffer", "bridge-beam", wear=1.2), 0.01)
        plate.parent = stop
        plate.rotation_euler = (math.radians(90), 0, math.radians(90))
        plate.location = (0, 0, 0.17)
        for s in (-0.3, 0.3):
            put(drum("post", 0.04, 0, 0.2, steel, 16), (-0.03, s, 0), parent=stop)


def house(name, tag, walls, ridge, hip=0.0, over=0.07):
    b = next(b for b in TOWN["buildings"] if b["id"] == name)
    l, w, _ = b["size"]
    home = group(name, b["at"], b["faces"])
    X, Y = l / 2, w / 2
    front, side, roof = printed(tag + "-front", 1.1), printed(tag + "-side", 1.1), printed(tag + "-roof", 1.2, emboss=0.03)
    top = ridge if not hip else walls
    made = [
        panel("front", [(X, -Y, 0), (X, Y, 0), (X, Y, walls), (X, -Y, walls)], front),
        panel("back", [(-X, Y, 0), (-X, -Y, 0), (-X, -Y, walls), (-X, Y, walls)], front),
    ]
    for s in (-1, 1):
        a, c = (-X, X) if s < 0 else (X, -X)
        if hip:
            made.append(panel("side", [(a, s * Y, 0), (c, s * Y, 0), (c, s * Y, walls), (a, s * Y, walls)], side))
        else:
            made.append(panel("gable", [(a, s * Y, 0), (c, s * Y, 0), (c, s * Y, walls), (0, s * Y, ridge), (a, s * Y, walls)], side, uvs=((0, 0), (1, 0), (1, walls / ridge), (0.5, 1), (0, walls / ridge))))
    drop = over * (ridge - walls) / X
    e, g = X + over, Y + over
    for s in (-1, 1):
        lo, hi = -g * s, g * s
        k = (Y - hip) if hip else g
        inset = (g - k) / (2 * g)
        made.append(panel("roof", [(s * e, lo, walls - drop), (s * e, hi, walls - drop), (0, k * s, ridge + 0.02), (0, -k * s, ridge + 0.02)], roof, 0.03, uvs=((0, 0), (1, 0), (1 - inset, 1), (inset, 1))))
        if hip:
            made.append(panel("roof end", [(s * e, s * g, walls - drop), (-s * e, s * g, walls - drop), (0, s * k, ridge + 0.02)], roof, 0.03, uvs=((0.1, 0), (0.9, 0), (0.5, 1))))
    k = (Y - hip) if hip else g + 0.01
    made.append(wire("ridge", [(0, -k, ridge + 0.03), (0, k, ridge + 0.03)], 0.034, enamel(CREAM, 1.8)))
    if hip:
        for sx in (-1, 1):
            for sy in (-1, 1):
                made.append(wire("hip", [(0, sy * k, ridge + 0.03), (sx * e, sy * g, walls - drop + 0.012)], 0.024, enamel(CREAM, 1.8)))
    spots = [((X, y, 0), 0) for y in (-w * 0.33, w * 0.33)] + [((-X, y, 0), 180) for y in (-w * 0.33, w * 0.33)]
    spots += [((x, s * Y, 0), s * 90) for x in (-l * 0.28, l * 0.28) for s in (-1, 1)]
    made.append(tabs("tabs", spots, metal("bright tin", (0.80, 0.77, 0.70), 0.42, 0.25)))
    for m in made:
        m.parent = home
    return home


def buildings():
    bakery = house("bakery", "bakery", 0.98, 1.46)
    stack = loft("chimney", [(1.0, rounded(0.24, 0.24, 0.02, 2)), (1.62, rounded(0.24, 0.24, 0.02, 2))], printed("chimney", 1.2), caps=(None, enamel(INK)))
    band = loft("chimney band", [(1.55, rounded(0.29, 0.29, 0.03, 2)), (1.63, rounded(0.29, 0.29, 0.03, 2))], enamel(CREAM, 1.6), caps=(enamel(CREAM, 1.6), enamel(INK)))
    for m in (stack, band):
        put(m, (-0.27, 0.5, 0), parent=bakery)
    house("station", "station", 0.62, 0.98)
    house("boat house", "boat-house", 0.54, 0.92)
    house("beach hotel", "hotel", 0.86, 1.10, hip=0.40, over=0.05)
    light = group("light", next(b for b in TOWN["buildings"] if b["id"] == "harbour light")["at"], -60)
    loft("light base", [(0, ring(0.3)), (0.05, ring(0.3)), (0.07, ring(0.28))], enamel(NAVY), caps=(None, enamel(NAVY))).parent = light
    loft("light tower", [(0.06, ring(0.245)), (0.86, ring(0.165))], printed("light", 1.2), caps=(None, None)).parent = light
    loft("light deck", [(0.85, ring(0.17)), (0.87, ring(0.24)), (0.91, ring(0.24)), (0.92, ring(0.2))], enamel(NAVY, 1.6), caps=(None, enamel(NAVY))).parent = light
    lamp = loft("lamp", [(0.92, ring(0.12)), (1.12, ring(0.12))], lamp_glass())
    lamp.parent = light
    for i in range(6):
        a = math.radians(60 * i)
        wire("bar", [(math.cos(a) * 0.125, math.sin(a) * 0.125, 0.92), (math.cos(a) * 0.125, math.sin(a) * 0.125, 1.12)], 0.01, enamel(NAVY)).parent = light
    loft("light cap", [(1.11, ring(0.17)), (1.13, ring(0.175)), (1.2, ring(0.13)), (1.26, ring(0.06)), (1.32, ring(0.022)), (1.36, ring(0.022)), (1.38, ring(0.008))], enamel(RED, 1.5), caps=(enamel(RED), enamel(RED))).parent = light


def lamp_glass():
    import bpy
    mat = bpy.data.materials.get("amber lamp") or bpy.data.materials.new("amber lamp")
    mat.use_nodes = True
    s = mat.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value = (1, 0.42, 0.03, 1)
    s.inputs["Emission Color"].default_value = (1, 0.45, 0.04, 1)
    s.inputs["Emission Strength"].default_value = 0.9
    s.inputs["Roughness"].default_value = 0.08
    return mat


def tram():
    at = MOMENT["tram"]
    car = group("tram", at["at"], at["faces"])
    body, ink = printed("tram", 0.9, emboss=0.03), enamel(INK, 1.2)
    f = lambda k: rounded(1.86 - k, 0.88 - k, 0.24 - k / 2)
    loft("tram skirt", [(0.1, f(0.12)), (0.2, f(0.1))], ink, caps=(ink, ink)).parent = car
    loft("tram body", [(0.17, f(0.01)), (0.45, f(0)), (0.73, f(0.03))], body).parent = car
    roof = printed("tram-roof", 1.0, emboss=0.05)
    loft("tram roof", [(0.70, f(-0.05)), (0.735, f(-0.07)), (0.765, f(-0.05)), (0.81, f(0.08)), (0.845, f(0.26))], roof, caps=(ink, roof), smooth=60).parent = car
    wire("tram gutter", [(*p, 0.735) for p in f(-0.07)], 0.018, enamel(CREAM, 1.8), closed=True).parent = car
    for x in (-0.95, 0.95):
        b = loft("buffer", [(0, ring(0.05, 20)), (0.03, ring(0.05, 20)), (0.05, ring(0.03, 20))], STEEL(), caps=(STEEL(), STEEL()))
        b.parent = car
        b.rotation_euler = (0, math.radians(90 if x > 0 else -90), 0)
        b.location = (x * 0.97, 0, 0.27)
    for x in (-0.52, 0.52):
        for y in (-0.36, 0.36):
            wheel("tram wheel", 0.17, 0.09, STEEL(), BRASS(), car, (x, y, 0.2))
    k = key("tram key", 0.46, car)
    k.location, k.rotation_euler = (0.0, 0, 0.84), (0, 0, math.radians(52))


def flour():
    at = MOMENT["flour"]
    cart = group("flour", at["at"], at["faces"])
    ink, yellow = enamel(INK, 1.2), enamel(YELLOW, 1.3)
    loft("cart frame", [(0.14, rounded(1.48, 0.8, 0.1)), (0.27, rounded(1.5, 0.82, 0.1))], ink, caps=(ink, ink)).parent = cart
    cab = lambda k: rounded(0.5 - k, 0.86 - k, 0.12 - k / 2)
    parts = [loft("cart cab", [(0.24, cab(0)), (0.76, cab(0.02))], printed("cart-cab", 0.9)), loft("cab roof", [(0.74, cab(-0.05)), (0.77, cab(-0.06)), (0.80, cab(-0.03)), (0.84, cab(0.14))], yellow, caps=(ink, yellow), smooth=60)]
    for p in parts:
        put(p, (0.48, 0, 0), parent=cart)
    x0, x1, y, z0, z1 = -0.75, 0.2, 0.42, 0.27, 0.54
    side, end = printed("cart-side", 1.1), printed("cart-end", 1.1)
    out = 0.03
    for m in (
        panel("side r", [(x0, -y, z0), (x1, -y, z0), (x1, -y - out, z1), (x0, -y - out, z1)], side, 0.022),
        panel("side l", [(x1, y, z0), (x0, y, z0), (x0, y + out, z1), (x1, y + out, z1)], side, 0.022),
        panel("tail", [(x0, y, z0), (x0, -y, z0), (x0 - out, -y - out, z1), (x0 - out, y + out, z1)], end, 0.022),
        panel("head", [(x1, -y, z0), (x1, y, z0), (x1, y, z1), (x1, -y, z1)], end, 0.022),
        panel("floor", [(x0, -y, z0 + 0.01), (x1, -y, z0 + 0.01), (x1, y, z0 + 0.01), (x0, y, z0 + 0.01)], enamel("#b98754")),
        wire("bed hem", [(x1, -y - out, z1), (x0 - out, -y - out, z1), (x0 - out, y + out, z1), (x1, y + out, z1)], 0.018, yellow),
    ):
        m.parent = cart
    if MOMENT["mill"]["sack"] >= 1:
        for i, (px, py, z, turn) in enumerate(((-0.28, 0.0, 0.40, 90),)):
            sack(i, cart, (px, py, z), turn)
    for x in (-0.45, 0.45):
        for s in (-0.34, 0.34):
            wheel("cart wheel", 0.17, 0.09, enamel(RED, 1.6), BRASS(), cart, (x, s, 0.2))
    k = key("cart key", 0.40, cart)
    k.location, k.rotation_euler = (0.48, 0, 0.83), (0, 0, math.radians(35))


def sack(i, parent, at, turn):
    """A sack pressed in two tin halves, with ears at its corners."""
    rows = []
    for z, k in ((0.0, 0.10), (0.05, 0.03), (0.15, 0.0), (0.17, -0.02), (0.185, 0.0), (0.27, 0.05), (0.33, 0.14), (0.35, 0.28)):
        pts = []
        for x, y in rounded(0.74 - k, 0.72 - k * 1.1, 0.16):
            a = math.atan2(y, x)
            swell = 1 + 0.05 * abs(math.sin(2 * a)) ** 6
            pts.append((x * swell, y * swell))
        rows.append((z, pts))
    s = loft("sack", rows, enamel("#f7ecd2", 0.8), caps=(None, printed("sack", 0.7)), smooth=70)
    # the print runs over the whole top, not only the flat of it
    s.data.materials[0] = s.data.materials[-1]
    layer = s.data.uv_layers[0].data
    for l in s.data.loops:
        v = s.data.vertices[l.vertex_index].co
        layer[l.index].uv = (v.x / 0.8 + 0.5, v.y / 0.78 + 0.5)
    put(s, at, turn, parent)


def boat():
    at = MOMENT["boat"]
    ship = group("boat", at["at"], at["faces"])

    def hull(k, lift=0.0):
        pts = []
        L, W = 0.87 - k * 0.5, 0.45 - k
        for i in range(25):  # the right side, from the middle of the stern to the bow
            t = i / 24
            if t < 0.2:
                a = t / 0.2 * math.pi / 2
                pts.append((-L + 0.16 * (1 - math.cos(a)), -W * math.sin(a) ** 0.8))
            else:
                u = (t - 0.2) / 0.8
                pts.append((-L + 0.16 + (2 * L - 0.16) * u, -W * (1 - max(0, (u - 0.35) / 0.65) ** 2.1)))
        left = [(x, -y) for x, y in pts[1:-1]][::-1]
        return [(x, y, lift * max(0, x) ** 2 + lift * 0.25 * max(0, -x) ** 2) for x, y in pts + left]

    wood = printed("deck", 0.9)
    loft("hull", [(-0.03, hull(0.10)), (0.12, hull(0.03, 0.05)), (0.40, hull(0.0, 0.16))], printed("hull", 1.0)).parent = ship
    wire("rail", [(p[0], p[1], 0.40 + p[2]) for p in hull(0.0, 0.16)], 0.026, enamel(CREAM, 1.7), closed=True).parent = ship
    deck = loft("deck", [(0.30, hull(0.05)), (0.345, hull(0.03))], wood, caps=(None, wood))
    deck.parent = ship
    cab = lambda k: rounded(0.5 - k, 0.6 - k, 0.1 - k / 2)
    for m in (loft("cabin", [(0.34, cab(0)), (0.68, cab(0.02))], printed("boat-cabin", 0.9)), loft("cabin roof", [(0.67, cab(-0.05)), (0.70, cab(-0.07)), (0.73, cab(-0.02)), (0.75, cab(0.12))], enamel(ORANGE, 1.4), caps=(enamel(ORANGE), enamel(ORANGE, 1.4)), smooth=60)):
        put(m, (0.2, 0, 0), parent=ship)
    for z0, z1, c in ((0.74, 0.88, RED), (0.88, 0.96, CREAM), (0.96, 1.06, INK)):
        put(loft("funnel", [(z0, ring(0.105)), (z1, ring(0.105))], enamel(c, 1.3), caps=(None, enamel(INK))), (0.06, 0, 0), parent=ship)
    k = key("boat key", 0.38, ship)
    k.location, k.rotation_euler = (0.33, 0, 0.74), (0, 0, math.radians(70))
    for x, y in ((0.62, 0), (-0.78, 0.2), (-0.78, -0.2)):
        put(drum("bollard", 0.035, 0.34, 0.44, BRASS(), 16), (x, y, 0), parent=ship)


def bridge():
    b = TOWN["bridge"]
    x0, x1 = b["deck"]["x"]
    y0, y1 = b["deck"]["y"]
    span, wide = x1 - x0, y1 - y0
    leaf = group("bridge leaf", b["hinge"], 0, MOMENT["bridge"])
    under, deck = printed("bridge-under", 1.0, emboss=0.04, gloss=0.5), printed("bridge-deck", 1.0, emboss=0.03)
    w = wide / 2 - 0.02
    panel("under", [(0, w, -0.06), (span, w, -0.06), (span, -w, -0.06), (0, -w, -0.06)], under, 0.02).parent = leaf
    panel("deck", [(0, -w, 0.0), (span, -w, 0.0), (span, w, 0.0), (0, w, 0.0)], deck, 0.02).parent = leaf
    trim = enamel(YELLOW, 1.7)
    for s in (-1, 1):
        wire("leaf hem", [(0.0, s * w, -0.03), (span, s * w, -0.03)], 0.042, trim).parent = leaf
        wire("leaf rail", [(0.02, s * 0.3, 0.02), (span, s * 0.3, 0.02)], 0.036, STEEL(), squash=1.2).parent = leaf
    wire("leaf nose", [(span, -w, -0.03), (span, w, -0.03)], 0.042, trim).parent = leaf
    _, fy, fz = b["frame"]
    frame = group("bridge frame", b["hinge"])
    post, beam = printed("bridge-post", 1.2), printed("bridge-beam", 1.2)
    for s in (-1, 1):
        put(loft("post", [(0, rounded(0.2, 0.13, 0.025, 3)), (fz - 0.16, rounded(0.2, 0.13, 0.025, 3))], post, repeat=2, caps=(post, post)), (-0.02, s * (fy / 2 + 0.005), 0), parent=frame)
        put(loft("post foot", [(0, rounded(0.34, 0.22, 0.05, 3)), (0.05, rounded(0.34, 0.22, 0.05, 3)), (0.06, rounded(0.3, 0.18, 0.04, 3))], enamel(NAVY, 1.5), caps=(None, enamel(NAVY, 1.5))), (-0.02, s * (fy / 2 + 0.005), 0), parent=frame)
        put(wheel("pulley", 0.13, 0.05, BRASS(), BRASS(), frame, (-0.02, s * (fy / 2 + 0.1), fz - 0.12)), (-0.02, s * (fy / 2 + 0.1), fz - 0.12)).rotation_euler = (math.radians(-90 * s), 0, 0)
        a = math.radians(MOMENT["bridge"])
        tip = (math.cos(a) * span * 0.93, s * (wide / 2 - 0.02), math.sin(a) * span * 0.93)
        wire("chain", [(0, s * (fy / 2 - 0.02), fz - 0.08), tip], 0.012, STEEL()).parent = frame
    plate = cut("beam", rounded(fy + 0.18, 0.24, 0.05, 4), [], 0.16, beam, 0.02)
    plate.rotation_euler = (math.radians(90), 0, math.radians(90))
    plate.location = (-0.02, 0, fz - 0.10)
    plate.parent = frame
    k = key("bridge key", 0.42, frame)
    k.location, k.rotation_euler = (-0.02, 0, fz), (0, 0, math.radians(80))


def crane():
    c = TOWN["crane"]
    foot = group("crane", c["at"])
    loft("crane drum", [(0, ring(0.45)), (0.03, ring(0.45)), (0.05, ring(0.43)), (0.27, ring(0.43)), (0.30, ring(0.40))], printed("crane-drum", 1.2), caps=(None, enamel("#5e6f86", 1.2))).parent = foot
    top = group("crane top", c["at"], MOMENT["crane"]["faces"])
    cab = lambda k: rounded(0.74 - k, 0.62 - k, 0.08 - k / 2)
    orange, navy = enamel(ORANGE, 1.3), enamel(NAVY, 1.4)
    parts = [
        loft("crane cab", [(0.30, cab(0)), (0.92, cab(0.02))], printed("crane-cab", 1.0)),
        loft("crane roof", [(0.90, cab(-0.05)), (0.93, cab(-0.07)), (0.96, cab(-0.03)), (0.99, cab(0.14))], navy, caps=(navy, navy), smooth=60),
        loft("crane mast", [(0.97, rounded(0.32, 0.32, 0.03, 3)), (2.32, rounded(0.24, 0.24, 0.03, 3))], printed("crane-mast", 1.2), repeat=4, caps=(orange, orange)),
    ]
    arm = math.dist(c["swing"]["points"][0][:2], c["at"][:2])
    tip, back, mid = arm + 0.1, -0.62, c["height"] - 0.10
    n = 8
    for s in (-1, 1):
        low = [(back, -0.09), (tip - 0.05, -0.06), (tip, -0.02), (tip, 0.06), (tip - 0.05, 0.10), (back, 0.11)]
        holes = [circle(0.32 + i * (tip - 0.62) / (n - 1), 0.012, 0.062 - i * 0.003, 20) for i in range(n)]
        web = cut("crane web", low, holes, 0.022, printed("crane-arm", 1.3, emboss=0), 0.005)
        web.rotation_euler = (math.radians(90), 0, 0)
        web.location = (0, s * 0.10, mid)
        parts.append(web)
    parts.append(put(cut("crane flange", [(back, -0.115), (tip - 0.04, -0.115), (tip - 0.04, 0.115), (back, 0.115)], [circle(0.38 + i * (tip - 0.74) / 6, 0, 0.055, 18) for i in range(7)], 0.022, orange, 0.005), (0, 0, mid + 0.105)))
    parts.append(put(loft("weight", [(-0.17, rounded(0.36, 0.34, 0.05, 3)), (0.13, rounded(0.36, 0.34, 0.05, 3))], navy, caps=(navy, navy)), (back + 0.15, 0, mid)))
    sheave = wheel("sheave", 0.1, 0.06, BRASS(), BRASS(), None, (arm, 0, mid))
    parts.append(sheave)
    parts.append(wire("rope", [(arm, 0, mid - 0.05), (arm, 0, 1.55)], 0.012, STEEL()))
    parts.append(wire("hook", [(arm, 0, 1.58), (arm, 0, 1.48), (arm + 0.05, 0, 1.42), (arm + 0.05, 0, 1.36), (arm, 0, 1.32), (arm - 0.05, 0, 1.36)], 0.02, BRASS()))
    parts.append(put(drum("hook block", 0.05, 1.54, 1.66, enamel(RED), 20), (arm, 0, 0)))
    for p in parts:
        p.parent = top
    k = key("crane key", 0.44, top)
    k.location, k.rotation_euler = (0, 0, 2.5), (0, 0, math.radians(-40))
    x, y, z = MOMENT["crane"]["crate"]
    s, h = c["crate"]["size"][0] / 2 - 0.02, c["crate"]["size"][2] - 0.02
    print_ = printed("crate", 1.0)
    crate = group("crate", (x, y, z), 0)
    q = [(-s, -s), (s, -s), (s, s), (-s, s)]
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        panel("crate side", [(*a, 0.0), (*b, 0.0), (*b, h), (*a, h)], print_, 0.03).parent = crate
    panel("crate lid", [(*p, h) for p in q], print_, 0.03).parent = crate


def mill():
    m = TOWN["mill"]
    tower = group("mill", m["at"], m["faces"])
    eight = lambda r: ring(r / math.cos(math.pi / 8), 8, math.pi / 8)
    wall = printed("mill", 0.95, emboss=0.025)
    loft("mill tower", [(0.0, eight(0.72)), (0.58, eight(0.68)), (2.3, eight(0.47))], wall, v=[0, 0.252, 1]).parent = tower
    loft("mill step", [(0, eight(0.78)), (0.05, eight(0.78)), (0.07, eight(0.74))], enamel(NAVY, 1.5), caps=(None, enamel(NAVY))).parent = tower
    gallery = enamel(YELLOW, 1.5)
    loft("gallery", [(0.60, eight(0.68)), (0.62, eight(0.86)), (0.66, eight(0.86)), (0.67, eight(0.70))], gallery, caps=(None, None)).parent = tower
    cap = printed("mill-cap", 1.1)
    loft("mill cap", [(2.27, ring(0.56, 32)), (2.31, ring(0.58, 32)), (2.45, ring(0.55, 32)), (2.68, ring(0.42, 32)), (2.86, ring(0.22, 32)), (2.95, ring(0.05, 32))], cap, repeat=2, caps=(enamel(INK), cap), smooth=60).parent = tower
    wire("cap hem", [(*p, 2.31) for p in ring(0.585, 40)], 0.026, enamel(CREAM, 1.8), closed=True).parent = tower
    loft("finial", [(2.92, ring(0.03, 20)), (2.98, ring(0.065, 20)), (3.05, ring(0.065, 20)), (3.10, ring(0.02, 20))], BRASS(), caps=(BRASS(), BRASS()), smooth=80).parent = tower
    reach = math.dist(m["hub"][:2], m["at"][:2])
    hub = group("mill hub", (reach, 0, m["hub"][2]), parent=tower)
    shaft = drum("shaft", 0.05, -0.55, 0.08, STEEL(), 18)
    boss = loft("boss", [(-0.03, ring(0.15)), (0.05, ring(0.15)), (0.09, ring(0.11)), (0.11, ring(0.04))], BRASS(), caps=(BRASS(), BRASS()), smooth=60)
    for p in (shaft, boss):
        p.rotation_euler = (0, math.radians(90), 0)
        p.parent = hub
    turn = MOMENT["mill"]["turned"]
    R = m["sails"]
    cloth = printed("sail", 1.2, emboss=0.012)
    for q in range(4):
        spin = group("sail", parent=hub)
        spin.rotation_euler = (math.radians(turn + 90 * q), 0, 0)
        holes = []
        for c in range(4):
            x, y = 0.28 + c * 0.262, -0.125
            holes.append([(x, y), (x + 0.20, y), (x + 0.20, y + 0.135), (x, y + 0.135)])
        blade = cut("blade", [(0.2, -0.17), (R - 0.02, -0.17), (R, -0.15), (R, 0.15), (R - 0.02, 0.17), (0.2, 0.17)], holes, 0.022, cloth, 0.005, ((0.2, 0.17), (R, -0.17)))
        # x of the blade runs out along the spoke, its face looks along +x of the hub
        blade.matrix_local = Matrix(((0, 0.18, 1, 0.03), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        blade.parent = spin
        wire("spoke", [(0.045, 0.0, 0.0), (0.045, R * 0.96, 0.0)], 0.022, enamel(RED, 1.4)).parent = spin
    k = key("mill key", 0.6, tower)
    k.rotation_euler = (math.radians(90), 0, math.radians(45 + 90))
    k.location = (math.cos(math.radians(45)) * 0.70, math.sin(math.radians(45)) * 0.70, 0.34)


def signal():
    s = TOWN["signal"]
    base = group("signal", s["at"], s["faces"])
    navy = enamel(NAVY, 1.4)
    loft("signal foot", [(0, ring(0.30)), (0.04, ring(0.30)), (0.06, ring(0.27)), (0.20, ring(0.17)), (0.22, ring(0.12))], navy, caps=(None, navy), smooth=40).parent = base
    loft("signal post", [(0.2, rounded(0.17, 0.17, 0.03, 3)), (s["height"] - 0.05, rounded(0.13, 0.13, 0.03, 3))], printed("signal-post", 1.3), caps=(None, navy)).parent = base
    loft("signal cap", [(s["height"] - 0.07, ring(0.10, 24)), (s["height"] - 0.03, ring(0.12, 24)), (s["height"] + 0.06, ring(0.03, 24)), (s["height"] + 0.09, ring(0.03, 24))], enamel(RED, 1.4), caps=(navy, enamel(RED))).parent = base
    arm = group("signal arm", (0, -0.10, s["height"] - 0.32), 0, MOMENT["signal"], base)
    blade = cut("arm", [(0.0, -0.10), (s["arm"] - 0.02, -0.14), (s["arm"], -0.12), (s["arm"], 0.12), (s["arm"] - 0.02, 0.14), (0.0, 0.10), (-0.09, 0.05), (-0.09, -0.05)], [], 0.03, printed("signal-arm", 1.2), 0.008, ((0, -0.14), (s["arm"], 0.14)))
    blade.rotation_euler = (math.radians(90), 0, 0)
    blade.parent = arm
    pin = drum("arm pin", 0.05, -0.05, 0.06, BRASS(), 20)
    pin.rotation_euler = (math.radians(90), 0, 0)
    pin.parent = arm
    k = key("signal key", 0.36, base)
    k.location, k.rotation_euler = (0.0, -0.21, 0.13), (math.radians(60), 0, 0)


def trees():
    leaf = printed("tree", 1.3, emboss=0.02)
    for x, y, h in ((-6.2, 0.1, 0.62), (-6.15, -2.55, 0.66), (-1.05, 2.95, 0.6), (3.2, 1.7, 0.6), (-5.35, -2.9, 0.48), (3.15, 0.75, 0.46)):
        spot = group("tree", (x, y, 0), 20 + 40 * x)
        r = h * 0.36
        crown = [(math.cos(a) * r * (1 + 0.07 * math.cos(7 * a)), h * 0.62 + math.sin(a) * r * 1.05 * (1 + 0.07 * math.cos(7 * a))) for a in (math.radians(-75 + i * 330 / 60) for i in range(61))]
        shape = [(0.035, 0.0), (0.035, h * 0.25), *crown, (-0.035, h * 0.25), (-0.035, 0.0)]
        for turn in (0, 90):
            leafy = cut("leaf", shape, [], 0.016, leaf, 0.003, ((-h * 0.42, 0), (h * 0.42, h * 1.04)))
            leafy.rotation_euler = (math.radians(90), 0, math.radians(turn))
            leafy.parent = spot
        tabs("tree tabs", [((0.0, 0.0, 0), 0), ((0.0, 0.0, 0), 90), ((0, 0, 0), 180)], STEEL(), (0.06, 0.05)).parent = spot


def big_key():
    k = TOWN["key"]
    # the ears lie flat, so the camera above sees the whole key
    made = key("town key", 1.24, None)
    made.rotation_euler = (math.radians(90), 0, math.radians(90))
    made.location = k["at"]


def town():
    for part in (tray, rails, buildings, trees, tram, flour, boat, bridge, crane, mill, signal, big_key):
        part()
