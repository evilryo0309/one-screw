"""The town on the island: seven moving parts, five houses, the dial, the screw and the key."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import kit
import land
from kit import bar, box, group, loft, mesh, outline, paint, quads, ring, tube

TOWN = land.TOWN


def P():
    """Every paint in one place."""
    return dict(
        red=paint("red", (0.62, 0.030, 0.018), 0.34, worn=(0.36, 0.030, 0.020), amount=0.5, scale=4, coat=0.3),
        cream=paint("cream", (0.80, 0.66, 0.43), 0.45, worn=(0.60, 0.44, 0.26), scale=5),
        white=paint("white", (0.82, 0.78, 0.68), 0.6, worn=(0.55, 0.44, 0.32), amount=0.45, scale=4),
        lime=paint("lime", (0.84, 0.78, 0.66), 0.9, worn=(0.50, 0.38, 0.25), amount=0.55, scale=2.6, bump=0.008),
        ochre=paint("ochre", (0.74, 0.44, 0.17), 0.9, worn=(0.48, 0.25, 0.10), amount=0.5, scale=2.6, bump=0.008),
        rose=paint("rose", (0.68, 0.33, 0.23), 0.9, worn=(0.44, 0.20, 0.13), amount=0.5, scale=2.6, bump=0.008),
        yellow=paint("yellow", (0.86, 0.46, 0.02), 0.38, worn=(0.50, 0.22, 0.02), amount=0.45, scale=5, coat=0.3),
        blue=paint("blue", (0.018, 0.13, 0.40), 0.35, worn=(0.02, 0.07, 0.18), amount=0.5, scale=4, coat=0.3),
        mint=paint("mint", (0.30, 0.52, 0.44), 0.5, metal=0.0, worn=(0.36, 0.14, 0.05), amount=0.55, scale=6),
        lead=paint("lead", (0.90, 0.17, 0.02), 0.55, worn=(0.55, 0.12, 0.03), amount=0.4, scale=5),
        iron=paint("iron", (0.055, 0.055, 0.060), 0.55, 0.3, worn=(0.16, 0.07, 0.035), amount=0.5, scale=7),
        rail=paint("rail", (0.62, 0.56, 0.50), 0.22, 0.95, worn=(0.40, 0.24, 0.15), amount=0.3, scale=9),
        tie=paint("tie", (0.200, 0.140, 0.095), 0.9, worn=(0.33, 0.255, 0.18), amount=0.7, scale=3),
        wood=paint("wood", (0.25, 0.145, 0.075), 0.85, worn=(0.13, 0.075, 0.045), scale=5, bump=0.006, stretch=(1, 6, 6)),
        plank=paint("plank", (0.46, 0.30, 0.17), 0.85, worn=(0.24, 0.15, 0.09), scale=6, bump=0.005, stretch=(6, 1, 6)),
        slate=paint("slate", (0.115, 0.125, 0.145), 0.55, worn=(0.24, 0.22, 0.17), amount=0.6, scale=5),
        clay=paint("clay", (0.52, 0.165, 0.065), 0.8, worn=(0.30, 0.10, 0.05), amount=0.6, scale=5),
        moss=paint("moss", (0.24, 0.23, 0.14), 0.85, worn=(0.12, 0.13, 0.05), amount=0.6, scale=4),
        stone=paint("stone", (0.43, 0.375, 0.30), 0.9, worn=(0.21, 0.17, 0.125), amount=0.6, scale=4, bump=0.012),
        tide=paint("tide", (0.105, 0.095, 0.075), 0.5, worn=(0.05, 0.07, 0.03), amount=0.7, scale=5, bump=0.012),
        flour=paint("flour", (0.86, 0.79, 0.66), 0.95, worn=(0.66, 0.54, 0.38), amount=0.4, scale=6),
        glass=paint("glass", (0.030, 0.045, 0.055), 0.08, worn=(0.05, 0.05, 0.05)),
        lamp=paint("lamp", (1.0, 0.52, 0.16), 0.5, worn=(1.0, 0.40, 0.09), amount=0.5, scale=9, glow=2.6),
        hot=paint("hot", (1.0, 0.60, 0.22), 0.5, worn=(1.0, 0.60, 0.22), glow=14.0),
        brass=paint("brass", (0.86, 0.44, 0.095), 0.26, 1.0, worn=(0.50, 0.23, 0.05), amount=0.5, scale=3),
        bronze=paint("bronze", (0.13, 0.33, 0.26), 0.55, 0.45, worn=(0.50, 0.27, 0.10), amount=0.75, scale=3.6, bump=0.012),
        canvas=kit.leafy("canvas", (0.80, 0.68, 0.48), (0.95, 0.66, 0.34), 0.5),
        amber=amber(),
        pool=paint("pool", (0.012, 0.085, 0.095), 0.06, worn=(0.02, 0.14, 0.14), amount=0.6, scale=3),
        pale=paint("pale", (0.60, 0.53, 0.42), 0.9, worn=(0.36, 0.29, 0.20), amount=0.6, scale=3.5, bump=0.012),
        inlay=paint("inlay", (0.055, 0.045, 0.040), 0.7),
    )


def amber():
    """Old sea amber. The low sun goes in on one side of a block and lights the other side from within."""
    mat, nt, bsdf = kit._nodes("amber")
    glow = nt.nodes.new("ShaderNodeVertexColor")
    glow.layer_name = "tint"
    cloud = kit.ramp(nt, kit.grain(nt, 4.5, 5, 1.5), 0.40, 0.70)
    colour = kit.blend(nt, cloud, (0.62, 0.17, 0.010), (0.26, 0.045, 0.004))
    inside = nt.nodes.new("ShaderNodeMix")
    inside.data_type, inside.blend_type = "RGBA", "MULTIPLY"
    inside.inputs[0].default_value = 0.75
    nt.links.new(glow.outputs[0], inside.inputs[6])
    nt.links.new(kit.blend(nt, cloud, (1, 1, 1), (0.42, 0.26, 0.20)), inside.inputs[7])
    nt.links.new(colour, bsdf.inputs["Base Color"])
    nt.links.new(inside.outputs[2], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Coat Weight"].default_value = 0.6
    bsdf.inputs["IOR"].default_value = 1.54
    return mat


def honey(block, middle, away, half, strong):
    """Paints how much light has come through at each corner of an amber block."""
    data = block.data
    layer = data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    dark, bright = np.array((0.16, 0.018, 0.0)), np.array((1.35, 0.56, 0.055))
    for v, c in zip(data.vertices, layer.data):
        t = ((v.co.x - middle[0]) * away[0] + (v.co.y - middle[1]) * away[1]) / half
        c.color = (*(kit.mix(dark, bright, min(max(0.36 + 0.64 * t, 0), 1)) * strong), 1)


# ---------- the ways ----------
def ways(p):
    rail_mat, tie_mat = p["rail"], p["tie"]
    for name, track in TOWN["tracks"].items():
        pts = [Vector(q[:2]) for q in track["points"]]
        n = len(pts)
        side = []
        for i in range(n):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            side.append((d, Vector((-d.y, d.x))))
        for s in (-0.3, 0.3):
            verts, faces = [], []
            for q, (_, m) in zip(pts, side):
                for off, z in ((-0.024, 0.0), (-0.016, 0.055), (0.016, 0.055), (0.024, 0.0)):
                    v = q + m * (s + off)
                    verts.append((v.x, v.y, z))
            for i in range(n - 1):
                for k in range(3):
                    faces.append((i * 4 + k, i * 4 + k + 1, i * 4 + k + 5, i * 4 + k + 4))
            mesh(f"{name} rail", verts, faces, rail_mat)
        verts, faces = [], []
        length, walked, last = track["length"], 0.0, None
        rng = np.random.default_rng(3)
        for i in range(n):
            if last is not None:
                walked += (pts[i] - last).length
            last = pts[i]
            if i % 2 or (name == "tram" and 0.50 < pts[i].x < 2.10):
                continue
            d, m = side[i]
            d = (d + m * rng.normal(0, 0.03)).normalized()
            m = Vector((-d.y, d.x))
            q = pts[i] + d * rng.normal(0, 0.006)
            base = len(verts)
            for z in (-0.02, 0.014):
                for a, b in ((-0.030, -0.40), (0.030, -0.40), (0.030, 0.40), (-0.030, 0.40)):
                    v = q + d * a + m * b
                    verts.append((v.x, v.y, z))
            faces += [tuple(base + k for k in f) for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        mesh(f"{name} ties", verts, faces, tie_mat)
    for x, y in ((-4.4, 3.42), (4.2, 3.22)):
        stop = group("buffer", (x, y, 0))
        box((-0.36, 0.36), (-0.04, 0.05), (0.16, 0.27), p["red"], stop)
        for s in (-0.27, 0.27):
            bar((s, 0, 0), (s, 0, 0.27), 0.05, p["iron"], stop)


def quays(p):
    """Stone walls along the canal, with a course line and iron rings."""
    rng = np.random.default_rng(8)
    for x0, x1, south, north in ((0.40, 0.56, -1.72, 2.82), (2.04, 2.20, -1.58, 1.64)):
        y = south
        while y < north - 0.05:
            wide = rng.uniform(0.24, 0.42)
            if y + wide > north - 0.15:
                wide = north - y
            lift = rng.uniform(-0.012, 0.012)
            box((x0, x1), (y + 0.008, y + wide - 0.008), (-0.12, 0.025 + lift), p["stone"], soft=0.02, name="coping")
            y += wide
        face = 0.55 if x0 < 1 else 2.05
        for k, (low, high) in enumerate(((-0.24, -0.125), (-0.40, -0.25))):
            y = south + 0.02 + 0.06 * k
            while y < north - 0.10:
                wide = rng.uniform(0.18, 0.34)
                push = rng.uniform(-0.012, 0.004) * (1 if x0 < 1 else -1)
                box((face - 0.10 + push, face + 0.0 + push) if x0 < 1 else (face + push, face + 0.10 + push), (y + 0.006, y + wide - 0.006), (low, high - 0.006), p["stone"] if k == 0 else p["tide"], soft=0.015, name="wall")
                y += wide
    for x in (0.47, 2.13):
        for y in (-1.62, 1.0, 1.9, 2.6) if x < 1 else (0.6, 1.4):
            b = group("bollard", (x, y, 0.02))
            loft([(0, ring(0.045, 10)), (0.08, ring(0.035, 10)), (0.10, ring(0.055, 10)), (0.13, ring(0.045, 10))], p["iron"], b)


# ---------- houses ----------
def shingles(name, a, b, c, d, mat, parent, course=0.105, thick=0.018, seed=0):
    """A roof plane made of courses of tiles. a, b: eave ends. d, c: ridge ends above them."""
    a, b, c, d = (Vector(v) for v in (a, b, c, d))
    rng = np.random.default_rng(seed)
    up = ((d - a) + (c - b)) / 2
    rows = max(2, round(up.length / course))
    normal = (b - a).cross(d - a).normalized()
    verts, faces = [], []
    for r in range(rows):
        t0, t1 = r / rows, min((r + 1.25) / rows, 1.0)
        left0, right0 = a.lerp(d, t0), b.lerp(c, t0)
        left1, right1 = a.lerp(d, t1), b.lerp(c, t1)
        wide = (right0 - left0).length
        n = max(1, round(wide / 0.095))
        cuts = np.linspace(0, 1, n + 1)
        if r % 2 and n > 1:
            cuts = np.concatenate([[0], (cuts[:-1] + cuts[1:]) / 2, [1]])
        for u, v in zip(cuts[:-1], cuts[1:]):
            gap = 0.05 / n
            jig = normal * (thick * rng.uniform(0.75, 1.35))
            drop = (left0 - left1).normalized() * rng.uniform(0, 0.012)
            p0, p1 = left0.lerp(right0, u + gap) + drop, left0.lerp(right0, v - gap) + drop
            p2, p3 = left1.lerp(right1, v - gap), left1.lerp(right1, u + gap)
            i = len(verts)
            verts += [p0 + jig, p1 + jig, p2 + normal * 0.003, p3 + normal * 0.003, p0, p1]
            faces += [(i, i + 1, i + 2, i + 3), (i + 4, i + 5, i + 1, i)]
    mesh(name, verts, faces, mat, None, None, parent)


def window(parent, p, at, turn, w, h, lit=True, shutters=None):
    """A window on a wall. `turn` is the way it looks, in degrees."""
    g = group("window", at, turn, parent=parent)
    box((-0.01, 0.012), (-w / 2, w / 2), (0, h), p["lamp"] if lit else p["glass"], g, 0.002)
    f = 0.016
    for y in (-w / 2, w / 2):
        bar((0.012, y, -0.01), (0.012, y, h + 0.01), f * 1.3, p["white"], g)
    bar((0.012, 0, 0), (0.012, 0, h), f * 0.7, p["white"], g)
    bar((0.012, -w / 2, h * 0.52), (0.012, w / 2, h * 0.52), f * 0.7, p["white"], g)
    box((0, 0.035), (-w / 2 - 0.03, w / 2 + 0.03), (-0.03, -0.004), p["stone"], g, 0.004)
    box((0, 0.022), (-w / 2 - 0.02, w / 2 + 0.02), (h, h + 0.025), p["wood"], g, 0.004)
    if shutters:
        for y in (-w / 2 - w * 0.29, w / 2 + w * 0.29):
            box((0.002, 0.018), (y - w * 0.22, y + w * 0.22), (-0.005, h + 0.005), p[shutters], g, 0.003)


def door(parent, p, at, turn, w, h, colour):
    g = group("door", at, turn, parent=parent)
    box((-0.01, 0.018), (-w / 2, w / 2), (0, h), p[colour], g, 0.004)
    for y in (-w / 2 - 0.012, w / 2 + 0.012):
        bar((0.015, y, 0), (0.015, y, h + 0.012), 0.022, p["white"], g)
    box((-0.005, 0.028), (-w / 2 - 0.025, w / 2 + 0.025), (h, h + 0.028), p["white"], g, 0.004)
    box((0, 0.10), (-w / 2 - 0.03, w / 2 + 0.03), (-0.01, 0.03), p["stone"], g, 0.008)


def house(name, at, faces, long, deep, eave, top, wall, roof, p, over=0.075, hip=0.0, seed=1):
    """Walls, a stone foot and a tiled roof. `long` runs along x, the ridge too."""
    g = group(name, at, faces)
    x, y = long / 2, deep / 2
    box((-x - 0.02, x + 0.02), (-y - 0.02, y + 0.02), (-0.05, 0.10), p["stone"], g, 0.012, "foot")
    gable = eave + (top - eave) * (1 - 0.02)
    verts = [(-x, -y, 0.05), (x, -y, 0.05), (x, y, 0.05), (-x, y, 0.05), (-x, -y, eave), (x, -y, eave), (x, y, eave), (-x, y, eave), (-x, 0, gable), (x, 0, gable)]
    if hip:
        verts[8], verts[9] = (-x + hip, 0, gable), (x - hip, 0, gable)
    mesh(name + " walls", verts, [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7)], p[wall], parent=g)
    slope = (top - eave) / y
    low = eave - over * slope
    ex = x + over * (1 if not hip else 1)
    ridge = x + over - (hip + over if hip else 0)
    shingles(name + " roof", (-ex, -y - over, low), (ex, -y - over, low), (ridge, 0, top), (-ridge, 0, top), p[roof], g, seed=seed)
    shingles(name + " roof", (ex, y + over, low), (-ex, y + over, low), (-ridge, 0, top), (ridge, 0, top), p[roof], g, seed=seed + 1)
    if hip:
        shingles(name + " hip", (ex, -y - over, low), (ex, y + over, low), (ridge, 0.001, top), (ridge, -0.001, top), p[roof], g, seed=seed + 2)
        shingles(name + " hip", (-ex, y + over, low), (-ex, -y - over, low), (-ridge, -0.001, top), (-ridge, 0.001, top), p[roof], g, seed=seed + 3)
    else:
        for s in (-1, 1):
            for t in (-1, 1):
                bar((s * (ex - 0.012), t * (y + over), low - 0.012), (s * (ex - 0.012), 0, top - 0.012), 0.035, p["white"], g)
    tube([(-ridge - 0.01, 0, top + 0.012), (ridge + 0.01, 0, top + 0.012)], 0.030, p[roof], g, 6)
    return g


def chimney(g, p, x, y, z0, z1, w=0.13, pots=1):
    box((x - w / 2, x + w / 2), (y - w / 2, y + w / 2), (z0, z1), p["stone"], g, 0.01)
    box((x - w / 2 - 0.02, x + w / 2 + 0.02), (y - w / 2 - 0.02, y + w / 2 + 0.02), (z1 - 0.04, z1), p["stone"], g, 0.01)
    for i in range(pots):
        o = (i - (pots - 1) / 2) * 0.07
        t = group("pot", (x, y + o, z1), parent=g)
        loft([(0, ring(0.030, 8)), (0.07, ring(0.024, 8))], p["clay"], t)


def bakery(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "bakery")
    g = house("bakery", b["at"], 90, 1.7, 1.1, 0.78, 1.46, "ochre", "clay", p, seed=4)
    # local x runs along the street, local -y looks at the rails
    front = -0.55
    door(g, p, (0.0, front, 0.09), -90, 0.24, 0.46, "blue")
    window(g, p, (-0.47, front, 0.26), -90, 0.34, 0.30)
    window(g, p, (0.47, front, 0.26), -90, 0.34, 0.30)
    for side, x in ((0, 0.85), (180, -0.85)):
        window(g, p, (x, 0.18, 0.30), side, 0.18, 0.26, True, "blue")
        window(g, p, (x, -0.22, 0.30), side, 0.18, 0.26, True, "blue")
        window(g, p, (x, 0, 0.84), side, 0.16, 0.20)
    # the striped awning
    n = 10
    for i in range(n):
        x0 = -0.72 + 1.44 * i / n
        x1 = x0 + 1.44 / n
        quads("awning", [((x0, front - 0.01, 0.70), (x0, front - 0.27, 0.57), (x1, front - 0.27, 0.57), (x1, front - 0.01, 0.70)), ((x0, front - 0.27, 0.57), (x0, front - 0.275, 0.53), (x1, front - 0.275, 0.53), (x1, front - 0.27, 0.57))], p["red"] if i % 2 else p["canvas"], g)
    for x in (-0.70, 0.70):
        bar((x, front, 0.55), (x, front - 0.26, 0.565), 0.014, p["iron"], g)
    chimney(g, p, -0.42, 0.22, 0.9, 1.72, 0.20, 2)
    # sacks and bread boxes by the door
    for x, y, s in ((-0.24, front - 0.12, 0.075), (-0.33, front - 0.14, 0.062), (0.25, front - 0.13, 0.07)):
        sack(g, p, (x, y, 0.0), s)
    return g


def sack(parent, p, at, r, lying=False):
    v, f = kit.lump(int(at[0] * 97) % 50 + 3, 2, 0.35, 1.0, faceted=False)
    v = np.sign(v) * np.abs(v) ** 0.62  # a stuffed bag has corners
    v = v * np.array((r * 0.92, r * 0.66, r * (0.52 if lying else 1.15))) + np.array(at) + np.array((0, 0, r * (0.6 if lying else 1.1)))
    return mesh("sack", v, [tuple(int(i) for i in t) for t in f], p["flour"], None, 80, parent)


def station(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "station")
    x0, y0, _ = b["at"]
    g = house("station", (x0, y0, 0), 0, 0.96, 0.66, 0.60, 1.02, "lime", "slate", p, seed=9)
    # the platform side looks at the tram line, to the north. The south side is what the cameras see.
    for side, y in ((-90, -0.33), (90, 0.33)):
        door(g, p, (0, y, 0.09), side, 0.20, 0.38, "mint")
        window(g, p, (-0.30, y, 0.24), side, 0.17, 0.25)
        window(g, p, (0.30, y, 0.24), side, 0.17, 0.25)
    window(g, p, (0.48, 0, 0.26), 0, 0.20, 0.25)
    face = group("clock", (0.485, 0, 0.70), parent=g)
    for r, d, m in ((0.105, 0.020, "iron"), (0.088, 0.030, "lamp")):
        c = [(d, r * math.cos(a), r * math.sin(a)) for a in (2 * math.pi * i / 20 for i in range(20))]
        mesh("clock", [(0, y, z) for _, y, z in c] + c, [tuple(range(20, 40))] + [(i, (i + 1) % 20, 20 + (i + 1) % 20, 20 + i) for i in range(20)], p[m], parent=face)
    bar((0.034, 0, 0), (0.034, 0.0, 0.068), 0.012, p["iron"], face)
    bar((0.034, 0, 0), (0.034, 0.045, -0.02), 0.012, p["iron"], face)
    chimney(g, p, -0.28, 0.0, 0.8, 1.16, 0.10)
    box((-0.64, 0.64), (0.40, 0.49), (0, 0.075), p["stone"], g, 0.01, "platform")


def boat_house(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "boat house")
    g = house("boat house", b["at"], 180, 0.80, 1.0, 0.52, 0.97, "wood", "moss", p, seed=12)
    # big doors look at the canal, to the west (local +x)
    for y in (-0.17, 0.17):
        box((0.39, 0.425), (y - 0.16, y + 0.16), (0.02, 0.50), p["blue"], g, 0.006)
        bar((0.43, y - 0.14, 0.05), (0.43, y + 0.14, 0.46), 0.022, p["white"], g)
    window(g, p, (0.0, 0.5, 0.24), 90, 0.22, 0.20)
    window(g, p, (-0.40, 0.0, 0.26), 180, 0.24, 0.20)
    # a rowing boat turned over on the grass
    v = [(-0.26, 0, 0), (0, 0.10, 0), (0.26, 0, 0), (0, -0.10, 0), (-0.17, 0, 0.085), (0.17, 0, 0.085)]
    o = group("rowing boat", (3.62, 2.60, 0.02), 72)
    mesh("hull", v, [(0, 4, 5, 2, 1), (0, 3, 2, 5, 4)], p["red"], parent=o)


def light(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "harbour light")
    g = group("harbour light", b["at"])
    v, f = kit.lump(11, 3, 0.3, 0.5)
    mesh("rock", v * np.array((0.42, 0.40, 0.22)) + np.array((0, 0, -0.03)), [tuple(int(i) for i in t) for t in f], p["stone"], parent=g)
    n = 20
    loft([(0.0, ring(0.215, n)), (0.10, ring(0.205, n)), (0.36, ring(0.178, n)), (0.36, ring(0.179, n)), (0.62, ring(0.155, n)), (0.62, ring(0.156, n)), (0.86, ring(0.138, n))], [p["lime"], p["red"]], g, mats=[0, 0, 0, 1, 1, 0], smooth=40)
    loft([(0.86, ring(0.20, n)), (0.90, ring(0.21, n))], p["stone"], g)
    for i in range(10):
        a = 2 * math.pi * i / 10
        bar((0.195 * math.cos(a), 0.195 * math.sin(a), 0.90), (0.195 * math.cos(a), 0.195 * math.sin(a), 0.99), 0.012, p["white"], g)
    tube([(0.195 * math.cos(a), 0.195 * math.sin(a), 0.99) for a in (2 * math.pi * i / 20 for i in range(21))], 0.009, p["white"], g, 4)
    loft([(0.90, ring(0.095, 12)), (1.09, ring(0.095, 12))], p["hot"], g)
    for i in range(6):
        a = 2 * math.pi * i / 6
        bar((0.105 * math.cos(a), 0.105 * math.sin(a), 0.90), (0.105 * math.cos(a), 0.105 * math.sin(a), 1.10), 0.014, p["iron"], g)
    loft([(1.09, ring(0.15, 16)), (1.12, ring(0.145, 16)), (1.22, ring(0.075, 16)), (1.28, ring(0.03, 16)), (1.38, ring(0.008, 16))], p["red"], g)
    window(g, p, (0.19, 0, 0.42), 0, 0.07, 0.11)
    door(g, p, (0.0, -0.205, 0.05), -90, 0.12, 0.24, "blue")


def hotel(p):
    b = next(b for b in TOWN["buildings"] if b["id"] == "beach hotel")
    x0, y0, _ = b["at"]
    g = house("beach hotel", (x0, y0, 0), 0, 1.12, 0.98, 0.78, 1.14, "rose", "slate", p, hip=0.42, seed=17)
    for x in (-0.38, 0.0, 0.38):
        window(g, p, (x, -0.49, 0.47), -90, 0.15, 0.22, x != 0, "white")
        if x:
            window(g, p, (x, -0.49, 0.14), -90, 0.15, 0.22, True, "white")
    door(g, p, (0, -0.49, 0.08), -90, 0.18, 0.30, "blue")
    for y in (-0.27, 0.0, 0.27):
        window(g, p, (0.56, y, 0.47), 0, 0.14, 0.22, y != 0.27, "white")
        window(g, p, (0.56, y, 0.14), 0, 0.14, 0.22, True, "white")
    chimney(g, p, -0.22, 0.10, 0.95, 1.24, 0.10)
    # a deck to the beach
    box((0.56, 0.84), (-0.46, 0.46), (0.0, 0.07), p["plank"], g, 0.008)
    for x, y, c in ((5.60, -1.95, "red"), (5.85, -2.55, "yellow"), (5.45, -3.05, "blue")):
        parasol(p, x, y, c)


def parasol(p, x, y, colour):
    z = land.height_at([x], [y])[0][0]
    g = group("parasol", (x, y, z), 20, roll=8, lift=6)
    bar((0, 0, 0), (0, 0, 0.27), 0.014, p["white"], g)
    n = 10
    rim = [(0.17 * math.cos(a), 0.17 * math.sin(a), 0.225) for a in (2 * math.pi * i / n for i in range(n))]
    mesh("shade", rim + [(0, 0, 0.29)], [(i, (i + 1) % n, n) for i in range(n)], [p[colour], p["canvas"]], [i % 2 for i in range(n)], None, g)
    box((0.10, 0.30), (-0.05, 0.05), (0.02, 0.035), p["canvas"], g, 0.004)


# ---------- the seven moving parts ----------
def tram(p, at, faces):
    """Nose to +x."""
    g = group("tram", at, faces)
    n = 6
    plan = lambda dx, r, w: outline(-0.98 + dx, 0.98 - dx, -w, w, r, n)
    box((-0.80, 0.80), (-0.34, 0.34), (0.10, 0.20), p["iron"], g, 0.02)
    for x in (-0.52, -0.28, 0.28, 0.52):
        for y in (-0.31, 0.31):
            wheel(g, p, x, y, 0.115)
    loft([(0.17, plan(0.03, 0.27, 0.44)), (0.20, plan(0.0, 0.30, 0.465)), (0.50, plan(0.0, 0.30, 0.465)), (0.51, plan(-0.008, 0.30, 0.472)), (0.545, plan(-0.008, 0.30, 0.472)), (0.55, plan(0.0, 0.30, 0.46))], [p["red"], p["cream"]], g, mats=[0, 0, 0, 1, 1], smooth=40)
    # the glass band glows, because the lamps inside are already on
    loft([(0.55, plan(0.03, 0.28, 0.435)), (0.86, plan(0.03, 0.28, 0.435))], p["lamp"], g, smooth=40)
    for i in range(8):
        x = -0.66 + i * 1.32 / 7
        for y in (-0.445, 0.445):
            bar((x, y, 0.54), (x, y, 0.87), 0.042, p["red"], g)
    for s in (-1, 1):
        for a in (0.0, 38, -38, 78, -78):
            r = 0.27
            cx, cy = 0.68 + r * math.cos(math.radians(a)), (0.165 if a > 0 else -0.165 if a < 0 else 0) + r * math.sin(math.radians(a))
            bar((s * cx, cy, 0.54), (s * cx, cy, 0.87), 0.038, p["red"], g)
    # roof: a red shell, a cream rim, a lantern deck on top
    loft([(0.85, plan(-0.02, 0.32, 0.485)), (0.885, plan(-0.035, 0.33, 0.50)), (0.915, plan(-0.02, 0.32, 0.485))], p["cream"], g, smooth=40)
    loft([(0.915, plan(0.0, 0.30, 0.465)), (0.965, plan(0.06, 0.27, 0.40)), (1.00, plan(0.17, 0.22, 0.30))], p["red"], g, smooth=60)
    inner = lambda d: outline(-0.60 + d, 0.60 - d, -0.19 + d * 0.7, 0.19 - d * 0.7, 0.10 - d * 0.5, n)
    loft([(0.98, inner(0.0)), (1.07, inner(0.0))], p["lamp"], g, smooth=40)
    for i in range(7):
        x = -0.54 + i * 0.18
        for y in (-0.195, 0.195):
            bar((x, y, 0.98), (x, y, 1.07), 0.030, p["cream"], g)
    loft([(1.065, inner(-0.03)), (1.095, inner(-0.03)), (1.125, inner(0.06))], p["cream"], g, smooth=40)
    # the trolley pole leans back
    tube([(-0.10, 0, 1.12), (-0.10, 0, 1.18), (-0.86, 0, 1.40)], 0.013, p["iron"], g, 6)
    for x, m in ((0.985, "hot"), (-0.985, "red")):
        lamp = group("lamp", (x, 0, 0.36), 0 if x > 0 else 180, parent=g)
        c = [(0.0, 0.055 * math.cos(a), 0.055 * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
        mesh("rim", c + [(0.022, y * 0.8, z * 0.8) for _, y, z in c], [tuple(range(12, 24))] + [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)], p[m], parent=lamp)
        box((-0.02, 0.05), (-0.30, 0.30), (-0.20, -0.14), p["iron"], lamp, 0.015)
    return g


def wheel(g, p, x, y, r):
    c = [(x + r * math.cos(a), r + r * math.sin(a) + 0.0) for a in (2 * math.pi * i / 16 for i in range(16))]
    s = 0.03 if y > 0 else -0.03
    mesh("wheel", [(a, y - s, z) for a, z in c] + [(a, y + s, z) for a, z in c], [tuple(range(16)), tuple(range(16, 32))] + [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)], p["iron"], parent=g)


def flour_cart(p, at, faces):
    """A small yellow motor wagon with sacks behind the cab. Nose to +x."""
    g = group("flour cart", at, faces)
    for x in (-0.42, 0.40):
        for y in (-0.31, 0.31):
            wheel(g, p, x, y, 0.125)
    box((-0.78, 0.78), (-0.36, 0.36), (0.16, 0.25), p["iron"], g, 0.02)
    box((-0.79, 0.79), (-0.45, 0.45), (0.25, 0.31), p["yellow"], g, 0.02)
    # bed with boards
    for y in (-0.44, 0.42):
        box((-0.78, 0.18), (y, y + 0.03), (0.31, 0.50), p["yellow"], g, 0.008)
        for x in (-0.76, -0.45, -0.14, 0.14):
            bar((x, y + (0.035 if y > 0 else -0.005), 0.28), (x, y + (0.035 if y > 0 else -0.005), 0.53), 0.032, p["iron"], g)
    box((-0.79, -0.76), (-0.44, 0.45), (0.31, 0.50), p["yellow"], g, 0.008)
    rng = np.random.default_rng(2)
    for k, (x, y, z) in enumerate([(-0.60, -0.24, 0.31), (-0.60, 0.02, 0.31), (-0.60, 0.27, 0.31), (-0.33, -0.24, 0.31), (-0.33, 0.02, 0.31), (-0.33, 0.27, 0.31), (-0.06, -0.24, 0.31), (-0.06, 0.02, 0.31), (-0.06, 0.27, 0.31), (-0.48, -0.12, 0.47), (-0.48, 0.16, 0.47), (-0.20, -0.13, 0.47), (-0.20, 0.14, 0.47), (-0.34, 0.01, 0.62)]):
        s = sack(g, p, (0, 0, 0), 0.15, True)
        s.location, s.rotation_euler = (x, y, z), (0, 0, rng.uniform(-0.4, 0.4))
    # cab
    box((0.20, 0.76), (-0.42, 0.42), (0.31, 0.58), p["yellow"], g, 0.04)
    box((0.24, 0.72), (-0.38, 0.38), (0.57, 0.84), p["lamp"], g, 0.03)
    for x in (0.235, 0.725):
        for y in (-0.385, 0, 0.385):
            bar((x, y, 0.55), (x, y, 0.86), 0.045, p["yellow"], g)
    loft([(0.84, outline(0.14, 0.82, -0.46, 0.46, 0.08, 3)), (0.885, outline(0.14, 0.82, -0.46, 0.46, 0.08, 3)), (0.94, outline(0.24, 0.72, -0.34, 0.34, 0.06, 3))], p["yellow"], g, smooth=35)
    tube([(0.34, 0.24, 0.90), (0.34, 0.24, 1.05)], 0.032, p["iron"], g, 8)
    for y in (-0.27, 0.27):
        lamp = group("lamp", (0.77, y, 0.42), parent=g)
        c = [(0.012, 0.048 * math.cos(a), 0.048 * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
        mesh("glass", c, [tuple(range(12))], p["hot"], parent=lamp)
    return g


def boat(p, at, faces, crate_y):
    """A small coaster: hold in front of the wheelhouse is where the crate stands. Bow to +x."""
    g = group("boat", at, faces)
    def hull(inset, bow=0.90, stern=-0.86, beam=0.46):
        pts, n = [], 11
        side = []
        for i in range(n):
            t = i / (n - 1)
            x = stern + (bow - stern) * t
            w = beam * (1 - max(0, (t - 0.45) / 0.55) ** 2.1) ** 0.75 * (0.80 + 0.20 * min(1, t / 0.22))
            side.append((x * (1 - inset * 0.25), max(w - inset, 0.004)))
        return [(x, -w) for x, w in side] + [(x, w) for x, w in reversed(side)]
    sheer = [(-0.10, 0.17), (0.02, 0.10), (0.16, 0.05), (0.30, 0.015), (0.32, 0.0), (0.36, 0.0), (0.36, 0.035), (0.27, 0.045)]
    loft([(z, hull(i, 0.90 - i * 0.8)) for z, i in sheer], [p["lead"], p["blue"], p["white"], p["plank"]], g, mats=[0, 0, 1, 1, 2, 2, 2], smooth=40)
    n = 22
    top = hull(0.045)
    mesh("deck", [(x, y, 0.275) for x, y in top], [tuple(range(n))], p["plank"], parent=g)
    # wheelhouse towards the bow, where the crane never reaches
    box((0.12, 0.52), (-0.23, 0.23), (0.27, 0.52), p["white"], g, 0.03)
    box((0.15, 0.49), (-0.20, 0.20), (0.51, 0.70), p["lamp"], g, 0.02)
    for x in (0.145, 0.495):
        for y in (-0.205, 0, 0.205):
            bar((x, y, 0.50), (x, y, 0.72), 0.034, p["white"], g)
    loft([(0.70, outline(0.07, 0.57, -0.28, 0.28, 0.06, 3)), (0.735, outline(0.07, 0.57, -0.28, 0.28, 0.06, 3)), (0.765, outline(0.13, 0.51, -0.21, 0.21, 0.05, 3))], p["blue"], g, smooth=35)
    loft([(0.75, [(x + 0.20, y) for x, y in ring(0.072, 12)]), (0.93, [(x + 0.19, y) for x, y in ring(0.066, 12)]), (0.93, [(x + 0.19, y) for x, y in ring(0.068, 12)]), (0.99, [(x + 0.187, y) for x, y in ring(0.066, 12)])], [p["lead"], p["iron"]], g, mats=[0, 1, 1])
    tube([(0.60, 0, 0.28), (0.60, 0, 1.08)], [0.018, 0.010], p["white"], g, 6)
    bar((0.60, 0, 0.98), (0.86, 0, 0.37), 0.007, p["iron"], g)
    box((-0.72, 0.02), (-0.34, 0.34), (0.27, 0.315), p["wood"], g, 0.01, "hatch rim")
    for y in (-0.462, 0.462):
        for x in (-0.45, 0.0):
            t = [(x + 0.055 * math.cos(a), y, 0.22 + 0.055 * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(13))]
            tube(t, 0.018, p["iron"], g, 5)
    return g


def crate(p, at):
    w, h = TOWN["crane"]["crate"]["size"][0] / 2, TOWN["crane"]["crate"]["size"][2]
    g = group("crate", at)
    box((-w + 0.02, w - 0.02), (-w + 0.02, w - 0.02), (0.02, h - 0.02), p["wood"], g, 0.005)
    for k in range(5):
        z = 0.012 + k * (h - 0.02) / 5
        hi = z + (h - 0.02) / 5 - 0.012
        box((-w + 0.01, w - 0.01), (-w + 0.01, w - 0.01), (z, hi), p["plank"], g, 0.006)
    for x in (-w, w - 0.07):
        for y in (-w, w - 0.07):
            box((x, x + 0.07), (y, y + 0.07), (0, h), p["wood"], g, 0.006)
    for z in (0.0, h - 0.055):
        for s in (-1, 1):
            box((-w, w), (s * w - 0.02, s * w + 0.02), (z, z + 0.06), p["wood"], g, 0.006)
            box((s * w - 0.02, s * w + 0.02), (-w, w), (z, z + 0.06), p["wood"], g, 0.006)
    bar((-w + 0.05, -w + 0.05, h), (w - 0.05, w - 0.05, h), 0.045, p["wood"], g)
    return g


def lattice(a, b, wide, high, mat, parent, bays, w=0.035):
    """A steel girder of four chords and zigzag between a and b (b may be narrower)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < 0.9 else Vector((0, 1, 0))
    up = side.cross(d).normalized()
    end = lambda t, s, u: a.lerp(b, t) + side * s * (wide[0] * (1 - t) + wide[1] * t) / 2 + up * u * (high[0] * (1 - t) + high[1] * t) / 2
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for s, u in corners:
        bar(end(0, s, u), end(1, s, u), w, mat, parent)
    for i in range(bays):
        t0, t1 = i / bays, (i + 1) / bays
        for k in range(4):
            (s0, u0), (s1, u1) = corners[k], corners[(k + 1) % 4]
            if i % 2:
                s0, u0, s1, u1 = s1, u1, s0, u0
            bar(end(t0, s0, u0), end(t1, s1, u1), w * 0.6, mat, parent)
            bar(end(t1, *corners[k]), end(t1, *corners[(k + 1) % 4]), w * 0.6, mat, parent)


def bridge(p, lift):
    b = TOWN["bridge"]
    hx, hy, hz = b["hinge"]
    x1 = b["deck"]["x"][1] - hx
    leaf = group("leaf", b["hinge"], 0, 0, lift)
    n = 17
    for i in range(n):
        x = 0.01 + (x1 - 0.02) * i / n
        box((x, x + (x1 - 0.02) / n - 0.012), (-0.54, 0.54), (-0.035, 0.012), p["plank"], leaf, 0.004)
    for y in (-0.60, 0.545):
        box((0, x1), (y, y + 0.055), (-0.075, 0.055), p["white"], leaf, 0.008)
    box((0.02, x1 - 0.02), (-0.54, 0.54), (-0.075, -0.045), p["lead"], leaf, 0.004)
    box((x1 - 0.035, x1), (-0.60, 0.60), (-0.075, 0.03), p["lead"], leaf, 0.006)
    for y in (-0.3, 0.3):
        box((0, x1), (y - 0.022, y + 0.022), (0.0, 0.055), p["rail"], leaf, 0.006)
    # portal
    g = group("portal", (hx, hy, 0))
    top = b["frame"][2]
    for y in (-0.65, 0.65):
        box((-0.13, 0.13), (y - 0.11, y + 0.11), (-0.02, 0.12), p["stone"], g, 0.015)
        lattice((0, y, 0.1), (0, y, top - 0.12), (0.12, 0.10), (0.17, 0.13), p["white"], g, 6, 0.036)
        wheel_at = group("sheave", (0.0, y, top - 0.02), parent=g)
        c = [(0.10 * math.cos(a), 0.10 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))]
        mesh("sheave", [(a, -0.025, z) for a, z in c] + [(a, 0.025, z) for a, z in c], [tuple(range(16)), tuple(range(16, 32))] + [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)], p["lead"], parent=wheel_at)
        # chain from the sheave to the end of the leaf
        far = Matrix.Rotation(math.radians(-lift), 4, "Y") @ Vector((x1 - 0.12, 0, 0.04))
        tube([(0.09, y * 0.93, top - 0.03), (far.x, y * 0.90, far.z)], 0.010, p["iron"], g, 5)
        box((-0.20, -0.10), (y - 0.08, y + 0.08), (0.62 - lift / 160, 0.95 - lift / 160), p["iron"], g, 0.01)
        bar((-0.15, y, 0.9 - lift / 160), (-0.09, y, top - 0.02), 0.012, p["iron"], g)
    box((-0.07, 0.07), (-0.70, 0.70), (top - 0.14, top - 0.03), p["white"], g, 0.012)
    for y in (-0.42, 0.42):
        lamp = group("lamp", (0.075, y, top - 0.085), parent=g)
        box((0, 0.03), (-0.035, 0.035), (-0.035, 0.035), p["hot"], lamp, 0.008)


def crane(p, faces, crate_at, holding):
    c = TOWN["crane"]
    g = group("crane", c["at"])
    top = c["height"]
    box((-0.45, 0.45), (-0.45, 0.45), (-0.02, 0.16), p["stone"], g, 0.02)
    lattice((0, 0, 0.14), (0, 0, 1.42), (0.62, 0.34), (0.62, 0.34), p["white"], g, 4, 0.050)
    turn = group("crane top", (0, 0, 0), faces, parent=g)
    loft([(1.40, ring(0.27, 18)), (1.48, ring(0.27, 18))], p["iron"], turn)
    # machine house behind, driver in front
    box((-0.56, 0.16), (-0.24, 0.24), (1.48, 1.88), p["blue"], turn, 0.03)
    loft([(1.88, outline(-0.60, 0.20, -0.28, 0.28, 0.04, 2)), (1.93, outline(-0.55, 0.15, -0.23, 0.23, 0.04, 2))], p["white"], turn, smooth=30)
    box((0.10, 0.36), (-0.24, 0.02), (1.52, 1.84), p["lamp"], turn, 0.02)
    for y in (-0.24, 0.02):
        bar((0.355, y, 1.50), (0.355, y, 1.86), 0.030, p["white"], turn)
    box((0.08, 0.38), (-0.26, 0.04), (1.84, 1.875), p["white"], turn, 0.01)
    box((-0.78, -0.55), (-0.21, 0.21), (1.50, 1.80), p["lead"], turn, 0.02, "counterweight")
    reach = math.hypot(crate_at[0] - c["at"][0], crate_at[1] - c["at"][1])
    if not holding:
        reach = 2.80
    tip = Vector((max(reach, 1.2), 0, top - 0.10))
    lattice((0.10, 0, 1.86), tip, (0.26, 0.10), (0.24, 0.09), p["white"], turn, 9, 0.036)
    mast = Vector((-0.16, 0, top + 0.05))
    for y in (-0.12, 0.12):
        bar((-0.02, y, 1.9), mast, 0.036, p["white"], turn)
        bar((-0.48, y, 1.9), mast, 0.036, p["white"], turn)
        bar(mast, tip, 0.010, p["iron"], turn)
    hook = (crate_at[2] + c["crate"]["size"][2] + 0.16) if holding else 1.12
    bar(tip, (tip.x, 0, hook), 0.012, p["iron"], turn)
    box((tip.x - 0.045, tip.x + 0.045), (-0.03, 0.03), (hook - 0.10, hook + 0.02), p["lead"], turn, 0.015)
    tube([(tip.x, 0, hook - 0.10), (tip.x + 0.03, 0, hook - 0.15), (tip.x, 0, hook - 0.19), (tip.x - 0.035, 0, hook - 0.16)], 0.012, p["iron"], turn, 5)


def mill(p, turned):
    m = TOWN["mill"]
    g = group("mill", m["at"], m["faces"])
    n = 24
    loft([(-0.05, ring(0.80, n)), (0.16, ring(0.78, n))], p["stone"], g, smooth=40)
    loft([(0.16, ring(0.735, n)), (0.75, ring(0.665, n)), (1.5, ring(0.590, n)), (2.42, ring(0.515, n)), (2.50, ring(0.55, n))], p["lime"], g, smooth=40)
    # a wooden gallery
    loft([(0.98, ring(0.90, n)), (1.02, ring(0.90, n))], p["plank"], g)
    for i in range(n // 2):
        a = 2 * math.pi * i / (n // 2)
        c, s = math.cos(a), math.sin(a)
        bar((c * 0.88, s * 0.88, 1.02), (c * 0.88, s * 0.88, 1.20), 0.022, p["white"], g)
        bar((c * 0.64, s * 0.64, 0.74), (c * 0.86, s * 0.86, 0.98), 0.030, p["wood"], g)
    tube([(0.88 * math.cos(a), 0.88 * math.sin(a), 1.20) for a in (2 * math.pi * i / n for i in range(n + 1))], 0.013, p["white"], g, 4)
    # a cap of old shingles
    prof = [(2.48, 0.62), (2.54, 0.60), (2.68, 0.55), (2.82, 0.46), (2.95, 0.33), (3.04, 0.19), (3.09, 0.03)]
    verts, faces = [], []
    rng = np.random.default_rng(4)
    for (z0, r0), (z1, r1) in zip(prof[:-1], prof[1:]):
        k = max(8, round(2 * math.pi * r0 / 0.13))
        for i in range(k):
            a0, a1 = 2 * math.pi * (i + 0.04) / k, 2 * math.pi * (i + 0.96) / k
            o = rng.uniform(0.014, 0.034)
            j = len(verts)
            verts += [((r0 + o) * math.cos(a0), (r0 + o) * math.sin(a0), z0 - 0.02), ((r0 + o) * math.cos(a1), (r0 + o) * math.sin(a1), z0 - 0.02), (r1 * math.cos(a1), r1 * math.sin(a1), z1 + 0.012), (r1 * math.cos(a0), r1 * math.sin(a0), z1 + 0.012)]
            faces.append((j, j + 1, j + 2, j + 3))
    mesh("cap", verts, faces, p["slate"], None, None, g)
    loft([(z - 0.02, ring(r - 0.01, n)) for z, r in prof], p["wood"], g)
    hx = math.hypot(m["hub"][0] - m["at"][0], m["hub"][1] - m["at"][1])
    tube([(0.2, 0, m["hub"][2]), (hx + 0.06, 0, m["hub"][2])], 0.062, p["wood"], g, 8)
    for a, z, lit in ((-40, 1.45, True), (55, 0.45, True), (-75, 0.45, True), (20, 1.95, True), (100, 1.5, False)):
        r = 0.735 - 0.092 * z
        window(g, p, (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z), a, 0.16, 0.25, lit)
    door(g, p, (0.725, 0, 0.12), 0, 0.26, 0.44, "blue")
    # sails: a stock, cross bars and set canvas
    hub = m["hub"]
    for k in range(4):
        s = group("sail", hub, m["faces"], turned + 90 * k)
        long = m["sails"]
        tube([(0.03, 0, 0), (0.03, long, 0)], [0.036, 0.018], p["wood"], s, 6)
        for i in range(9):
            y = 0.22 + (long - 0.26) * i / 8
            bar((0.03, y, -0.07), (0.03, y, 0.35), 0.014, p["wood"], s)
        for z in (-0.07, 0.14, 0.35):
            bar((0.03, 0.22, z), (0.03, long - 0.04, z), 0.014, p["wood"], s)
        rows = 6
        verts = [(0.045 + 0.030 * math.sin(math.pi * j / rows), 0.24 + (long - 0.32) * j / rows, z) for j in range(rows + 1) for z in (0.02, 0.18, 0.335)]
        verts = [(x + (0.018 if i % 3 == 1 else 0), y, z) for i, (x, y, z) in enumerate(verts)]
        mesh("canvas", verts, [(3 * j + i, 3 * j + i + 1, 3 * j + i + 4, 3 * j + i + 3) for j in range(rows) for i in range(2)], p["canvas"], None, 80, s)
    # sacks waiting at the foot
    for x, y, r in ((0.95, -0.30, 0.09), (1.02, -0.12, 0.08), (0.90, 0.32, 0.085)):
        sack(g, p, (x, y, 0), r)


def signal(p, points):
    s = TOWN["signal"]
    g = group("signal", s["at"], s["faces"])
    box((-0.17, 0.17), (-0.17, 0.17), (-0.03, 0.12), p["stone"], g, 0.02)
    lattice((0, 0, 0.1), (0, 0, s["height"] - 0.10), (0.17, 0.10), (0.17, 0.10), p["white"], g, 9, 0.030)
    loft([(s["height"] - 0.10, ring(0.07, 10)), (s["height"] - 0.04, ring(0.075, 10)), (s["height"] + 0.06, ring(0.012, 10))], p["lead"], g)
    arm = group("arm", (0.0, -0.10, 1.88), 0, 0, points, parent=g)
    L = s["arm"]
    cuts = [-0.10, L * 0.66, L * 0.80, L]
    for k, m in enumerate(("red", "white", "red")):
        x0, x1 = cuts[k], cuts[k + 1]
        w0, w1 = 0.105 + 0.025 * k, 0.105 + 0.025 * (k + 1)
        v = [(x, y, z) for y in (-0.022, 0.022) for x, z in ((x0, -w0), (x1, -w1), (x1, w1), (x0, w0))]
        mesh("arm", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], p[m], parent=arm)
    lamp = group("lens", (0.03, -0.03, 0), parent=arm)
    c = [(0.06 * math.cos(a), 0.0, 0.06 * math.sin(a)) for a in (2 * math.pi * i / 14 for i in range(14))]
    mesh("lens", c, [tuple(range(14))], p["hot"], parent=lamp)


# ---------- the dial, the screw and the key ----------
SECONDS = 20


def dial(p, now, sun):
    """A ring of twenty standing stones on a skerry. The brass screw stands in the middle,
    and its shadow is the hand. Turning the ring turns time."""
    x, y = land.DIAL
    g = group("dial", (x, y, -0.16))
    R = land.DIAL_R
    n = 96
    # the whole ring is turned so that `now` lies in the screw's shadow
    shade = math.atan2(-sun.y, -sun.x)
    loft([(-0.35, ring(R + 0.07, n)), (-0.10, ring(R + 0.05, n)), (0.0, ring(R + 0.04, n))], p["tide"], g, smooth=30)
    # the kerb is laid from curved blocks
    for i in range(SECONDS):
        a0, a1 = [2 * math.pi * (i + k) / SECONDS + shade for k in (0.012, 0.988)]
        arc = [a0 + (a1 - a0) * j / 6 for j in range(7)]
        band = lambda r0, r1: [(r0 * math.cos(a), r0 * math.sin(a)) for a in reversed(arc)] + [(r1 * math.cos(a), r1 * math.sin(a)) for a in arc]
        loft([(-0.05, band(R * 0.90, R + 0.05)), (0.055, band(R * 0.90, R + 0.05)), (0.075, band(R * 0.91, R + 0.025))], p["pale"], g, smooth=None)
    at = lambda sec: shade + 2 * math.pi * (now - sec) / SECONDS
    inner, outer = R * 0.655, R * 0.875
    disc = lambda r0, r1, z, a0, a1, mat, name, k=96: mesh(
        name,
        [(r * math.cos(a0 + (a1 - a0) * i / k), r * math.sin(a0 + (a1 - a0) * i / k), z) for i in range(k + 1) for r in (r0, r1)],
        [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if a1 > a0 else (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(k)],
        mat, parent=g)
    # the floor: flags in rings, dark joints
    rng = np.random.default_rng(6)
    for r0, r1, m in ((0.16, 0.42, 7), (0.44, inner - 0.05, 14)):
        for i in range(m):
            a0, a1 = 2 * math.pi * (i + 0.03) / m, 2 * math.pi * (i + 0.97) / m
            top = 0.075 + rng.uniform(-0.006, 0.006)
            arc = [a0 + (a1 - a0) * j / 5 for j in range(6)]
            pts = [(r0 * math.cos(a), r0 * math.sin(a)) for a in arc][::-1] + [(r1 * math.cos(a), r1 * math.sin(a)) for a in arc]
            loft([(0.04, pts), (top, pts)], p["pale"], g, smooth=None)
    # the amber channel: what has run is full and bright, what is to come is an empty groove
    a_now, a_zero = at(now), at(0)
    disc(inner - 0.03, outer + 0.03, 0.054, 0, 2 * math.pi, p["pool"], "groove")
    whole = int(math.floor(now))
    for sec in range(SECONDS):
        end = min(sec + 1, now) if sec <= whole else sec
        if end <= sec:
            continue
        a0, a1 = at(sec) - 0.012, at(end) + (0.012 if end == sec + 1 else 0)
        k = 6
        arc = [a0 + (a1 - a0) * j / k for j in range(k + 1)]
        big = [(inner * math.cos(a), inner * math.sin(a)) for a in arc] + [(outer * math.cos(a), outer * math.sin(a)) for a in reversed(arc)]
        mid = (math.cos((a0 + a1) / 2) * (inner + outer) / 2, math.sin((a0 + a1) / 2) * (inner + outer) / 2)
        small = [(mid[0] + (px - mid[0]) * 0.94, mid[1] + (py - mid[1]) * 0.94) for px, py in big]
        block = loft([(0.05, big), (0.125, big), (0.155, small)], p["amber"], g, smooth=None)
        honey(block, mid, (math.cos(shade), math.sin(shade)), 0.20, rng.uniform(0.45, 1.05) if sec < whole else 1.35)
    for i in range(SECONDS):
        a = at(i)
        five = i % 5 == 0
        h = 0.66 if i == 0 else 0.46 if five else 0.24
        s = group("standing stone", (R * 0.95 * math.cos(a), R * 0.95 * math.sin(a), 0.03), math.degrees(a), rng.uniform(-3, 3), rng.uniform(-3, 3), g)
        w, d = (0.105, 0.060) if five else (0.062, 0.046)
        v, f = kit.lump(40 + i, 2, 0.25, 1.0)
        v = np.sign(v) * np.abs(v) ** 0.62
        mesh("stone", v * np.array((d, w, h * 0.55)) + np.array((0, 0, h * 0.42 + 0.04)), [tuple(int(q) for q in t) for t in f], p["pale"], None, 35, s)
        if five:
            numeral(str(i), p["inlay"], g, a, R * 0.46)
    screw(p, g, (0, 0, 0.07), 1.45)


STROKES = {
    "0": [[(0.5, 1), (0.18, 0.9), (0.02, 0.5), (0.18, 0.1), (0.5, 0), (0.82, 0.1), (0.98, 0.5), (0.82, 0.9), (0.5, 1)]],
    "1": [[(0.2, 0.75), (0.55, 1), (0.55, 0)]],
    "5": [[(0.88, 1), (0.22, 1), (0.14, 0.56), (0.5, 0.64), (0.86, 0.5), (0.92, 0.28), (0.7, 0.04), (0.35, 0.0), (0.06, 0.16)]],
}


def numeral(text, mat, parent, angle, r, size=0.32):
    """Brass strokes let into the floor, with their foot to the middle of the dial."""
    g = group("numeral", (r * math.cos(angle), r * math.sin(angle), 0.082), math.degrees(angle) - 90, parent=parent)
    wide = size * 0.62
    step = wide * 1.32
    for k, ch in enumerate(text):
        left = (k - len(text) / 2) * step + (step - wide) / 2
        for line in STROKES[ch]:
            tube([(left + x * wide, (z - 0.5) * size, 0) for x, z in line], 0.030, mat, g, 5)


def screw(p, parent, at, size):
    """The one screw: a slotted brass screw, twice as tall as a house, half driven into the rock."""
    g = group("the screw", at, 24, parent=parent)
    r, h = 0.088 * size, 0.98 * size
    turns, n = 7, 18
    # thread as one long ridge around the shaft
    rows = turns * n
    prof = ((0.0, 0.70), (0.34, 0.72), (0.54, 1.22), (0.64, 1.22), (0.86, 0.72))
    verts, faces = [], []
    pitch = h * 0.80 / turns
    for i in range(rows + 1):
        a = 2 * math.pi * i / n
        for t, k in prof:
            z = -0.05 + pitch * (i / n + t)
            verts.append((r * k * math.cos(a), r * k * math.sin(a), z))
    q = len(prof)
    for i in range(rows):
        for k in range(q - 1):
            faces.append((i * q + k, (i + 1) * q + k, (i + 1) * q + k + 1, i * q + k + 1))
        if i + n <= rows:
            faces.append((i * q + q - 1, (i + 1) * q + q - 1, (i + 1 + n) * q if i + 1 + n <= rows else (i + n) * q, (i + n) * q))
    mesh("thread", verts, faces, p["brass"], None, 40, g)
    loft([(-0.05, ring(r * 0.72, 20)), (h, ring(r * 0.72, 20))], p["brass"], g)
    head = [(h - 0.02, r * 0.95), (h + 0.055, r * 2.35), (h + 0.095, r * 2.45), (h + 0.145, r * 2.20), (h + 0.172, r * 1.55)]
    loft([(z, ring(k, 32)) for z, k in head], p["brass"], g, smooth=45)
    # the slot is a dark bar set in, which reads as a cut from every camera
    w = r * 0.42
    box((-r * 2.32, r * 2.32), (-w, w), (h + 0.120, h + 0.1745), p["inlay"], g, 0.002)
    return g


def key(p):
    """The key that winds the island: bronze, green with age, standing out of the rock."""
    k = TOWN["key"]
    g = group("key", (5.42, k["at"][1] + 0.05, -0.06), 0, -14, 2)
    tube([(-0.5, 0, 0), (0.42, 0, 0)], 0.085, p["bronze"], g, 14)
    for x in (0.02, 0.30):
        t = [(x, 0.115 * math.cos(a), 0.115 * math.sin(a)) for a in (2 * math.pi * i / 18 for i in range(19))]
        tube(t, 0.030, p["bronze"], g, 6)
    # two flat wings, each with a small eye: a clock key, not a pair of scissors
    n, prof = 28, ((0.105, -0.055), (0.105, 0.055), (0.16, 0.085), (0.28, 0.075), (0.325, 0.0), (0.28, -0.075), (0.16, -0.085))
    for s in (-1, 1):
        verts = [(0.60 + r * 0.92 * math.cos(a), s * 0.285 + r * math.sin(a), z) for a in (2 * math.pi * i / n for i in range(n)) for r, z in prof]
        q = len(prof)
        mesh("wing", verts, [(i * q + k, ((i + 1) % n) * q + k, ((i + 1) % n) * q + (k + 1) % q, i * q + (k + 1) % q) for i in range(n) for k in range(q)], p["bronze"], None, 60, g)
    box((0.28, 0.84), (-0.11, 0.11), (-0.10, 0.10), p["bronze"], g, 0.04)
