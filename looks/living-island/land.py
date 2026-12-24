"""The two islands, the skerry and the sea around them, as heights and painted maps.

Everything the plan needs flat stays at z = 0: the ways, the houses, the machines.
"""
import hashlib
import json
import math
import tempfile
from pathlib import Path

import bpy
import numpy as np

import kit
import light
from kit import dye, fbm, mix, noise, ridged, step

TOWN = json.loads((Path(__file__).parents[2] / "town" / "layout.json").read_text("utf8"))
SEA = TOWN["canal"]["water"]
DIAL = (10.15, -0.72)
DIAL_SCALE = 1.0
DIAL_R = 1.62

WEST = [
    (0.56, -1.75), (0.44, -2.3), (0.52, -2.9), (0.45, -3.4), (0.1, -3.62), (-0.4, -3.45), (-0.72, -2.92), (-1.05, -2.98), (-1.55, -3.42), (-2.4, -3.40),
    (-3.2, -3.62), (-3.9, -3.25), (-4.55, -2.88), (-5.1, -2.45), (-5.7, -2.42), (-6.3, -2.75), (-6.7, -3.5), (-7.4, -3.95), (-8.1, -3.6), (-8.5, -2.95),
    (-9.4, -3.25), (-10.4, -2.8), (-11.1, -1.9), (-10.9, -0.8), (-10.2, 0.1), (-9.4, 0.55), (-8.7, 0.35), (-8.1, 0.75), (-7.45, 1.0), (-7.05, 1.6),
    (-7.1, 2.3), (-7.9, 2.6), (-8.3, 3.2), (-7.7, 3.9), (-6.8, 3.72), (-6.0, 3.40), (-5.3, 3.62), (-4.6, 4.0), (-3.85, 3.75), (-3.5, 3.15),
    (-3.1, 2.82), (-2.45, 2.85), (-2.15, 3.3), (-1.9, 3.75), (-1.3, 3.95), (-0.75, 3.62), (-0.45, 3.05), (0.05, 2.9), (0.56, 2.8),
]
EAST = [
    (2.04, 1.65), (2.3, 2.1), (2.22, 2.7), (2.35, 3.35), (2.8, 3.65), (3.5, 3.52), (4.1, 3.85), (4.85, 3.75), (5.2, 3.2), (4.95, 2.6),
    (5.05, 2.0), (5.6, 1.55), (6.1, 0.95), (5.75, 0.3), (5.2, 0.05), (5.15, -0.5), (5.6, -1.0), (6.35, -1.5), (6.7, -2.4), (6.2, -3.2),
    (5.3, -3.62), (4.4, -3.75), (3.65, -3.45), (3.2, -2.85), (3.0, -2.2), (2.55, -1.8), (2.04, -1.6),
]
# x, y, radius, height: rocks that stand on their own in the sea
AREA = (-12.2, 7.6, -5.2, 5.2)
STACKS = [
    (-11.9, 0.9, 0.55, 1.5), (-11.2, 1.5, 0.34, 0.7), (-12.4, 0.1, 0.28, 0.45), (-9.2, -4.2, 0.42, 0.75), (-10.1, -3.9, 0.24, 0.35),
    (-9.3, 3.2, 0.42, 0.9), (-9.6, 2.5, 0.22, 0.35), (6.3, 2.9, 0.30, 0.36), (6.8, 2.4, 0.16, 0.16),
    (-2.9, 4.3, 0.26, 0.34), (-5.3, -3.6, 0.30, 0.34), (-4.7, -3.95, 0.17, 0.18), (3.3, 4.5, 0.22, 0.22),
]


def place_dial(x, y, scale):
    """Each screen has the dial's rock where that screen has open water. Call this before anything is built."""
    global DIAL, DIAL_SCALE, DIAL_R, AREA
    DIAL, DIAL_SCALE, DIAL_R = (x, y), scale, 1.62 * scale
    x0, x1, y0, y1 = AREA
    AREA = (min(x0, x - 3.2), max(x1, x + 3.2), min(y0, y - 3.2), max(y1, y + 3.2))


def _in_and_far(points, x, y):
    """Distance to a closed outline: above 0 inside, below 0 outside."""
    best, inside = np.full(x.shape, 1e9), np.zeros(x.shape, dtype=bool)
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
        if ay != by:
            inside ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) / (by - ay) * dx)
    return np.where(inside, best, -best)


def _wild(x, y):
    """How ragged the coast may be: not at all along the canal."""
    off = np.maximum(np.abs(x - 1.3) - 0.75, np.maximum(y - np.where(x < 1.3, 2.85, 1.7), -1.65 - y))
    return step(0.05, 0.6, off) * (0.45 + 0.55 * step(1.0, 1.9, np.abs(x - 1.3)))


def shores(x, y):
    """Distance inside each coast: west island, east island, dial skerry."""
    w = _wild(x, y)
    dx = (fbm(x * 1.7, y * 1.7, 4, 3) - 0.5) * 0.85 * w
    dy = (fbm(x * 1.7 + 40, y * 1.7, 4, 5) - 0.5) * 0.85 * w
    west, east = _in_and_far(WEST, x + dx, y + dy), _in_and_far(EAST, x + dx, y + dy)
    r = np.hypot(x - DIAL[0], y - DIAL[1])
    a = np.arctan2(y - DIAL[1], x - DIAL[0])
    reef = 0.10 + 0.95 * step(0.50, 0.80, fbm(np.cos(a) * 1.3 + 9, np.sin(a) * 1.3, 3, 8)) + 0.34 * (fbm(np.cos(a) * 4 + 3, np.sin(a) * 4, 3, 9) - 0.4)
    skerry = DIAL_R + 0.20 + reef - r
    return west, east, skerry


def _way_points():
    return np.array([p[:2] for t in TOWN["tracks"].values() for p in t["points"]])


def off_ways(x, y):
    """Distance to the middle of the nearest rails."""
    flat_x, flat_y = x.ravel(), y.ravel()
    best = np.full(flat_x.shape, 1e9)
    for px, py in _way_points():
        np.minimum(best, (flat_x - px) ** 2 + (flat_y - py) ** 2, out=best)
    return np.sqrt(best).reshape(x.shape)


def _off_box(x, y, cx, cy, hx, hy):
    return np.hypot(np.maximum(np.abs(x - cx) - hx, 0), np.maximum(np.abs(y - cy) - hy, 0))


def off_town(x, y, ways):
    """Distance to anything that must stand on flat ground."""
    best = ways - 0.5
    for b in TOWN["buildings"]:
        across, deep = b["size"][0], b["size"][1]
        if b["faces"] in (90, -90):
            across, deep = deep, across
        best = np.minimum(best, _off_box(x, y, b["at"][0], b["at"][1], across / 2 + 0.12, deep / 2 + 0.12))
    for at, r in ((TOWN["mill"]["at"], 0.95), (TOWN["crane"]["at"], 0.6), (TOWN["signal"]["at"], 0.15)):
        best = np.minimum(best, np.hypot(x - at[0], y - at[1]) - r)
    return np.maximum(best, 0)


def sandy(x, y):
    """1 on the bathing beach of the east island and in two coves of the west one."""
    e = step(2.6, 3.6, x) * step(-0.9, -0.1, 1.9 - y + 0.0 * x)
    south = np.exp(-(((x + 0.85) / 0.55) ** 2 + ((y + 3.05) / 0.45) ** 2) * 1.2)
    north = np.exp(-(((x + 5.5) / 0.8) ** 2 + ((y + 2.6) / 0.5) ** 2) * 1.2)
    return np.clip(np.maximum(e, np.maximum(south, north) * 1.6), 0, 1)


MOUNT = (-9.0, -1.35)
_mount = {}


def _rain_on_a_mountain():
    """A dome that rain has cut for a long time. Water runs to the lowest neighbour, and a stream cuts deeper
    the more water it carries. That is what gives a mountain its ridges."""
    d, nx, ny = 0.05, 112, 96
    x, y = np.meshgrid((np.arange(nx) - nx / 2) * d, (np.arange(ny) - ny / 2) * d)
    r = np.hypot(x / 2.45, y / 2.05) + 0.34 * (fbm(x * 0.9 + 4, y * 0.9 + 2, 3, 90) - 0.5)
    lift = np.clip(1.05 - r, 0, 1) ** 0.8
    z = lift * 0.3 + 0.12 * fbm(x * 3, y * 3, 4, 91) * (lift > 0)
    rng = np.random.default_rng(1)
    z += rng.random(z.shape) * 0.01
    shape, flat = z.shape, None
    sides = [(-1, -1, 1.414), (-1, 0, 1), (-1, 1, 1.414), (0, -1, 1), (0, 1, 1), (1, -1, 1.414), (1, 0, 1), (1, 1, 1.414)]
    index = np.arange(z.size).reshape(shape)
    for _ in range(90):
        z = z + lift * 0.045
        best, to, far = np.zeros(shape), index.copy(), np.ones(shape)
        pad, ipad = np.pad(z, 1, constant_values=9e9), np.pad(index, 1)
        for dy, dx, l in sides:
            other = pad[1 + dy : 1 + dy + ny, 1 + dx : 1 + dx + nx]
            fall = (z - other) / l
            better = fall > best
            best, far = np.where(better, fall, best), np.where(better, l, far)
            to = np.where(better, ipad[1 + dy : 1 + dy + ny, 1 + dx : 1 + dx + nx], to)
        order = np.argsort(z, axis=None)
        water, down = [1.0] * z.size, to.ravel().tolist()
        for i in order[::-1].tolist():
            if down[i] != i:
                water[down[i]] += water[i]
        flat, away = z.ravel().tolist(), far.ravel().tolist()
        still = (lift.ravel() <= 0).tolist()
        for i in order.tolist():
            if still[i]:
                flat[i] = 0.0
            elif down[i] != i:
                f = 0.085 * water[i] ** 0.45 / away[i]
                flat[i] = (flat[i] + f * flat[down[i]]) / (1 + f)
        z = np.array(flat).reshape(shape)
        # loose stone slides off what is too steep
        mean = (np.roll(z, 1, 0) + np.roll(z, -1, 0) + np.roll(z, 1, 1) + np.roll(z, -1, 1)) / 4
        z = z + 0.05 * (mean - z) * (lift > 0)
    return np.stack([z / z.max()])


def crag(x, y):
    """The green mountain with cliffs to the open sea, behind the bakery and clear of the light."""
    if "z" not in _mount:
        _mount["z"] = kept("mountain", _rain_on_a_mountain)[0]
    m = _mount["z"]
    u, v = (np.asarray(x) - MOUNT[0]) / 0.05 + 56, (np.asarray(y) - MOUNT[1]) / 0.05 + 48
    inside = (u >= 0) & (u < 110) & (v >= 0) & (v < 94)
    u, v = np.clip(u, 0, 110), np.clip(v, 0, 94)
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, g = u - i, v - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    peak = (m[j, i] * (1 - f) + m[j, i + 1] * f) * (1 - g) + (m[j + 1, i] * (1 - f) + m[j + 1, i + 1] * f) * g
    peak = np.where(inside, peak, 0) * 2.85
    knoll = 0.60 * step(1.0, 0.1, np.hypot((x + 7.7) / 0.9, (y - 3.1) / 0.8)) * (0.6 + 0.7 * ridged(x * 1.4, y * 1.4, 4, 9))
    return np.maximum(peak, knoll)


def reef_rock(x, y):
    """Broken slabs that lean one way, with deep joints between them."""
    u, v = x * 0.86 + y * 0.5, y * 0.86 - x * 0.5
    u, v = u + 0.25 * (fbm(u * 2, v * 2, 3, 33) - 0.5), v + 0.25 * (fbm(u * 2 + 9, v * 2, 3, 34) - 0.5)
    slab, joint = v / 0.34, u / 0.55 + 0.37 * np.floor(v / 0.34)
    lot = kit._hash(np.floor(joint).astype(np.int64), np.floor(slab).astype(np.int64), 35)
    fs, fj = slab - np.floor(slab), joint - np.floor(joint)
    seam = step(0.0, 0.16, np.minimum(np.minimum(fs, 1 - fs), np.minimum(fj, 1 - fj) * 1.6))
    return (0.05 + 0.26 * lot + 0.16 * fs) * (0.35 + 0.65 * seam) + 0.07 * (ridged(x * 6, y * 6, 3, 32) - 0.6) - 0.02


def heights(x, y):
    west, east, skerry = shores(x, y)
    inland = np.maximum(west, east)
    ways = off_ways(x, y)
    clear = off_town(x, y, ways)
    sand = sandy(x, y)
    rolling = step(0.02, 0.9, clear) * (0.30 * (fbm(x * 0.8, y * 0.8, 3, 11) - 0.30) + 0.05 * (fbm(x * 4, y * 4, 3, 12) - 0.5))
    low_wall = _off_box(x, y, 1.3, 0.0, 0.75, 9)  # no hills right at the canal
    top = np.maximum(rolling, -0.06) * step(0.0, 0.7, low_wall)
    top = top + crag(x, y) * step(0.0, 0.7, clear)
    # rock drops at once, sand runs out slowly
    rock_edge = step(-0.10, 0.16 + 0.10 * noise(x * 3, y * 3, 4), inland)
    sand_edge = step(-0.55, 0.62, inland) ** 0.85
    edge = mix(rock_edge, sand_edge, sand)
    quay = step(0.45, 0.25, np.abs(x - 1.3) - 0.75) * step(-1.75, -1.60, y) * step(0.0, -0.12, y - np.where(x < 1.3, 2.80, 1.62))
    edge = np.maximum(edge, np.where(np.abs(x - 1.3) > 0.75, quay, 0))
    z = -0.8 + (top + 0.8) * edge
    # cliffs show their layers
    steps = 0.17
    bed = (np.floor(z / steps) + step(0.25, 0.9, z / steps - np.floor(z / steps))) * steps
    tall = step(0.25, 0.9, crag(x, y))
    z = mix(z, bed + 0.05 * (noise(x * 9, y * 9, 2) - 0.5), 0.45 * tall * step(0.8, 0.3, west))
    z = z + tall * 0.09 * (ridged(x * 6, y * 6, 3, 82) - 0.6)
    r = np.hypot(x - DIAL[0], y - DIAL[1])
    rough = step(DIAL_R + 0.10, DIAL_R + 0.42, r)
    shelf = -0.8 + 0.62 * step(-0.16, 0.12, skerry) + rough * step(-0.05, 0.25, skerry) * reef_rock(x, y)
    return np.where(skerry > -0.6, np.maximum(shelf, z), z), dict(west=west, east=east, skerry=skerry, ways=ways, clear=clear, sand=sand, inland=inland)


# ---------- the painted ground ----------
GRASS_DEEP = np.array((0.070, 0.165, 0.028))
GRASS = np.array((0.200, 0.365, 0.046))
GRASS_GOLD = np.array((0.54, 0.50, 0.095))
SAND = np.array((0.78, 0.50, 0.235))
SAND_WET = np.array((0.30, 0.20, 0.115))
ROCK = np.array((0.105, 0.084, 0.072))
ROCK_LIGHT = np.array((0.37, 0.285, 0.21))
GRAVEL = np.array((0.62, 0.505, 0.385))
EARTH = np.array((0.38, 0.265, 0.15))
STONE = np.array((0.46, 0.40, 0.32))


def _paving(x, y, size, seed):
    """Setts in running bond: a light and dark value for each stone, and the joints."""
    row = np.floor(y / size)
    along = x / (size * 1.7) + 0.5 * (row % 2)
    lot = kit._hash(np.floor(along).astype(np.int64), row.astype(np.int64), seed)
    fx, fy = along - np.floor(along), y / size - row
    joint = np.minimum(np.minimum(fx, 1 - fx) * 1.7, np.minimum(fy, 1 - fy))
    return lot, step(0.02, 0.10, joint)


def wheat(x, y):
    """The field in the north half of the ring."""
    inside = _off_box(x, y, -2.72, 0.33, 0.98, 0.46)
    return step(0.10, 0.03, inside + 0.05 * (noise(x * 5, y * 5, 6) - 0.5))


def wind(x, y):
    """Bright swathes where the wind lays the grass down. They cross the island from the north-west."""
    u, v = x * 0.8 - y * 0.6, x * 0.6 + y * 0.8
    return step(0.47, 0.66, fbm(u * 0.55 + 3, v * 1.9 + 1.2 * fbm(u * 0.6, v * 0.6, 2, 41), 3, 40))


def colours(x, y, z, facts):
    slope = np.hypot(*np.gradient(z, y[1, 0] - y[0, 0], x[0, 1] - x[0, 0]))
    ways, clear, sand, inland = facts["ways"], facts["clear"], facts["sand"], facts["inland"]
    fine = noise(x * 38, y * 38, 50)
    patch = fbm(x * 1.3, y * 1.3, 4, 51)
    tuft = fbm(x * 9, y * 9, 3, 52)
    c = dye(GRASS_DEEP, GRASS, step(0.25, 0.65, patch * 0.5 + tuft * 0.5))
    c = dye(c, GRASS_GOLD, 0.55 * step(0.45, 0.75, fbm(x * 0.7 + 8, y * 0.7, 3, 53)) + 0.50 * wind(x, y))
    c = c * (0.75 + 0.5 * fine)[..., None]
    # flowers in drifts
    drift = step(0.62, 0.72, fbm(x * 1.1 + 70, y * 1.1, 3, 54)) * (noise(x * 30, y * 30, 55) > 0.80)
    c = dye(c, np.array((0.75, 0.62, 0.42)), drift * 0.7)
    # trodden earth between the houses
    trod = step(0.20, 0.02, clear - 0.18 * (fbm(x * 2.5, y * 2.5, 3, 56) - 0.5)) * 0.6
    c = dye(c, EARTH * (0.8 + 0.4 * tuft[..., None]), trod * step(0.35, 0.6, fbm(x * 1.9, y * 1.9, 3, 57) + 0.12))
    # sand, and the wet line
    dune = step(0.95, 0.55, inland + 0.35 * (patch - 0.5)) * sand
    c = dye(c, SAND * (0.86 + 0.2 * fine[..., None]), dune)
    c = dye(c, SAND_WET, step(SEA + 0.10, SEA + 0.02, z) * dune)
    # rock wherever it is steep or bare
    bare = np.maximum(step(1.55, 2.15, slope + 1.3 * (tuft - 0.5)), step(0.15, 0.04, inland + 0.10 * (tuft - 0.5)) * (1 - sand)) * (1 - 0.9 * dune)
    stone = dye(ROCK, ROCK_LIGHT, step(0.35, 0.7, 0.45 * fbm(x * 4, y * 4, 4, 58) + 0.4 * ridged(x * 7, y * 7, 3, 63) + 0.15 * noise(x * 2, z * 14, 59)))
    lichen = step(0.60, 0.72, fbm(x * 5 + 20, y * 5, 3, 60))
    stone = dye(stone, np.array((0.42, 0.24, 0.05)), 0.55 * lichen * step(0.0, 0.3, z))
    stone = dye(stone, ROCK * 0.35, step(SEA + 0.22, SEA + 0.04, z))
    c = dye(c, stone, bare)
    # the field
    rows = 0.5 + 0.5 * np.sin(x * 2 * math.pi / 0.115)
    c = dye(c, np.array((0.80, 0.54, 0.15)) * (0.72 + 0.4 * rows[..., None]), wheat(x, y))
    # paving: the quays, the station and the bakery yard
    lot, joint = _paving(y, x, 0.135, 61)
    slab = STONE * (0.68 + 0.5 * lot[..., None]) * (0.35 + 0.65 * joint[..., None])
    quay = step(0.62, 0.58, np.abs(np.abs(x - 1.3) - 1.10) + 0.28) * step(-1.68, -1.60, y + 0.10 * (tuft - 0.5)) * step(0.0, -0.08, y + 0.10 * (tuft - 0.5) - np.where(x < 1.3, 2.75, 1.55))
    station = step(0.04, 0.0, _off_box(x, y, -2.9, -1.62, 0.66, 0.50))
    yard = step(0.10, 0.0, _off_box(x, y, -5.28, -1.0, 0.34, 0.75) + 0.12 * (tuft - 0.5))
    crane = step(0.62, 0.58, np.hypot(x + 1.4, y - 2.9))
    c = dye(c, slab, np.maximum.reduce([quay, station, yard, crane]))
    # the ballast of the ways
    grit = noise(x * 55, y * 55, 62)
    stones = dye(GRAVEL * 0.62, GRAVEL * 1.25, grit)
    oil = step(0.13, 0.0, np.abs(ways - 0.0)) * 0.35
    c = dye(c, stones * (1 - oil[..., None]), step(0.44, 0.33, ways + 0.16 * (tuft - 0.5)))
    # the skerry
    c = np.where((facts["skerry"] > -0.6)[..., None], dye(stone, ROCK * 0.35, step(SEA + 0.13, SEA + 0.02, z)), c)
    return np.clip(c, 0, 1)


def picture(name, rgb):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    img.pixels.foreach_set(np.concatenate([rgb, np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    img.pack()
    return img


def kept(name, make):
    """The slow fields are worked out once for each version of these two files."""
    mark = hashlib.md5((Path(__file__).read_bytes() + Path(kit.__file__).read_bytes())).hexdigest()[:10]
    file = Path(tempfile.gettempdir()) / f"living-island-{"".join(c if c.isalnum() else "-" for c in name)}-{mark}.npy"
    if not file.exists():
        np.save(file, make())
    return np.load(file)


def grid(x0, x1, y0, y1, d):
    xs, ys = np.arange(x0, x1 + d / 2, d), np.arange(y0, y1 + d / 2, d)
    return np.meshgrid(xs, ys)


def _textured(nt, img, x0, x1, y0, y1):
    """An image laid flat over the world."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    place = nt.nodes.new("ShaderNodeMapping")
    place.vector_type = "POINT"
    w, h = x1 - x0, y1 - y0
    place.inputs["Scale"].default_value = (1 / w, 1 / h, 0)
    place.inputs["Location"].default_value = (-x0 / w, -y0 / h, 0)
    nt.links.new(geo.outputs["Position"], place.inputs[0])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"
    nt.links.new(place.outputs[0], tex.inputs[0])
    return tex.outputs[0]


def _cracks(nt):
    """Broken stone: layers that lie almost flat, and grain."""
    layers = kit.grain(nt, 2.6, 7, 0.5, stretch=(0.8, 0.8, 2.6))
    return kit.maths(nt, "ADD", kit.maths(nt, "MULTIPLY", kit.ramp(nt, layers, 0.34, 0.66), 0.65), kit.maths(nt, "MULTIPLY", kit.ramp(nt, kit.grain(nt, 9.0, 6, 0.3), 0.34, 0.66), 0.35))


def _chiselled(nt, colour, share):
    """Multiplies a colour by broken stone, as far as `share` says."""
    tone = kit.blend(nt, _cracks(nt), (0.42, 0.40, 0.42), (1.75, 1.62, 1.48))
    lay = nt.nodes.new("ShaderNodeMix")
    lay.data_type, lay.blend_type = "RGBA", "MULTIPLY"
    nt.links.new(colour, lay.inputs[6]), nt.links.new(tone, lay.inputs[7])
    if isinstance(share, (int, float)):
        lay.inputs[0].default_value = share
    else:
        nt.links.new(share, lay.inputs[0])
    return lay.outputs[2]


def ground():
    """The islands as one mesh, with one painted map."""
    d = 0.04
    x, y = grid(*AREA, d)
    z = kept(f"ground heights {DIAL} {DIAL_SCALE}", lambda: heights(x, y)[0])
    h, w = x.shape
    keep = z > SEA - 0.30
    index = np.arange(h * w).reshape(h, w)
    cell = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]
    faces = np.stack([index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]], -1)[cell]
    verts = np.stack([x, y, z], -1).reshape(-1, 3)
    mat, nt, bsdf = kit._nodes("ground")

    def paint_it():
        fx, fy = grid(*AREA, 0.0125)
        return colours(fx, fy, *heights(fx, fy)).astype(np.float32)

    img = picture("ground", kept(f"ground colours {DIAL} {DIAL_SCALE}", paint_it))
    # the map lies flat, so it smears on a cliff. There a grain with cracks and layers, the same from every side, takes over
    lie = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], lie.inputs[0])
    steep = kit.ramp(nt, lie.outputs[2], 0.86, 0.62)
    nt.links.new(_chiselled(nt, _textured(nt, img, *AREA), steep), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Specular IOR Level"].default_value = 0.2
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(kit.maths(nt, "ADD", kit.grain(nt, 16, 5), kit.maths(nt, "MULTIPLY", kit.maths(nt, "MULTIPLY", _cracks(nt), steep), 1.6)), bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    thing = kit.soup("ground", verts, faces, mat)
    thing.data.shade_smooth()
    return thing


def _vector(nt, op, a, b):
    node = nt.nodes.new("ShaderNodeVectorMath")
    node.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, tuple):
            node.inputs[i].default_value = v
        else:
            nt.links.new(v, node.inputs[i])
    return node.outputs[0]


def _waves(nt, turn, long, bend=2.2):
    """One train of waves, `long` metres from crest to crest, that runs towards `turn` degrees."""
    place = nt.nodes.new("ShaderNodeMapping")
    place.vector_type = "TEXTURE"
    place.inputs["Rotation"].default_value = (0, 0, math.radians(turn))
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], place.inputs[0])
    node = nt.nodes.new("ShaderNodeTexWave")
    for key, value in (("Scale", 0.314 / long), ("Distortion", bend), ("Detail", 2.0), ("Detail Scale", 1.6), ("Detail Roughness", 0.5)):
        node.inputs[key].default_value = value
    nt.links.new(place.outputs[0], node.inputs["Vector"])
    return node.outputs[1]


def sea(wake=(), shades=()):
    """One flat sheet. What the shader needs about the coast is in one map: shallow, foam, calm."""
    x0, x1, y0, y1 = -18.0, 18.0, -13.0, 13.0

    def coast():
        x, y = grid(x0, x1, y0, y1, 0.02)
        west, east, skerry = shores(x, y)
        out = -np.maximum(np.maximum(west, east), skerry)
        for sx, sy, r, _ in STACKS:
            out = np.minimum(out, np.hypot(x - sx, y - sy) - r * 0.70 + 0.10 * (fbm(x * 3, y * 3, 3, 76) - 0.5))
        canal = step(0.95, 0.70, np.abs(x - 1.3)) * step(-2.4, -1.5, y) * step(2.6, 1.5, y)
        sand = sandy(x, y) * step(0.0, 1.0, east + 1.5)
        wob = out + 0.30 * (fbm(x * 1.1, y * 1.1, 3, 70) - 0.5)
        shallow = np.maximum(np.exp(-np.maximum(wob, 0) / 0.42) * 0.70, sand * np.exp(-np.maximum(wob, 0) / 0.95))
        shallow = np.maximum(shallow, canal * 0.30)
        # the lee: behind the reefs the water lies still, and the swell only runs far out
        lee = step(8.5, 3.2, out + 1.6 * (fbm(x * 0.35, y * 0.35, 3, 71) - 0.5))
        # foam lives on the shore line only: one torn hem, heavier under the cliffs than on the sand
        ragged = fbm(x * 5, y * 5, 3, 72)
        hem = step(0.15, 0.02, out + 0.16 * (ragged - 0.45))
        swash = 0.42 * np.exp(-(((wob - 0.27) / 0.045) ** 2)) * step(0.46, 0.62, fbm(x * 1.7 + 4, y * 1.7, 3, 73))
        foam = np.maximum(hem * (0.55 + 0.45 * step(0.35, 0.6, fbm(x * 1.4, y * 1.4, 3, 74))), swash) * (1 - 0.92 * canal)
        foam = np.where(canal > 0.5, 0.25 * step(0.04, 0.0, out), foam)
        for ax, ay, spread, strong in wake:
            behind = y - ay
            arm = np.exp(-(((np.abs(x - ax) - 0.20 - spread * behind) / 0.07) ** 2)) * step(0, 0.1, behind) * step(2.4, 0.4, behind)
            churn = np.exp(-(((x - ax) / 0.16) ** 2)) * step(0, 0.1, behind) * step(1.8, 0.3, behind)
            foam = np.maximum(foam, strong * np.maximum(arm, churn) * (0.4 + 0.6 * noise(x * 14, y * 9, 75)))
        return np.stack([shallow, np.clip(foam, 0, 1), np.maximum(canal, lee)], -1).astype(np.float32)

    img = picture("shore", kept(f"shore {wake} {DIAL} {DIAL_SCALE}", coast))

    mat, nt, bsdf = kit._nodes("sea")
    m = lambda op, *v: kit.maths(nt, op, *v)
    part = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(_textured(nt, img, x0, x1, y0, y1), part.inputs[0])
    near, white, calm = part.outputs[0], part.outputs[1], part.outputs[2]
    drift = kit.grain(nt, 0.10, 3, 0.4)
    deep = kit.blend(nt, kit.ramp(nt, drift, 0.3, 0.7), (0.002, 0.032, 0.056), (0.004, 0.056, 0.078))
    # weed and stones show through where it is not deep
    weed = kit.ramp(nt, kit.grain(nt, 1.5, 5, 0.8), 0.46, 0.60)
    shelf = kit.blend(nt, kit.ramp(nt, near, 0.35, 0.95), (0.012, 0.120, 0.130), (0.120, 0.300, 0.240))
    shelf = kit.blend(nt, m("MULTIPLY", weed, 0.62), shelf, (0.010, 0.060, 0.062))
    water = kit.blend(nt, kit.ramp(nt, near, 0.02, 0.50), deep, shelf)
    # long soft swell, seen as light and dark and not as sparks
    roll = kit.ramp(nt, kit.grain(nt, 0.62, 3, 0.5, stretch=(1, 0.34, 1)), 0.38, 0.64)
    water = kit.blend(nt, m("MULTIPLY", roll, 0.30), water, (0.012, 0.085, 0.100))
    # foam breaks into a net
    net = nt.nodes.new("ShaderNodeTexVoronoi")
    net.feature = "DISTANCE_TO_EDGE"
    net.inputs["Scale"].default_value = 7.5
    warp = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    push = nt.nodes.new("ShaderNodeTexNoise")
    push.inputs["Scale"].default_value = 3.0
    nt.links.new(warp, push.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "MULTIPLY_ADD"
    nt.links.new(push.outputs[1], add.inputs[0])
    add.inputs[1].default_value = (0.35, 0.35, 0)
    nt.links.new(warp, add.inputs[2])
    nt.links.new(add.outputs[0], net.inputs["Vector"])
    holes = m("SUBTRACT", 1.0, kit.ramp(nt, net.outputs[0], 0.02, 0.22))
    froth = kit.ramp(nt, m("ADD", m("MULTIPLY", white, 1.25), m("MULTIPLY", m("SUBTRACT", holes, 0.75), 0.78)), 0.26, 0.86)
    # white horses far out
    caps = kit.ramp(nt, m("MULTIPLY", kit.grain(nt, 2.6, 4, 0.6, stretch=(1, 0.45, 1)), kit.ramp(nt, kit.grain(nt, 0.35, 2), 0.45, 0.65)), 0.60, 0.66, 0, 0.35)
    froth = m("MAXIMUM", froth, m("MULTIPLY", caps, m("POWER", m("SUBTRACT", 1.0, calm), 2.0)))
    # under the foam the water is full of air, and pale
    water = kit.blend(nt, m("MULTIPLY", kit.ramp(nt, white, 0.05, 0.75), 0.55), water, (0.17, 0.33, 0.31))
    nt.links.new(kit.blend(nt, froth, water, (0.62, 0.65, 0.62)), bsdf.inputs["Base Color"])
    nt.links.new(m("MAXIMUM", kit.ramp(nt, froth, 0, 1, 0.16, 0.85), kit.ramp(nt, calm, 0, 1, 0.22, 0.30)), bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.33
    tilt = nt.nodes.new("ShaderNodeBump")
    tilt.inputs["Distance"].default_value = 1.0
    swell = m("ADD", m("MULTIPLY", _waves(nt, -37, 1.25), 0.62), m("MULTIPLY", _waves(nt, -12, 0.66), 0.38))
    chop = kit.grain(nt, 4.4, 3, 0.7, stretch=(1, 0.55, 1))
    rip = kit.grain(nt, 13.0, 2, 0.4)
    still = lambda least: kit.ramp(nt, calm, 0, 1, 1.0, least)
    height = m("ADD", m("ADD", m("MULTIPLY", m("MULTIPLY", swell, 0.105), still(0.30)), m("MULTIPLY", m("MULTIPLY", chop, 0.060), still(0.14))), m("MULTIPLY", m("MULTIPLY", rip, 0.010), still(0.35)))
    nt.links.new(m("ADD", height, m("MULTIPLY", froth, 0.01)), tilt.inputs["Height"])
    nt.links.new(tilt.outputs[0], bsdf.inputs["Normal"])
    # the gold on the water: waves that lean between the eye and the sun, as a water shader in a page would do it
    vector = lambda op, a, b=None: _vector(nt, op, a, b)
    eye = nt.nodes.new("ShaderNodeNewGeometry").outputs["Incoming"]
    half = vector("NORMALIZE", vector("ADD", eye, tuple(light.SUN)))
    lean = nt.nodes.new("ShaderNodeVectorMath")
    lean.operation = "DOT_PRODUCT"
    nt.links.new(tilt.outputs[0], lean.inputs[0]), nt.links.new(half, lean.inputs[1])
    facing = m("MAXIMUM", lean.outputs["Value"], 0.0)
    gold = m("ADD", m("MULTIPLY", m("POWER", facing, 34.0), 0.17), m("MULTIPLY", m("POWER", facing, 200.0), 0.9))
    gold = m("MULTIPLY", gold, m("SUBTRACT", 1.0, m("MULTIPLY", froth, 0.8)))
    gold = m("MULTIPLY", gold, m("SUBTRACT", 1.0, m("MULTIPLY", calm, 0.55)))
    if shades:
        spot = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], spot.inputs[0])
        gold = m("MULTIPLY", gold, m("SUBTRACT", 1.0, kit.cloud_mask(nt, spot.outputs[0], spot.outputs[1], shades)))
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.52, 0.16, 1)
    nt.links.new(gold, bsdf.inputs["Emission Strength"])
    s = 400
    thing = kit.mesh("sea", [(-s, -s, SEA), (s, -s, SEA), (s, s, SEA), (-s, s, SEA)], [(0, 1, 2, 3)], mat)
    return thing


def height_at(x, y):
    z, facts = heights(np.atleast_2d(np.asarray(x, dtype=float)), np.atleast_2d(np.asarray(y, dtype=float)))
    return z[0], {k: v[0] for k, v in facts.items()}


def rocks():
    """Boulders along the wild coast, and the stacks out at sea."""
    rng = np.random.default_rng(5)
    shapes = [kit.lump(s, 3, 0.45, 0.80, cuts=16, bite=(0.30, 0.72)) for s in range(7)]
    small = [kit.lump(s + 20, 2, 0.35, 0.80, cuts=13, bite=(0.32, 0.75)) for s in range(7)]
    verts, faces, tint = [], [], []
    count = 0

    def put(shape, at, size, turn, dark):
        nonlocal count
        v, f = shape
        c, s = math.cos(turn), math.sin(turn)
        p = np.stack([(v[:, 0] * c - v[:, 1] * s) * size[0], (v[:, 0] * s + v[:, 1] * c) * size[1], v[:, 2] * size[2]], 1) + at
        layer = step(0.35, 0.7, 0.5 * fbm(p[:, 0] * 5, p[:, 1] * 5, 3, 58) + 0.5 * noise(p[:, 0] * 2 + p[:, 1] * 2, p[:, 2] * 11, 59))
        col = dye(ROCK, ROCK_LIGHT, layer) * dark
        moss = step(0.55, 0.7, fbm(p[:, 0] * 4 + 20, p[:, 1] * 4, 3, 60)) * step(0.1, 0.5, p[:, 2])
        col = dye(col, np.array((0.36, 0.23, 0.06)), moss * 0.6)
        col = dye(col, ROCK * 0.28, step(SEA + 0.16, SEA + 0.02, p[:, 2]))
        verts.append(p), faces.append(f + count), tint.append(col)
        count += len(v)

    x = np.concatenate([rng.uniform(-11.7, 7.4, 48000), rng.uniform(DIAL[0] - 3, DIAL[0] + 3, 9600)])
    y = np.concatenate([rng.uniform(-4.7, 4.7, 48000), rng.uniform(DIAL[1] - 3, DIAL[1] + 3, 9600)])
    west, east, skerry = shores(x, y)
    inland = np.maximum(west, east)
    sand = sandy(x, y)
    placed = np.zeros((0, 3))
    for i in range(len(x)):
        near = inland[i] if abs(inland[i]) < abs(skerry[i]) else skerry[i]
        if kit.noise(x[i] * 0.9 + 50, y[i] * 0.9, 77) < rng.uniform(0.25, 0.70) or not -0.30 < near < 0.10 or rng.random() < sand[i] * 0.97 or abs(x[i] - 1.3) < 0.85 or abs(x[i] - 1.3) < 1.05 and -1.75 < y[i] < (2.85 if x[i] < 1.3 else 1.7):
            continue
        r = 0.035 + 0.30 * rng.random() ** 3.0 + (0.10 * rng.random() if x[i] < -6.6 else 0)
        if abs(skerry[i]) < 0.4:
            r = min(r, 0.17)
        if len(placed) and (np.hypot(placed[:, 0] - x[i], placed[:, 1] - y[i]) < (placed[:, 2] + r) * 0.72).any():
            continue
        placed = np.vstack([placed, (x[i], y[i], r)])
        put((shapes if r > 0.14 else small)[i % 7], (x[i], y[i], SEA + r * 0.12), (r * rng.uniform(0.9, 1.3), r, r * rng.uniform(0.8, 1.25)), rng.uniform(0, 6.3), rng.uniform(0.75, 1.15))
    # stones that lie on the dial's reef, clear of the ring
    a, far = rng.uniform(0, 2 * math.pi, 420), DIAL_R + 0.16 + rng.uniform(0, 1.25, 420)
    x, y = DIAL[0] + far * np.cos(a), DIAL[1] + far * np.sin(a)
    z, f = height_at(x, y)
    for i in np.flatnonzero(f["skerry"] > 0.08):
        r = 0.030 + 0.13 * rng.random() ** 2.2
        if far[i] - r < DIAL_R + 0.10 or (np.hypot(placed[:, 0] - x[i], placed[:, 1] - y[i]) < (placed[:, 2] + r) * 0.85).any():
            continue
        placed = np.vstack([placed, (x[i], y[i], r)])
        put(small[i % 7], (x[i], y[i], z[i] + r * 0.25), (r * rng.uniform(0.9, 1.4), r, r * rng.uniform(0.7, 1.0)), rng.uniform(0, 6.3), rng.uniform(0.8, 1.25))
    for i, (sx, sy, r, h) in enumerate(STACKS):
        put(shapes[i % 7], (sx, sy, SEA + h * 0.18), (r, r * 0.85, h), i * 1.3, 1.0)
        put(shapes[(i + 3) % 7], (sx + r * 0.7, sy - r * 0.5, SEA), (r * 0.55, r * 0.6, h * 0.45), i * 2.1, 0.9)
    mat, nt, bsdf = kit._nodes("rock")
    tone = nt.nodes.new("ShaderNodeVertexColor")
    tone.layer_name = "tint"
    stone = _chiselled(nt, tone.outputs[0], 1.0)
    nt.links.new(kit.used(nt, stone, (0.40, 0.33, 0.26), 0.45), bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.030
    nt.links.new(_cracks(nt), bump.inputs["Height"]), nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.8
    return kit.soup("rocks", np.concatenate(verts), np.concatenate(faces), mat, np.concatenate(tint)), placed


def _blades(x, y, z, tall, lean, wide, colour_low, colour_top, rng):
    """One triangle for each blade, bent by the wind."""
    n = len(x)
    turn = rng.uniform(0, 2 * math.pi, n)
    dx, dy = np.cos(turn) * wide, np.sin(turn) * wide
    reach = lean * tall
    a = np.stack([x - dx, y - dy, z - 0.01], 1)
    b = np.stack([x + dx, y + dy, z - 0.01], 1)
    c = np.stack([x + 0.80 * reach + rng.normal(0, 0.012, n), y - 0.60 * reach + rng.normal(0, 0.012, n), z + tall * np.sqrt(np.maximum(1 - 0.6 * lean**2, 0.2))], 1)
    verts = np.stack([a, b, c], 1).reshape(-1, 3)
    tint = np.stack([colour_low, colour_low, colour_top], 1).reshape(-1, 3)
    return verts, tint


def grass(amount=1.0):
    rng = np.random.default_rng(9)
    n = int(300000 * amount)
    x, y = rng.uniform(-11.0, 6.6, n), rng.uniform(-4.0, 4.0, n)
    z, f = height_at(x, y)
    e = 0.05
    zx, _ = height_at(x + e, y)
    zy, _ = height_at(x, y + e)
    slope = np.hypot(zx - z, zy - z) / e
    patch = fbm(x * 1.3, y * 1.3, 4, 51)
    ok = (f["inland"] > 0.12 + f["sand"] * (0.55 + 0.5 * (patch - 0.5))) & (f["ways"] > 0.40) & (slope < 1.5) & (z > -0.1)
    ok &= ((np.abs(x - 1.3) > 1.12) | (y < -1.8) | (y > np.where(x < 1.3, 2.85, 1.7))) & (f["clear"] > 0.03) & (np.hypot(x + 1.4, y - 2.9) > 0.62)
    ok &= rng.random(n) < 0.35 + 1.3 * step(0.0, 0.25, f["clear"])
    field = wheat(x, y) > 0.5
    ok &= ~field
    x, y, z, clear = x[ok], y[ok], z[ok], f["clear"][ok]
    w = wind(x, y)
    gold = 0.55 * step(0.45, 0.75, fbm(x * 0.7 + 8, y * 0.7, 3, 53)) + 0.35 * w
    top = dye(dye(GRASS * 1.15, GRASS_GOLD * 1.25, gold), np.array((0.80, 0.70, 0.30)), 0.60 * w)
    top = top * rng.uniform(0.75, 1.25, len(x))[:, None]
    tall = (0.045 + 0.060 * rng.random(len(x))) * (0.55 + 0.45 * step(0.0, 0.5, clear))
    v1, t1 = _blades(x, y, z, tall, 0.45 + 0.50 * w, 0.0085, GRASS_DEEP * 1.1 + 0 * top, top, rng)
    # the wheat stands in rows
    m = int(34000 * amount)
    wx, wy = rng.uniform(-3.75, -1.7, m), rng.uniform(-0.18, 0.84, m)
    wx = np.round(wx / 0.115) * 0.115 + rng.normal(0, 0.017, m)
    good = wheat(wx, wy) > 0.5
    wx, wy = wx[good], wy[good]
    gust = wind(wx * 1.6 + 3, wy * 1.6)
    ripe = dye(np.array((0.95, 0.62, 0.15)), np.array((1.0, 0.84, 0.40)), 0.35 + 0.65 * gust) * rng.uniform(0.8, 1.2, len(wx))[:, None]
    v2, t2 = _blades(wx, wy, 0 * wx, rng.uniform(0.12, 0.17, len(wx)), 0.30 + 0.4 * gust, 0.0085, np.array((0.80, 0.50, 0.13)) + 0 * ripe, ripe, rng)
    verts, tint = np.concatenate([v1, v2]), np.concatenate([t1, t2])
    faces = np.arange(len(verts), dtype=np.int32).reshape(-1, 3)
    return kit.soup("grass", verts, faces, kit.leafy("blade", (0, 0, 0), (0.62, 0.55, 0.12), 0.45, "tint"), tint)


def bushes(places):
    """Trees and shrubs: a dark core and a shell of small leaves that the low sun shines through.
    places: x, y, z, crown radius, trunk height, how flat, kind (0 pine, 1 broadleaf, 2 gorse)."""
    rng = np.random.default_rng(13)
    core_v, core_f = kit.lump(3, 2, 0.5, 1.0, faceted=False)
    verts, tint, cv, cf, trunks = [], [], [], [], []
    total = base = 0
    TONES = [((0.020, 0.045, 0.018), (0.085, 0.130, 0.035)), ((0.035, 0.065, 0.015), (0.170, 0.200, 0.045)), ((0.045, 0.070, 0.015), (0.62, 0.42, 0.04))]
    for x, y, z, r, up, flat, kind in places:
        lobes = [(0, 0, 0, 1.0)] + [(math.cos(a) * 0.62, math.sin(a) * 0.62, rng.uniform(-0.25, 0.25), rng.uniform(0.45, 0.7)) for a in rng.uniform(0, 6.3, 4 if r > 0.16 else 2)]
        drift = up * 0.35
        for lx, ly, lz, s in lobes:
            c = np.array((x + drift * 0.8 + lx * r, y - drift * 0.6 + ly * r, z + up + (lz + 0.2) * r * flat))
            rr = r * s
            v = core_v * np.array((rr, rr, rr * flat)) * 0.82 + c
            cv.append(v), cf.append(core_f + base)
            base += len(v)
            n = int(150 * (rr / 0.2) ** 1.3) + 40
            d = rng.normal(size=(n, 3))
            d /= np.linalg.norm(d, axis=1)[:, None]
            d[:, 2] = np.abs(d[:, 2]) * 0.9 - 0.2
            p = c + d * np.array((rr, rr, rr * flat)) * rng.uniform(0.80, 1.10, (n, 1))
            leaf = 0.030 if kind != 2 else 0.020
            t1 = rng.normal(size=(n, 3))
            t1 /= np.linalg.norm(t1, axis=1)[:, None]
            t2 = np.cross(t1, d)
            t2 /= np.linalg.norm(t2, axis=1)[:, None] + 1e-6
            verts.append(np.stack([p - t1 * leaf, p + t1 * leaf, p + t2 * leaf * 1.7], 1).reshape(-1, 3))
            low, high = (np.array(t) for t in TONES[kind])
            lit = np.clip(0.35 + 0.75 * d[:, 2] + rng.normal(0, 0.18, n), 0, 1)
            tint.append(np.repeat(dye(low, high, lit), 3, 0))
            total += n
        if up > 0.05:
            trunks.append([(x, y, z - 0.05), (x + drift * 0.3, y - drift * 0.2, z + up * 0.5), (x + drift * 0.8, y - drift * 0.6, z + up * 1.05)])
    v = np.concatenate(verts)
    kit.soup("leaves", v, np.arange(len(v), dtype=np.int32).reshape(-1, 3), kit.leafy("leaf", (0, 0, 0), (0.42, 0.42, 0.06), 0.4, "tint"), np.concatenate(tint))
    kit.soup("cores", np.concatenate(cv), np.concatenate(cf), kit.paint("core", (0.022, 0.038, 0.014), 0.9))
    bark = kit.paint("bark", (0.10, 0.060, 0.035), 0.9)
    for t in trunks:
        kit.tube(t, [0.030, 0.022, 0.015], bark, sides=5)
    return total
