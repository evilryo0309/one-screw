"""The small things that make a place look lived in: tiles, boards, ivy, barrels, ropes, lamps and stone walls.

Everything is gathered into few meshes, with one colour for each point, so a page can draw it in few calls.
"""
import math

import numpy as np
from mathutils import Vector

import kit
from kit import bar, group, mesh, tube


class Pile:
    """Many small solids in one mesh. Each has its own shade."""

    def __init__(self, seed=0):
        self.verts, self.faces, self.tints = [], [], []
        self.rng = np.random.default_rng(seed)

    def add(self, verts, faces, tint=1.0):
        n = len(self.verts)
        self.verts += [tuple(v) for v in verts]
        self.faces += [tuple(n + int(i) for i in f) for f in faces]
        rgb = np.broadcast_to(np.asarray(tint, dtype=float), (3,))
        self.tints += [tuple(rgb)] * len(verts)

    def shade(self, low=0.72, high=1.22, hue=0.05):
        """A random light or dark, a little warmer or colder."""
        k, h = self.rng.uniform(low, high), self.rng.uniform(-hue, hue)
        return np.array((k * (1 + h), k, k * (1 - h)))

    def box(self, x, y, z, tint=1.0):
        v = [(a, b, c) for c in z for a, b in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1]))]
        self.add(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tint)

    def boards(self, x, y, z, split, n, gap=0.005, push=0.003, shades=(0.72, 1.22)):
        """Fills a box with boards laid side by side along one axis: 0, 1 or 2."""
        span = [x, y, z]
        thin = min(range(3), key=lambda i: span[i][1] - span[i][0])
        a, b = span[split]
        for i in range(n):
            one = [list(q) for q in span]
            one[split] = [a + (b - a) * i / n + gap / 2, a + (b - a) * (i + 1) / n - gap / 2]
            o = self.rng.uniform(-push, push)
            one[thin] = [one[thin][0] + o, one[thin][1] + o]
            self.box(*one, self.shade(*shades))

    def lump(self, at, size, seed, tint=1.0, detail=1, faceted=True):
        v, f = _stones(int(seed) % 9, detail, faceted)
        turn = self.rng.uniform(0, 6.3)
        c, s = math.cos(turn), math.sin(turn)
        v = np.stack([(v[:, 0] * c - v[:, 1] * s) * size[0], (v[:, 0] * s + v[:, 1] * c) * size[1], v[:, 2] * size[2]], 1) + np.asarray(at)
        self.add(v, f, tint)

    def done(self, name, mat, parent=None, smooth=None):
        thing = mesh(name, self.verts, self.faces, mat, None, smooth, parent)
        layer = thing.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
        layer.data.foreach_set("color", np.concatenate([np.array(self.tints), np.ones((len(self.tints), 1))], 1).astype(np.float32).ravel())
        return thing


_kinds = {}


def _stones(seed, detail, faceted):
    key = (seed, detail, faceted)
    if key not in _kinds:
        _kinds[key] = kit.lump(70 + seed, detail, 0.4, 0.8, faceted=faceted, cuts=8, bite=(0.45, 0.8))
    return _kinds[key]


def lathe(profile, mat, parent=None, at=(0, 0, 0), axis="z", n=14, smooth=40, name="turned"):
    """Turns a line of (radius, height) round an axis."""
    verts = []
    for r, h in profile:
        for i in range(n):
            a, b = r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)
            v = {"z": (a, b, h), "y": (a, h, b), "x": (h, a, b)}[axis]
            verts.append(tuple(p + q for p, q in zip(at, v)))
    k = len(profile)
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    faces += [tuple(reversed(range(n))), tuple(range((k - 1) * n, k * n))]
    return mesh(name, verts, faces, mat, None, smooth, parent)


def hoop(r, thick, mat, parent, at, axis="z", n=18, sides=6):
    """A ring: a tyre, a lifebuoy, a coil of rope."""
    pts = []
    for i in range(n + 1):
        a, b = r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)
        v = {"z": (a, b, 0), "y": (a, 0, b), "x": (0, a, b)}[axis]
        pts.append(tuple(p + q for p, q in zip(at, v)))
    return tube(pts, thick, mat, parent, sides, ends=False)


# ---------- roofs ----------
def shingles(name, a, b, c, d, mat, parent, course=0.088, thick=0.020, seed=0, wide=0.078):
    """A roof plane made of courses of tiles. a, b: eave ends. d, c: ridge ends above them.
    Tiles differ in shade, some are new, a few have slipped, and moss sits on the lower courses."""
    a, b, c, d = (Vector(v) for v in (a, b, c, d))
    pile = Pile(seed)
    rng = pile.rng
    up = ((d - a) + (c - b)) / 2
    rows = max(2, round(up.length / course))
    normal = (b - a).cross(d - a).normalized()
    pile.add([v - normal * 0.004 for v in (a, b, c, d)], [(0, 1, 2, 3)], 0.22)  # felt under the tiles
    for r in range(rows):
        t0, t1 = r / rows, min((r + 1.3) / rows, 1.0)
        left0, right0, left1, right1 = a.lerp(d, t0), b.lerp(c, t0), a.lerp(d, t1), b.lerp(c, t1)
        n = max(1, round((right0 - left0).length / wide))
        cuts = np.linspace(0, 1, n + 1)
        if r % 2 and n > 1:
            cuts = np.concatenate([[0], (cuts[:-1] + cuts[1:]) / 2, [1]])
        down = (left0 - left1).normalized()
        for u, v in zip(cuts[:-1], cuts[1:]):
            gap = 0.05 / n
            jig = normal * (thick * rng.uniform(0.7, 1.35))
            drop = down * (rng.uniform(0, 0.012) + (0.030 if rng.random() < 0.03 else 0))
            tilt = normal * rng.uniform(-0.004, 0.004)
            p0, p1 = left0.lerp(right0, u + gap) + drop, left0.lerp(right0, v - gap) + drop
            p2, p3 = left1.lerp(right1, v - gap), left1.lerp(right1, u + gap)
            tint = pile.shade(0.66, 1.22, 0.10)
            if rng.random() < 0.06:
                tint = tint * 1.35
            green = max(0.0, float(kit.noise(p0.x * 4 + seed, p0.z * 5 + p0.y * 4, 5)) - 0.62) * 2.2 * (1 - 0.6 * t0)
            tint = tint * (1 - green) + np.array((0.62, 0.95, 0.35)) * green
            pile.add([p0 + jig + tilt, p1 + jig - tilt, p2 + normal * 0.003, p3 + normal * 0.003, p0, p1], [(0, 1, 2, 3), (4, 5, 1, 0)], tint)
    return pile.done(name, mat, parent)


def ridge(a, b, mat, parent, r=0.034, seed=0):
    """Half-round tiles along the top."""
    a, b = Vector(a), Vector(b)
    pile, n = Pile(seed), max(2, round((b - a).length / 0.11))
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d)
    for i in range(n):
        p0, p1 = a.lerp(b, i / n), a.lerp(b, (i + 1.12) / n)
        verts = []
        for p, k in ((p0, 1.12), (p1, 0.92)):
            for q in range(7):
                t = math.pi * q / 6
                verts.append(p + side * math.cos(t) * r * k + up * (math.sin(t) * r * k * 0.9 - 0.010))
        pile.add(verts, [(q, q + 1, q + 8, q + 7) for q in range(6)] + [tuple(range(7)), tuple(range(13, 6, -1))], pile.shade(0.75, 1.3, 0.08))
    return pile.done("ridge", mat, parent)


def gutter(p, parent, a, b, foot):
    """A gutter under the eave and a pipe down to the ground at its end."""
    tube([a, b], 0.017, p["zinc"], parent, 6)
    tube([b, (foot[0], foot[1], b[2] - 0.09), (foot[0], foot[1], 0.05)], 0.012, p["zinc"], parent, 6)


def dormer(p, parent, at, turn, wide, tall, slope, roof, wall):
    """A small window house on a roof. `at` is the foot of its front, `slope` how steep the roof is."""
    g = group("dormer", at, turn, parent=parent)
    back, w = tall / slope, wide / 2
    peak = tall + w * 0.85
    mesh("cheeks", [(0, -w, -0.03), (0, w, -0.03), (0, w, tall), (0, -w, tall), (-back, -w, tall), (-back, w, tall), (0, 0, peak)], [(0, 1, 2, 6, 3), (0, 3, 4), (1, 5, 2)], p[wall], parent=g)
    top, low, out, far = peak + 0.012, tall - 0.028, 0.035, -peak / slope
    left, right = (out, -w - 0.03, low), (out, w + 0.03, low)
    shingles("dormer roof", left, (out, 0, top), (far, 0, top), (0.02 - back, -w - 0.03, low), p[roof], g, 0.07, seed=int(wide * 100), wide=0.07)
    shingles("dormer roof", (out, 0, top), right, (0.02 - back, w + 0.03, low), (far, 0, top), p[roof], g, 0.07, seed=int(wide * 100) + 1, wide=0.07)
    for end in (left, right):
        bar((out + 0.004, end[1], end[2] - 0.002), (out + 0.004, 0, top - 0.004), 0.022, p["white"], g)
    return g


# ---------- green ----------
def _green():
    return kit.leafy("ivy", (0, 0, 0), (0.42, 0.42, 0.06), 0.35, "tint")


def leaves(points, tints, size, parent=None, seed=0, name="leaves"):
    rng = np.random.default_rng(seed)
    points, tints = np.asarray(points, dtype=float), np.asarray(tints, dtype=float)
    n = len(points)
    a, b = rng.normal(size=(n, 3)), rng.normal(size=(n, 3))
    a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(a, b)
    b /= np.linalg.norm(b, axis=1)[:, None]
    k = size * rng.uniform(0.7, 1.25, (n, 1))
    quad = np.stack([points - a * k, points + b * k * 0.7, points + a * k, points - b * k * 0.7], 1).reshape(-1, 3)
    return kit.soup(name, quad, np.arange(4 * n).reshape(-1, 4), _green(), np.repeat(tints, 4, 0), parent)


def ivy(parent, corner, along, up, out, n=420, seed=0, spread=1.0):
    """Climbs a wall from its foot. `along` and `up` span the wall from `corner`, `out` points away from it."""
    rng = np.random.default_rng(seed)
    u, v = rng.random(n * 3), rng.random(n * 3)
    edge = 0.25 + 0.75 * kit.fbm(u * 5 + seed, v * 0 + 3, 3, 21) + 0.25 * (1 - u)
    keep = (v < edge * spread) & (kit.noise(u * 9 + seed, v * 9, 22) > 0.22)
    u, v = u[keep][:n], v[keep][:n]
    c, a, h, o = (np.asarray(q, dtype=float) for q in (corner, along, up, out))
    pts = c + u[:, None] * a + v[:, None] * h + o * rng.uniform(0.004, 0.045, (len(u), 1))
    lit = rng.uniform(0, 1, len(u))[:, None]
    leaves(pts, np.array((0.030, 0.070, 0.016)) * (1 - lit) + np.array((0.17, 0.22, 0.045)) * lit, 0.021, parent, seed, "ivy")


BLOOM = [(0.75, 0.05, 0.04), (0.85, 0.72, 0.62), (0.80, 0.22, 0.30), (0.86, 0.45, 0.04)]


def flower_box(p, parent, at, turn, wide, seed=0):
    g = group("flower box", at, turn, parent=parent)
    pile = Pile(seed)
    pile.box((0.0, 0.065), (-wide / 2, wide / 2), (-0.055, -0.004), 1.0)
    pile.done("trough", p["boards"], g)
    rng = np.random.default_rng(seed)
    n = int(wide * 260)
    pts = np.stack([rng.uniform(0.005, 0.085, n), rng.uniform(-wide / 2, wide / 2, n), rng.uniform(-0.015, 0.040, n)], 1)
    tints = np.array((0.05, 0.11, 0.02)) * rng.uniform(0.7, 2.0, (n, 1))
    m = int(n * 0.45)
    tints[:m] = np.array(BLOOM)[[seed % 4, (seed + 1) % 4]][rng.integers(0, 2, m)]
    pts[:m, 2] += 0.018
    leaves(pts, tints, 0.018, g, seed, "flowers")


# ---------- things that stand about ----------
def barrel(p, parent, at, r=0.055, h=0.13, lying=None):
    prof = [(r * 0.80, 0), (r * 0.96, h * 0.25), (r, h * 0.5), (r * 0.96, h * 0.75), (r * 0.80, h), (r * 0.70, h), (r * 0.70, h * 0.94)]
    g = group("barrel", at, lying or 0, 90 if lying is not None else 0, parent=parent)
    lathe(prof, p["wood"], g, n=12)
    for z in (0.18, 0.80):
        lathe([(r * 0.93, h * z - 0.006), (r * 0.965, h * z), (r * 0.93, h * z + 0.006)], p["iron"], g, n=12)


def slat_box(p, parent, at, size, turn=0, seed=0, load=None):
    """A wooden box made of slats, closed, or open with a load of one colour."""
    g = group("slat box", at, turn, parent=parent)
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    pile = Pile(seed)
    for s in (-1, 1):
        pile.boards((s * x - 0.006, s * x + 0.006), (-y, y), (0, z), 2, 3, 0.012)
        pile.boards((-x, x), (s * y - 0.006, s * y + 0.006), (0, z), 2, 3, 0.012)
    top = z * 0.55 if load else z - 0.008
    pile.boards((-x, x), (-y, y), (top, top + 0.012), 0, 4)
    pile.done("slats", p["boards"], g)
    if load:
        heap = Pile(seed + 5)
        for _ in range(12):
            heap.lump((heap.rng.uniform(-x, x) * 0.75, heap.rng.uniform(-y, y) * 0.75, z * 0.78), (0.026, 0.018, 0.016), heap.rng.integers(9), np.array(load) * heap.rng.uniform(0.75, 1.25), faceted=False)
        heap.done("load", p["chalk"], g, 80)


def lamp_post(p, at, h=0.62, parent=None):
    """A harbour lamp, already lit."""
    g = group("lamp post", at, parent=parent)
    lathe([(0.035, 0), (0.030, 0.05), (0.016, 0.07), (0.012, h - 0.05), (0.020, h - 0.04)], p["iron"], g, n=8)
    lathe([(0.020, h - 0.04), (0.034, h + 0.035)], p["hot"], g, n=6)
    lathe([(0.046, h + 0.033), (0.012, h + 0.070), (0.004, h + 0.095)], p["iron"], g, n=6)


def ladder(a, b, wide, mat, parent=None, side=(0, 1, 0), step=0.075, w=0.014):
    a, b, s = Vector(a), Vector(b), Vector(side).normalized() * wide / 2
    bar(a - s, b - s, w, mat, parent), bar(a + s, b + s, w, mat, parent)
    n = max(2, round((b - a).length / step))
    for i in range(n):
        q = a.lerp(b, (i + 0.5) / n)
        bar(q - s, q + s, w * 0.7, mat, parent)


def fence(p, points, seed=0, h=0.13, gap=0.24):
    """Old posts with two rails."""
    pile = Pile(seed)
    for start, stop in zip(points[:-1], points[1:]):
        a, b = Vector(start), Vector(stop)
        n = max(1, round((b - a).length / gap))
        d = (b - a).normalized()
        s = Vector((-d.y, d.x, 0)) * 0.010
        for i in range(n + 1):
            q = a.lerp(b, i / n)
            pile.box((q.x - 0.012, q.x + 0.012), (q.y - 0.012, q.y + 0.012), (q.z - 0.03, q.z + h * pile.rng.uniform(0.92, 1.12)), pile.shade())
        for i in range(n):
            for z in (0.05, 0.105):
                q0, q1 = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
                z0, z1 = z + pile.rng.uniform(-0.008, 0.008), z + pile.rng.uniform(-0.008, 0.008)
                v = [q + s * k + Vector((0, 0, zz + e)) for q, zz in ((q0, z0), (q1, z1)) for k in (-0.6, 0.6) for e in (-0.009, 0.009)]
                pile.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)], pile.shade())
    return pile.done("fence", p["boards"])


def dry_wall(p, points, seed=0, h=0.075, wide=0.05):
    """A wall of field stones without mortar."""
    pile = Pile(seed)
    for start, stop in zip(points[:-1], points[1:]):
        a, b = Vector(start), Vector(stop)
        long = (b - a).length
        for row in range(2):
            t = pile.rng.uniform(0, 0.04)
            while t < long:
                s = pile.rng.uniform(0.024, 0.042)
                q = a.lerp(b, t / long)
                at = (q.x + pile.rng.normal(0, 0.006), q.y + pile.rng.normal(0, 0.006), q.z + h * (0.22 + 0.5 * row))
                pile.lump(at, (s * 1.1, wide * (0.62 - 0.12 * row), h * 0.40), pile.rng.integers(9), pile.shade(0.60, 1.30, 0.06))
                t += s * 1.65
    return pile.done("dry wall", p["field stone"], None, 40)


def logs(p, parent, at, turn=0, rows=(6, 5, 4), r=0.026, long=0.17, seed=0):
    g = group("logs", at, turn, parent=parent)
    pile = Pile(seed)
    for k, n in enumerate(rows):
        for i in range(n):
            y, z = (i - (n - 1) / 2) * r * 2.02, r + k * r * 1.76
            q = r * pile.rng.uniform(0.82, 1.06)
            c = [(q * math.cos(2 * math.pi * j / 8), q * math.sin(2 * math.pi * j / 8)) for j in range(8)]
            e = pile.rng.uniform(-0.012, 0.012)
            v = [(e, y + a, z + b) for a, b in c] + [(long + e, y + a, z + b) for a, b in c]
            pile.add(v, [(j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j) for j in range(8)], pile.shade(0.45, 0.75))
            pile.add(v, [tuple(range(8)), tuple(range(15, 7, -1))], pile.shade(1.2, 1.7))
    pile.done("logs", p["boards"], g)


def bench(p, parent, at, turn=0, wide=0.30):
    g = group("bench", at, turn, parent=parent)
    pile = Pile(3)
    pile.boards((-0.045, 0.045), (-wide / 2, wide / 2), (0.070, 0.080), 0, 3)
    pile.boards((-0.056, -0.047), (-wide / 2, wide / 2), (0.100, 0.150), 2, 2)
    for y in (-wide * 0.4, wide * 0.4):
        pile.box((-0.05, 0.04), (y - 0.008, y + 0.008), (0, 0.070), 0.35)
        pile.box((-0.056, -0.045), (y - 0.008, y + 0.008), (0.07, 0.150), 0.35)
    pile.done("bench", p["boards"], g)


def riders(p, parent, places, seed=0):
    """Heads and shoulders against the lit glass. places: point, the axis they stand along, scale."""
    pile = Pile(seed)
    shape = [(-0.075, 0), (0.075, 0), (0.070, 0.065), (0.030, 0.095), (0.022, 0.110), (0.040, 0.135), (0.036, 0.175), (0.0, 0.192), (-0.036, 0.175), (-0.040, 0.135), (-0.022, 0.110), (-0.030, 0.095), (-0.070, 0.065)]
    for (x, y, z), axis, s in places:
        s, o = s * pile.rng.uniform(0.88, 1.08), pile.rng.uniform(-0.012, 0.012)
        pile.add([(x + (a * s + o if axis == "x" else 0), y + (a * s + o if axis == "y" else 0), z + b * s) for a, b in shape], [tuple(range(len(shape)))], pile.shade(0.6, 1.6, 0.3))
    pile.done("riders", p["rider"], parent)


def jetty(p, a, b, wide, deck, seed=0):
    """Boards on piles that stand in the sea."""
    a, b = Vector((*a, deck)), Vector((*b, deck))
    d = (b - a).normalized()
    s = Vector((-d.y, d.x, 0))
    pile = Pile(seed)
    n = round((b - a).length / 0.062)
    for i in range(n):
        q0, q1 = a.lerp(b, (i + 0.08) / n), a.lerp(b, (i + 0.92) / n)
        w0, w1 = wide / 2 * pile.rng.uniform(0.94, 1.08), wide / 2 * pile.rng.uniform(0.94, 1.08)
        z = pile.rng.uniform(-0.004, 0.004)
        v = [q + s * k + Vector((0, 0, zz + z)) for zz in (0, 0.018) for q, k in ((q0, -w0), (q1, -w0), (q1, w1), (q0, w1))]
        pile.add(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], pile.shade(0.65, 1.35))
    pile.done("jetty", p["boards"])
    m = max(2, round((b - a).length / 0.42))
    for i in range(m + 1):
        for k in (-1, 1):
            q = a.lerp(b, i / m) + s * k * wide * 0.48
            tube([(q.x, q.y, -0.75), (q.x, q.y, deck + (0.10 if i == m or i % 2 else 0.0))], 0.024, p["wood"], None, 7)


def rowing_boat(p, at, turn, colour, roll=0.0, parent=None):
    """An open boat with thwarts and oars."""
    g = group("rowing boat", at, turn, roll, parent=parent)
    n = 9

    def line(k, z):
        side = []
        for i in range(n):
            t = i / (n - 1) * 2 - 1
            side.append((t * (0.25 + 0.03 * k), 0.095 * k * (1 - abs(t) ** 2.4) ** 0.8 + 0.002, z + 0.035 * t * t * k))
        return [(x, -y, h) for x, y, h in side] + [(x, y, h) for x, y, h in reversed(side)]

    shell = [line(0.45, 0.0), line(0.85, 0.035), line(1.0, 0.085), line(0.93, 0.085), line(0.78, 0.040), line(0.40, 0.014)]
    m = 2 * n
    verts = [v for one in shell for v in one]
    faces = [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for k in range(5) for i in range(m)] + [tuple(range(5 * m, 6 * m))]
    which = [0 if k < 2 else 1 for k in range(5) for _ in range(m)] + [1]
    mesh("shell", verts, faces, [p[colour], p["plank"]], which, None, g)
    pile = Pile(4)
    for x in (-0.13, 0.02, 0.15):
        pile.box((x - 0.018, x + 0.018), (-0.085, 0.085), (0.062, 0.072), pile.shade())
    pile.done("thwarts", p["boards"], g)
    for s in (-1, 1):
        bar((-0.20, s * 0.03, 0.080), (0.17, s * 0.055, 0.088), 0.010, p["plank"], g)
    return g


def bunting(p, a, b, sag, n, parent=None):
    """A line of small flags."""
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, i / n) - Vector((0, 0, sag * math.sin(math.pi * i / n))) for i in range(n + 1)]
    tube(pts, 0.004, p["iron"], parent, 4)
    d = (b - a).normalized() * 0.028
    pile = Pile(2)
    for i, q in enumerate(pts[1:-1]):
        pile.add([q - d, q + d, q - Vector((0, 0, 0.055))], [(0, 1, 2)], BLOOM[i % 4])
    pile.done("flags", p["chalk"], parent)
