"""The town as a stop-motion set: felt hills, clay houses, a knitted river. Places come from town/layout.json.

Test Exclusion: a throwaway sketch in Blender. Its proof is the picture it makes.
"""
import json
import math
from pathlib import Path

import numpy as np

import kit
from kit import Piece, ball, blend, clay, cloth, curve, felt, fibres, fuzz, glow, grid, join, lin, noise, noise3, rbox, rng, round_turned, smooth, thing, tube, turn, yarn

HERE = Path(__file__).parent
TOWN = json.loads((HERE / "../../town/layout.json").resolve().read_text("utf8"))

LILAC, HEATHER, MOSS, SAND, ROSE = "#cfbfe4", "#b7a2d4", "#b4cb92", "#f8dfb8", "#efb2b0"
OAT, PLUM, COCOA, CREAM = "#fbf3e6", "#6d3f63", "#c39079", "#fbf0dc"
RED, MUSTARD, PETROL, FOREST = "#dc3a28", "#f0ab22", "#236a86", "#3f8a64"
TEAL, AQUA, FOAM, DEEP = "#6fbcc4", "#b4e2dd", "#fbf6ea", "#4a8b98"
LAMP = "#ff9c2c"
WALL_LOW = TOWN["tray"]["z"][0]
CANAL = TOWN["canal"]["x"]
WATER = TOWN["canal"]["water"]


# ---------------------------------------------------------------- the ground
def outline(x0, x1, y0, y1, radii, inset, wobble, seed):
    """A soft four-cornered shape. Radii in the order front left, front right, back right, back left."""
    pts, nrm = [], []
    for (cx, cy, sx, sy, a0), r in zip(((x0, y0, 1, 1, 180), (x1, y0, -1, 1, 270), (x1, y1, -1, -1, 0), (x0, y1, 1, -1, 90)), radii):
        for i in range(15):
            a = math.radians(a0 + 90 * i / 14)
            pts.append((cx + sx * r + math.cos(a) * r, cy + sy * r + math.sin(a) * r, 0))
            nrm.append((math.cos(a), math.sin(a), 0))
    pts, nrm = np.array(pts), np.array(nrm)
    closed_p, closed_n = np.vstack([pts, pts[:1]]), np.vstack([nrm, nrm[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(closed_p, axis=0), axis=1))])
    at = np.arange(0, s[-1], 0.05)
    p = np.stack([np.interp(at, s, closed_p[:, k]) for k in range(3)], 1)
    n = np.stack([np.interp(at, s, closed_n[:, k]) for k in range(3)], 1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    push = noise(p, 0.7, seed) * wobble * np.where(np.abs(n[:, 1]) + (np.abs(p[:, 0] - 1.3) > 1.2) > 0.5, 1, 0.25)
    return p + n * (push - inset)[:, None], n


def inside(p, edge):
    """Whether points lie inside a closed line."""
    a, b = edge[:, :2], np.roll(edge[:, :2], -1, 0)
    x, y = p[:, 0][:, None], p[:, 1][:, None]
    cross = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        hit = x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return (cross & hit).sum(1) % 2 == 1


def near_track(p, reach=0.6):
    d = np.full(len(p), 9.0)
    for track in TOWN["tracks"].values():
        t = np.array(track["points"])[:, :2]
        for k in range(0, len(p), 4000):
            q = p[k : k + 4000, None, :2] - t[None]
            d[k : k + 4000] = np.minimum(d[k : k + 4000], np.sqrt((q**2).sum(2)).min(1))
    return d < reach


def town_colour(p):
    """Heather on the mill side with a green patch in the ring, sand on the sea side."""
    wisp = noise(p, 1.1, 2) * 0.9 + noise(p, 4.5, 3) * 0.45 + noise(p * [1, 3, 1], 9, 4) * 0.25
    c = blend(lin(LILAC), lin(HEATHER), smooth(-0.25, 0.45, wisp))
    ring = np.maximum(np.abs(p[:, 0] + 2.75) - 1.35, np.abs(p[:, 1] + 0.75) - 1.65)
    c = blend(c, lin(MOSS), smooth(0.25, -0.15, ring + wisp * 0.35))
    south = smooth(-1.9, -3.4, p[:, 1] + wisp * 0.9) * smooth(-1.0, -4.5, p[:, 0])
    c = blend(c, lin(ROSE), south * 0.75)
    east = smooth(1.2, 1.4, p[:, 0])
    beach = blend(lin(SAND), lin("#f3cdaa"), smooth(-0.3, 0.5, wisp))
    beach = blend(beach, lin(ROSE), smooth(1.2, 3.2, p[:, 1] + wisp) * 0.55)
    c = blend(c, beach, east)
    return c * (1 + 0.10 * noise(p, 13, 6))[:, None]


def cushion(name, x0, x1, radii, seed):
    (y0, y1) = TOWN["tray"]["y"]
    profile = [(0.42, -0.002), (0.24, 0.0), (0.15, -0.02), (0.07, -0.07), (0.015, -0.15), (-0.03, -0.27), (-0.055, -0.42), (-0.05, -0.58), (-0.02, -0.74), (0.05, -0.90), (0.1, -1.0)]
    rows = []
    for inset, z in profile:
        p, _ = outline(x0, x1, y0, y1, radii, inset, 0.16, seed)
        p[:, 2] = z
        rows.append(p)
    n = len(rows[0])
    v = np.concatenate(rows)
    q = grid(n, len(rows), wrap_u=True)[:, ::-1]
    v = v + noise3(v, 1.8, seed) * 0.05 * smooth(0.02, -0.3, v[:, 2])[:, None]
    c = town_colour(v) * (0.92 + 0.08 * smooth(-0.9, 0, v[:, 2]))[:, None]
    thing(name + " side", v, q, felt(), col=c)
    fuzz(name + " side fuzz", v, q, c, per_area=1100, length=0.10, lie=0.72, seed=int(seed))
    edge, _ = outline(x0, x1, y0, y1, radii, 0.30, 0.16, seed)
    step = 0.045
    gx, gy = np.arange(x0 - 0.1, x1 + 0.1, step), np.arange(y0 - 0.1, y1 + 0.1, step)
    g = np.stack(np.meshgrid(gx, gy), -1).reshape(-1, 2)
    g = np.concatenate([g, np.zeros((len(g), 1))], 1)
    ok = inside(g, edge)
    q = grid(len(gx), len(gy))
    q = q[ok[q].all(1)]
    # track beds need a flat ground, the rest may roll a little, but not at the edge
    room = np.minimum.reduce([g[:, 0] - x0, x1 - g[:, 0], g[:, 1] - y0, y1 - g[:, 1]])
    g[:, 2] = np.where(near_track(g), 0.0, (0.03 * noise(g, 1.3, seed) + 0.012 * noise(g, 5, seed)) * smooth(0.4, 0.9, room)) + 0.003
    c = town_colour(g)
    thing(name + " top", g, q, felt(), col=c)
    fuzz(name + " top fuzz", g, q, c, per_area=1250, length=0.095, lie=0.80, seed=int(seed) + 5, keep=lambda m: np.where(near_track(m, 0.42), 0.03, 1.0))
    blanket_stitch(name, x0, x1, y0, y1, radii, seed)


def blanket_stitch(name, x0, x1, y0, y1, radii, seed):
    """Thick thread sewn around the edge of a cushion."""
    top, n = outline(x0, x1, y0, y1, radii, 0.14, 0.16, seed)
    low, _ = outline(x0, x1, y0, y1, radii, -0.06, 0.16, seed)
    top[:, 2], low[:, 2] = 0.0, -0.30
    parts = []
    for i in range(0, len(top) - 6, 6):
        if min(abs(top[i, 0] - CANAL[0]), abs(top[i, 0] - CANAL[1])) < 0.32 and abs(n[i, 0]) > 0.6:
            continue
        a, b, c = top[i], low[i], low[i + 6]
        parts.append(tube(curve([a + [0, 0, -0.03], a + n[i] * 0.07 + [0, 0, 0.012], b + n[i] * 0.02 + [0, 0, 0.10], b + n[i] * 0.022], 0.04), 0.021, 7))
        if np.linalg.norm(c - b) < 0.5:
            parts.append(tube(curve([b + n[i] * 0.022, (b + c) / 2 + n[i] * 0.035 + [0, 0, -0.015], c + n[i + 6] * 0.022], 0.04), 0.021, 7))
    s = join(parts)
    thing(name + " stitches", s[0], s[1], yarn(), col=lin(CREAM), uvw=s[2])


BENDS = np.array([(-9, -3.2), (-5, -0.1), (-3.6, 1.2), (-3.2, 1.3), (3.2, 1.3), (4.4, 1.75), (5.4, 2.55), (6.4, 3.1), (7.4, 3.05), (8.4, 2.3), (9.4, 1.0), (10.4, -0.5), (12, -3)])


def river_middle(y):
    """Where the river runs, and how high: from behind the hills, through the town, over the front edge."""
    y = np.asarray(y, float)
    fine = np.linspace(-9, 12, 420)
    x = np.convolve(np.pad(np.interp(fine, BENDS[:, 0], BENDS[:, 1]), 10, "edge"), np.ones(21) / 21, "valid")
    x = np.where((y > -3.2) & (y < 3.2), 1.3, np.interp(y, fine, x))
    t, f = np.clip(y - 3.2, 0, None), np.clip(-3.35 - y, 0, None)
    return x, WATER + 0.09 * t - 0.62 * smooth(0, 0.75, f)


def land(p):
    """Height of the wide ground around the cushions."""
    x, y = p[:, 0], p[:, 1]
    back = np.maximum(y - 3.15, -x - 6.35)
    z = WALL_LOW + 0.86 * smooth(0.1, 1.7, back) + 0.13 * np.clip(back - 1.2, 0, None)
    z = z + (0.30 * noise(p, 0.35, 8) + 0.09 * noise(p, 1.1, 9)) * smooth(0.2, 1.8, back)
    rx, rz = river_middle(y)
    d = np.abs(x - rx)
    dip = smooth(1.25, 0.55, d) * (y > 3.0)
    return z * (1 - dip) + (rz - 0.12) * dip


def wide_ground():
    step = 0.085
    gx, gy = np.arange(-15, 14, step), np.arange(-8, 14, step)
    g = np.stack(np.meshgrid(gx, gy), -1).reshape(-1, 2)
    g = np.concatenate([g, np.zeros((len(g), 1))], 1)
    g[:, 2] = land(g)
    wisp = noise(g, 0.8, 21) + 0.5 * noise(g, 3.5, 22) + 0.25 * noise(g * [1, 3, 1], 8, 23)
    near = blend(lin("#b2e4c2"), lin("#d6f4d4"), smooth(-0.4, 0.5, wisp))
    back = np.maximum(g[:, 1] - 3.0, -g[:, 0] - 6.3)
    far = blend(blend(lin("#a9d6ae"), lin("#d6ecc0"), smooth(-0.3, 0.5, wisp)), lin("#f6c9c4"), smooth(0.05, 0.55, noise(g, 0.33, 77)) * 0.6)
    c = blend(near, far, smooth(-0.2, 1.5, back + wisp * 0.8))
    q = grid(len(gx), len(gy))
    thing("wide ground", g, q, felt(), col=c)
    keep = lambda m: ((m[:, 0] > -12) & (m[:, 0] < 10.5) & (m[:, 1] < 10)).astype(float)
    fuzz("wide ground fuzz", g, q, c, per_area=1100, length=0.085, lie=0.86, radius=0.0030, keep=keep, seed=31, tint=0.03)


def hill(at, size, colour, seed, fuzzy=1000):
    v, q = ball(size, 44)
    p = v + np.asarray(at)
    v = v * (1 + 0.16 * noise(p, 0.55, seed) + 0.05 * noise(p, 1.9, seed))[:, None] + np.asarray(at)
    wisp = noise(v, 1.0, seed + 1) + 0.5 * noise(v, 4.5, seed + 2)
    base = lin(colour)
    c = blend(base * 0.90, np.clip(base * 1.08 + 0.03, 0, 1), smooth(-0.5, 0.5, wisp))
    thing("hill", v, q, felt(), col=c)
    fuzz("hill fuzz", v, q, c, per_area=fuzzy, length=0.10, lie=0.80, radius=0.0032, tint=0.03, seed=int(seed), keep=lambda m: (m[:, 2] > -0.9).astype(float))
    return v


# ---------------------------------------------------------------- wool
def knit(name, place, columns, rows, colour, pitch, high, thick):
    """Knitting as the eye reads it: every stitch is a V of two fat legs, tucked under the next one."""
    t = np.linspace(0, 1, 9)
    parts, cols = [], []
    radius = thick * np.interp(t, [0, 0.18, 0.5, 0.82, 1], [0.62, 0.96, 1.08, 0.94, 0.55])
    for row in range(rows):
        for column in range(columns):
            for way in (-1, 1):
                u = (column + 0.5 + way * (0.10 + 0.27 * t)) * pitch
                v = (row + 1.62 * t) * high
                w = thick * (1.25 * np.sin(math.pi * np.clip(t * 0.92 + 0.10, 0, 1)) - 0.55)
                shape = tube(place(u, v, w), radius, 9)
                parts.append(shape)
                cols.append(np.broadcast_to(colour(row, shape[0]), shape[0].shape))
    s = join(parts)
    return thing(name, s[0], s[1], yarn(11), col=np.concatenate(cols), uvw=s[2])


def river():
    high, pitch, columns = 0.205, 0.282, 6
    wide = pitch * columns
    y_front, y_back = -4.6, 11.0
    ys = np.linspace(y_back, y_front, 900)
    x, z = river_middle(ys)
    line = np.stack([x, ys, z], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    rows = int(s[-1] / high) - 2

    def place(u, v, w):
        at = np.clip(v, 0, s[-1])
        c = np.stack([np.interp(at, s, line[:, k]) for k in range(3)], 1)
        e = np.stack([np.interp(np.clip(at + 0.05, 0, s[-1]), s, line[:, k]) for k in range(3)], 1) - np.stack([np.interp(np.clip(at - 0.05, 0, s[-1]), s, line[:, k]) for k in range(3)], 1)
        e /= np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
        side = np.stack([-e[:, 1], e[:, 0], np.zeros(len(e))], 1)
        side /= np.linalg.norm(side, axis=1)[:, None]
        up = np.cross(e, side)
        up *= np.sign(up[:, 2:3])
        a = u - wide / 2
        swell = 0.035 * np.sin(at * 3.1 + a * 1.4) + 0.02 * np.sin(at * 5.3 - a * 2.2)
        return c + side * a[:, None] + up * (w + swell)[:, None]

    band = np.random.default_rng(3).random(rows)

    def colour(row, v):
        k = 0.5 + 0.5 * math.sin(row * 0.42) + 0.35 * math.sin(row * 0.13 + 1)
        c = blend(lin(TEAL), lin(AQUA), np.clip(k * 0.62 + noise(v, 1.6, 40) * 0.5, 0, 1))
        if band[row] > 0.93 or band[row - 1] > 0.965:
            c = blend(c, lin(FOAM), np.full(len(v), 0.85))
        return c * 0.98

    knit("river", place, columns, rows, colour, pitch, high, 0.072)
    # a dark sheet below, so no light comes through the loops
    at = np.linspace(0, s[-1], 260)
    u = np.linspace(-0.12, wide + 0.12, 9)
    uu, vv = np.meshgrid(u, at)
    thing("river bed", place(uu.ravel(), vv.ravel(), np.full(uu.size, -0.05)), grid(9, 260), felt(), col=lin(DEEP))


def pompom(at, r, colour, n=1900, thick=0.0125, seed=1, light=None):
    g = np.random.default_rng(seed)
    d = g.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    base = lin(colour)
    c = np.where(g.random((n, 1)) < 0.3, lin(light or colour) if light else base * 1.12, base) * g.normal(1, 0.10, (n, 1))
    at = np.asarray(at, float)
    v, q = ball(r * 0.72, 12)
    thing("pompom core", v + at, q, felt(), col=base * 0.55)
    fibres("pompom", at + d * r * 0.55, d, r * 0.45 * g.normal(1, 0.08, n), np.clip(c, 0, 1), thick, 0.35, 4, seed=seed)


def cotton(at, r, colour="#fffaf4", seed=1, squash=0.8, wisps=1.0):
    """A pulled piece of cotton wool: a lumpy body, a close skin of fine curls and a few wisps."""
    g = np.random.default_rng(seed)
    v, q = ball((r, r, r * squash), 22)
    v = v * (1 + 0.34 * noise(v + seed, 1.7 / r, seed) + 0.16 * noise(v + seed, 4.2 / r, seed))[:, None] + np.asarray(at, float)
    c = lin(colour)
    ob = thing("cotton core", v, q, made_cotton(), col=c)
    fuzz("cotton", v, q, c, per_area=5200 * min(1, 0.4 / r) ** 0.6, length=0.17 * r ** 0.75, lie=0.78, radius=0.0019, curl=5.5, tint=0.02, seed=seed)
    fuzz("cotton wisps", v, q, c, per_area=420 * wisps, length=0.30 * r ** 0.9, lie=0.66, radius=0.0014, curl=7, tint=0.02, seed=seed + 7)
    del g
    return ob


def made_cotton():
    def build():
        n = kit.Nodes("cotton")
        n.set(n.shader, "Base Color", n.attr("col").outputs["Color"])
        n.set(n.shader, "Roughness", 1.0)
        n.set(n.shader, "Specular IOR Level", 0.0)
        n.set(n.shader, "Subsurface Weight", 0.8)
        n.set(n.shader, "Subsurface Radius", (1.0, 0.85, 0.8))
        n.set(n.shader, "Subsurface Scale", 0.12)
        n.set(n.shader, "Sheen Weight", 0.6)
        n.set(n.shader, "Emission Color", kit.rgba("#ffd9c8"))
        n.set(n.shader, "Emission Strength", 0.12)
        n.set(n.shader, "Normal", n.bump(n.noise(11, 5), 0.05))
        return n.mat

    return kit.made("cotton", build)


def smoke(start, drift, sizes, seed=1, colour="#fffaf4"):
    p = np.asarray(start, float)
    for i, r in enumerate(sizes):
        p = p + [0, 0, r * 0.4]
        cotton(p, r, colour, seed + i)
        p = p + np.asarray(drift) * r * 1.5


def sew(name, pts, colour, long=0.16, gap=0.12, radius=0.016, lift=0.02):
    """A running stitch along a line."""
    p = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    parts, at = [], 0.0
    get = lambda x: np.array([np.interp(x, s, p[:, k]) for k in range(3)])
    while at + long < s[-1]:
        a, m, b = get(at), get(at + long / 2), get(at + long)
        parts.append(tube(curve([a - [0, 0, 0.01], m + [0, 0, lift], b - [0, 0, 0.01]], 0.03), radius, 6))
        at += long + gap
    s_ = join(parts)
    thing(name, s_[0], s_[1], yarn(), col=lin(colour), uvw=s_[2])


# ---------------------------------------------------------------- the ways
def beside(points, offset):
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d))], 1)
    return p + n * offset, d


def ways():
    cross = np.array([-1.1, -0.8])
    for level, (name, track) in enumerate(TOWN["tracks"].items()):
        p = curve(track["points"][::4] + [track["points"][-1]], 0.05)
        on_land = (p[:, 0] < CANAL[0] - 0.02) | (p[:, 0] > CANAL[1] + 0.02) | (p[:, 1] > 0)
        if name == "ring":
            on_land[:] = True
        runs = np.split(np.arange(len(p)), np.where(np.diff(on_land.astype(int)) != 0)[0] + 1)
        for run in runs:
            if not on_land[run[0]] or len(run) < 4:
                continue
            r = p[run]
            shape = [(-0.49, 0.0), (-0.485, 0.028), (-0.45, 0.045), (-0.3, 0.05), (0, 0.052), (0.3, 0.05), (0.45, 0.045), (0.485, 0.028), (0.49, 0.0)]
            z = 0.006 * level
            # the ring crosses its own start, so it climbs a hair on the way
            climb = np.linspace(0, 0.012, len(r)) if name == "ring" else np.zeros(len(r))
            rows = []
            for k, (off, h) in enumerate(shape):
                e, _ = beside(r, off + 0)
                e = e + (beside(r, 1)[0] - r) * (0.02 * noise(e, 2.4, 50 + (k > 4)))[:, None] * (abs(off) > 0.4)
                e[:, 2] = h + z + climb
                rows.append(e)
            v = np.stack(rows, 1).reshape(-1, 3)
            q = grid(len(shape), len(r))
            c = lin(OAT) * (1 + 0.10 * noise(v, 5, 51) + 0.08 * noise(v, 17, 52))[:, None]
            thing(name + " bed", v, q, felt(), col=c)
            fuzz(name + " bed fuzz", v, q, c, per_area=600, length=0.05, lie=0.86, radius=0.0035, seed=60 + level)
            for side in (-0.425, 0.425):
                e, _ = beside(r, side)
                e[:, 2] = 0.05 + z + climb
                sew(name + " seam", e, "#d58f98", 0.12, 0.11, 0.013, 0.014)
            for side in (-0.3, 0.3):
                e, _ = beside(r, side)
                e[:, 2] = 0.125 + z + climb + 0.006 * noise(e, 3, 70 + side)
                s = tube(e, 0.047 * (1 + 0.10 * noise(e, 3.1, 71 + side)), 10)
                thing(name + " rail", s[0], s[1], clay(PLUM, 0.5))
            parts, cols = [], []
            at = np.arange(5, len(r) - 3, 9)
            _, d = beside(r, 0)
            for i in at:
                if np.abs(r[i, :2] - cross).max() < 0.62:
                    continue
                sv, sq = rbox((0.165, 0.78, 0.07), 0.034, 0.05)
                sv = kit.hand(sv, sq, lump=0.007, freq=5, thumbs=1, deep=0.012, wide=0.08)
                sv = turn(sv, math.degrees(math.atan2(d[i, 1], d[i, 0])) + rng.normal(0, 2.6)) + r[i] + [0, 0, 0.07 + z + climb[i]]
                parts.append((sv, sq))
                cols.append(np.broadcast_to(blend(lin(COCOA), lin("#d9ab93"), rng.random()), sv.shape))
            s = join(parts)
            thing(name + " sleepers", s[0], s[1], clay("attr", 0.6), col=np.concatenate(cols))
    # the diamond, where the two ways cross
    plate = Piece("diamond", (cross[0], cross[1], 0.062))
    plate.put(rbox((1.02, 1.02, 0.07), 0.034, 0.05), clay("#d99a86", 0.6), by_hand=dict(lump=0.008, thumbs=9, deep=0.014))
    # the plate, where the crate swings low over the rails
    (px, py, _), r = TOWN["crane"]["plate"]["at"], TOWN["crane"]["plate"]["radius"]
    a = np.linspace(0, 2 * math.pi, 60)
    for k in (0.98, 1.12):
        sew("plate ring", np.stack([px + np.cos(a) * r * k, py + np.sin(a) * r * k, np.full(60, 0.045)], 1), RED, 0.13, 0.09, 0.020, 0.025)


def quay():
    parts, cols = [], []
    tones = [lin(c) for c in ("#e9dccb", "#d8c3bd", "#cbb6c4", "#f0e2cd")]
    for x, way in ((CANAL[0] - 0.20, -1), (CANAL[1] + 0.20, 1)):
        y = TOWN["tray"]["y"][0] + 0.42
        while y < TOWN["tray"]["y"][1] - 0.3:
            r = rng.uniform(0.105, 0.145)
            y += r
            if not -1.45 < y < -0.15:
                v, q = ball((rng.uniform(0.12, 0.15), r, 0.065), 9)
                v = v + noise3(v, 5, float(rng.uniform(0, 50))) * 0.04 + [x + rng.normal(0, 0.012), y, 0.035]
                parts.append((v, q))
                cols.append(np.broadcast_to(tones[rng.integers(4)], v.shape))
            y += r + 0.012
    s = join(parts)
    thing("quay stones", s[0], s[1], clay("attr", 0.6), col=np.concatenate(cols))


# ---------------------------------------------------------------- houses
WAYS = {"+x": 0, "+y": 90, "-x": 180, "-y": -90}


def window(house, side, out, along, z, w=0.26, h=0.30, frame=CREAM, door=None, power=1.5):
    """A clay frame pressed on a wall, with a lit pane in it. `out` is how far the wall is from the middle."""
    f = WAYS[side]
    at = lambda o, a, up: turn(np.array([[o, a, up]]), f)[0]
    if door:
        house.put(rbox((0.07, w + 0.10, h + 0.08), 0.034, 0.04), clay(frame), at=at(out, along, z + h / 2), faces=f, by_hand=dict(lump=0.006, thumbs=2, deep=0.01), name="door frame")
        house.put(rbox((0.07, w, h), 0.034, 0.04), clay(door), at=at(out + 0.025, along, z + h / 2 - 0.01), faces=f, by_hand=dict(lump=0.006, thumbs=2, deep=0.012), name="door")
        house.put(ball(0.022, 6), clay(MUSTARD), at=at(out + 0.07, along + w * 0.28, z + h * 0.45), name="knob")
        return
    house.put(rbox((0.07, w + 0.09, h + 0.09), 0.034, 0.04), clay(frame), at=at(out, along, z + h / 2), faces=f, by_hand=dict(lump=0.006, thumbs=2, deep=0.008), name="frame")
    house.put(rbox((0.05, w, h), 0.024, 0.05), glow(LAMP, power), at=at(out + 0.018, along, z + h / 2), faces=f, name="pane")
    bar = lambda a, b: house.put(tube(np.array([at(out + 0.046, *a), at(out + 0.046, *b)]), 0.014, 7), clay(frame), name="bar")
    bar((along, z + 0.01), (along, z + h - 0.01))
    bar((along - w / 2 + 0.01, z + h * 0.52), (along + w / 2 - 0.01, z + h * 0.52))
    house.put(rbox((0.10, w + 0.15, 0.05), 0.024, 0.04), clay(frame), at=at(out + 0.03, along, z - 0.05), faces=f, name="sill")


def gable(house, size, eave, rise, wall, roof, ridge="y", over=0.13, light=None, tile=0.15):
    """Four lumpy walls and a roof of pressed clay drops."""
    lx, ly = size
    v, q = rbox((lx, ly, eave), 0.09, 0.05)
    v[:, 2] += eave / 2
    half, axis = (lx / 2, 0) if ridge == "y" else (ly / 2, 1)
    top = eave + rise * np.clip(1 - np.abs(v[:, axis]) / half, 0, 1)
    v[:, 2] *= 1 + (top / eave - 1) * smooth(0.55 * eave, eave, v[:, 2])
    house.put((v, q), clay(wall), by_hand=dict(lump=0.022, thumbs=14, deep=0.024, wide=0.16), name="walls")
    slope = math.degrees(math.atan2(rise, half))
    long = (ly if ridge == "y" else lx) + over * 2
    down = math.hypot(rise, half) + over
    face = 0 if ridge == "y" else 90
    a, b = lin(roof), lin(light or roof) if light else np.clip(lin(roof) * 1.25, 0, 1)
    for sign in (1, -1):
        parts, cols = [], []
        sv, sq = rbox((down, long, 0.09), 0.044, 0.06)
        parts.append((sv + [down / 2, 0, 0.01], sq))
        cols.append(np.broadcast_to(a * 0.8, sv.shape))
        rows = max(3, round(down / (tile * 1.15)))
        for r in range(rows):
            x = down - (r + 0.45) * down / rows
            n = max(3, round(long / (tile * 1.75)))
            for k in range(n + (r % 2)):
                y = (k + 0.5 - (r % 2) * 0.5) / n * long - long / 2
                y = np.clip(y, -long / 2 + tile * 0.55, long / 2 - tile * 0.55)
                tv, tq = ball((tile * 1.05, tile * rng.uniform(0.86, 0.98), 0.042), 8)
                tv = turn(tv, rng.normal(0, 5), -7 + rng.normal(0, 2)) + [x, y, 0.062 + rng.normal(0, 0.004)]
                parts.append((tv, tq))
                cols.append(np.broadcast_to(blend(a, b, rng.random()), tv.shape))
        s = join(parts)
        v = turn(s[0], 0, -slope)
        v = v * [sign, sign, 1]
        house.put((v, s[1]), clay("attr", 0.55), at=(0, 0, eave + rise + 0.02), faces=face, col=np.concatenate(cols), name="roof")
    e = long / 2 - 0.02
    ends = [(0, -e, 0), (0.01, 0, 0.012), (0, e, 0)]
    ends = turn(np.array(ends), face) + [0, 0, eave + rise + 0.085]
    house.string(ends, 0.062, clay(roof), lump=0.12, name="ridge")


def bakery():
    b = TOWN["buildings"][0]
    h = Piece("bakery", b["at"], b["faces"], (0.02, -0.03))
    gable(h, (1.02, 1.55), 0.80, 0.52, "#f3c39c", "#b8574f", "y", light="#d9796a")
    window(h, "+x", 0.51, 0.42, 0.24, 0.34, 0.34)
    window(h, "+x", 0.51, -0.48, 0.24, 0.30, 0.34)
    window(h, "+x", 0.51, -0.03, 0.0, 0.28, 0.50, door=PETROL)
    window(h, "-y", 0.775, 0.0, 0.26, 0.40, 0.34)
    window(h, "-y", 0.70, 0.0, 0.84, 0.17, 0.17)
    # a striped blind over the shop window
    parts, cols = [], []
    for k in range(7):
        v, q = rbox((0.30, 0.105, 0.035), 0.017, 0.03)
        parts.append((v + [0.13, (k - 3) * 0.10, 0], q))
        cols.append(np.broadcast_to(lin(CREAM if k % 2 else RED), v.shape))
    s = join(parts)
    h.put(s, clay("attr"), at=(0.50, 0.42, 0.72), lift=-28, col=np.concatenate(cols), name="blind")
    # a bread roll says what the house is
    v, q = ball((0.20, 0.34, 0.15), 16)
    v[:, 2] += 0.035 * np.cos(v[:, 1] * 38) * smooth(0, 0.1, v[:, 2])
    h.put((v, q), clay("#d99042", 0.45), at=(0.14, 0.30, 1.50), faces=8, lift=-32, name="bread")
    h.put(round_turned([(0, 0), (0.13, 0), (0.12, 0.45), (0.155, 0.46), (0.155, 0.56), (0, 0.56)], 0.03, 20), clay("#e8b08e"), at=(-0.22, -0.42, 1.0), by_hand=dict(lump=0.012, thumbs=3), name="chimney")
    top = h.out(np.array([[-0.22, -0.42, 1.68]]))[0]
    smoke(top - [0, 0, 0.06], (-0.25, 0.35, 0.62), (0.12, 0.18, 0.25), 11)


def station():
    b = TOWN["buildings"][1]
    h = Piece("station", b["at"], b["faces"], (0.0, 0.03))
    gable(h, (0.66, 0.92), 0.56, 0.36, "#cfe0c6", "#5b7fa6", "y", over=0.10, light="#7fa2c2", tile=0.12)
    for side, out, spots in (("+x", 0.33, ((-0.24, 0), (0.24, 0))), ("-x", 0.33, ((-0.24, 0), (0.22, 0)))):
        for along, _ in spots:
            window(h, side, out, along, 0.17, 0.18, 0.22)
        window(h, side, out, 0.0, 0.0, 0.18, 0.36, door=RED)
    window(h, "-y", 0.46, 0, 0.18, 0.22, 0.22)
    window(h, "+y", 0.46, 0, 0.18, 0.22, 0.22)
    clock = round_turned([(0, 0), (0.13, 0), (0.13, 0.05), (0, 0.05)], 0.02, 24)
    for side, x in ((1, 0.37), (-1, -0.37)):
        h.put(clock, clay(CREAM), at=(x - side * 0.10, 0, 0.72), lift=-90 * side, name="clock")


def boat_house():
    b = TOWN["buildings"][2]
    h = Piece("boat house", b["at"], b["faces"], (-0.02, 0.02))
    v, q = rbox((0.74, 0.92, 0.80), 0.10, 0.045)
    v[:, 2] += 0.40
    v[:, 2] *= 1 + smooth(0.40, 0.80, v[:, 2]) * (0.22 * np.cos(np.clip(np.abs(v[:, 1]) / 0.46, 0, 1) * math.pi / 2) - 0.12)
    h.put((v, q), clay("#f2dfb4"), by_hand=dict(lump=0.018, thumbs=10, deep=0.022), name="walls")
    parts, cols = [], []
    for k in range(9):
        a = math.pi * (k + 0.5) / 9
        c = np.array([[-0.45, -math.cos(a) * 0.53, 0.56 + math.sin(a) * 0.45], [0, -math.cos(a) * 0.535, 0.565 + math.sin(a) * 0.45], [0.45, -math.cos(a) * 0.53, 0.56 + math.sin(a) * 0.45]])
        t = tube(curve(c, 0.06), 0.097, 12)
        parts.append(t[:2])
        cols.append(np.broadcast_to(lin("#e98f86" if k % 2 else "#f7e3d0"), t[0].shape))
    s = join(parts)
    h.put(s, clay("attr", 0.55), col=np.concatenate(cols), by_hand=dict(lump=0.012, thumbs=5), name="roof")
    window(h, "+x", 0.37, 0, 0.0, 0.42, 0.50, door=PETROL)
    window(h, "-x", 0.37, 0, 0.26, 0.24, 0.24)
    window(h, "+y", 0.46, 0, 0.24, 0.24, 0.24)
    window(h, "-y", 0.46, 0, 0.24, 0.24, 0.24)


def harbour_light():
    b = TOWN["buildings"][3]
    h = Piece("harbour light", b["at"], 0, (0.03, 0.02))
    v, q = round_turned([(0, 0), (0.30, 0), (0.30, 0.10), (0.225, 0.13), (0.165, 0.80), (0.24, 0.82), (0.24, 0.89), (0, 0.89)], 0.035, 40, 0.03)
    c = np.where((((v[:, 2] - 0.13) / 0.168).astype(int) % 2 == 1)[:, None] & (v[:, 2:3] < 0.80) & (v[:, 2:3] > 0.13), lin(RED), lin(CREAM))
    h.put((v, q), clay("attr", 0.5), by_hand=dict(lump=0.014, thumbs=7, deep=0.018, wide=0.12), col=c, name="tower")
    h.put(round_turned([(0, 0), (0.125, 0), (0.125, 0.22), (0, 0.22)], 0.05, 24), glow("#ffd98a", 7), at=(0, 0, 0.88), name="lamp")
    for k in range(5):
        a = k * 2 * math.pi / 5
        h.string([(math.cos(a) * 0.145, math.sin(a) * 0.145, 0.88), (math.cos(a) * 0.145, math.sin(a) * 0.145, 1.12)], 0.016, clay(CREAM), soft=False, sides=6)
    h.put(round_turned([(0, 0), (0.215, 0), (0.12, 0.13), (0.03, 0.22), (0, 0.22)], 0.05, 32), clay(PETROL), at=(0, 0, 1.09), by_hand=dict(lump=0.01, thumbs=3, deep=0.012, wide=0.1), name="cap")
    h.put(ball(0.05, 8), clay(MUSTARD), at=(0, 0, 1.33))


def beach_hotel():
    b = TOWN["buildings"][4]
    h = Piece("beach hotel", b["at"], b["faces"], (0.02, 0.0))
    v, q = rbox((1.0, 1.12, 0.80), 0.16, 0.05)
    h.put((v + [0, 0, 0.40], q), clay("#f6dc93"), by_hand=dict(lump=0.024, thumbs=16, deep=0.025), name="walls")
    v, q = rbox((1.22, 1.34, 0.36), 0.17, 0.05)
    v[:, :2] *= (1 - 0.30 * smooth(0.0, 0.18, v[:, 2]))[:, None]
    h.put((v + [0, 0, 0.98], q), clay("#5b9f95"), by_hand=dict(lump=0.03, thumbs=16, deep=0.032, wide=0.18), name="roof")
    for side in ("+x", "-x", "+y", "-y"):
        out = 0.5 if side[1] == "x" else 0.56
        for k in (-0.31, 0.31):
            window(h, side, out, k, 0.44, 0.22, 0.24)
            window(h, side, out, k, 0.10, 0.22, 0.22)
        window(h, side, out, 0.0, 0.0, 0.22, 0.42, door=RED if side in ("+y", "-x") else "#e58e86")
    # a flag of cloth on the roof
    h.string([(0.0, 0.1, 1.1), (0.0, 0.1, 1.55)], 0.022, clay(CREAM), soft=False)
    u, w = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 1, 7))
    f = np.stack([0.03 + u * 0.36, 0.1 + 0.05 * np.sin(u * 6), 1.36 + (w - 0.0) * 0.18 * (1 - u * 0.6) - u * 0.02], -1).reshape(-1, 3)
    h.put((f, grid(14, 7), np.stack([u, w, u], -1).reshape(-1, 3)), cloth(80), col=lin(RED), name="flag")


# ---------------------------------------------------------------- moving parts
def button(piece, at, r, colour, side, holes=True):
    """A sewing button for a wheel."""
    s = round_turned([(0, 0), (r * 0.62, 0), (r * 0.70, 0.022), (r, 0.03), (r, 0.0), (r * 0.98, -0.045), (0, -0.045)][::-1], 0.012, 28, 0.03)
    piece.put(s, clay(colour, 0.32, 0.0), at=at, roll=-90 * side, name="button")
    if holes:
        for a, b in ((0.7, 2.4), (3.9, 5.5)):
            p = [(at[0] + math.cos(k) * r * 0.30, at[1] + side * (0.012 if i != 1 else 0.02), at[2] + math.sin(k) * r * 0.30) for i, k in enumerate((a, (a + b) / 2, b))]
            piece.string(p, r * 0.085, yarn(), col=lin(CREAM), sides=6)


def lit(colour):
    """Clay with a little light of its own, for the riders in the lit windows."""

    def build():
        n = kit.Nodes("lit " + colour)
        n.set(n.shader, "Base Color", kit.rgba(colour))
        n.set(n.shader, "Roughness", 0.6)
        n.set(n.shader, "Emission Color", kit.rgba(colour))
        n.set(n.shader, "Emission Strength", 0.16)
        return n.mat

    return kit.made(("lit", colour), build)


def tram(moment):
    m = moment["tram"]
    t = Piece("tram", (m["at"][0], m["at"][1], 0.17), m["faces"])
    t.put(rbox((1.98, 0.96, 0.46), 0.20, 0.045), clay(RED, 0.42), at=(0, 0, 0.38), by_hand=dict(lump=0.014, thumbs=14, deep=0.016), name="body")
    t.put(rbox((1.88, 0.88, 0.52), 0.20, 0.045), clay(CREAM, 0.5), at=(0, 0, 0.66), by_hand=dict(lump=0.010, thumbs=6, deep=0.012), name="cabin")
    t.put(rbox((2.0, 0.98, 0.21), 0.10, 0.045), clay(RED, 0.42), at=(0, 0, 0.93), by_hand=dict(lump=0.014, thumbs=14, deep=0.018), name="roof")
    t.put(rbox((1.05, 0.46, 0.15), 0.07, 0.045), clay(CREAM, 0.5), at=(0, 0, 1.045), by_hand=dict(lump=0.012, thumbs=6, deep=0.012), name="top")
    skins, hair = ("#f7c39c", "#c98660", "#f0ad88", "#a2694b"), (PETROL, "#6f4336", "#4d8a68", "#5a3f5c")
    for side in (1, -1):
        for k in range(4):
            x = -0.66 + k * 0.44
            t.put(rbox((0.32, 0.04, 0.27), 0.019, 0.04), glow(LAMP, 1.5), at=(x, side * 0.437, 0.68), name="pane")
            if (k + (side > 0)) % 4 != 3:
                y, turned = side * 0.475, rng.uniform(-0.02, 0.02)
                t.put(ball((0.102, 0.088, 0.106), 12), lit(skins[(k + side) % 4]), at=(x + turned, y, 0.655), name="passenger")
                t.put(ball((0.108, 0.088, 0.058), 12), lit(hair[(k * 2 + side) % 4]), at=(x + turned, y - side * 0.030, 0.752), name="hair")
                for eye in (-0.034, 0.034):
                    t.put(ball(0.0165, 6), clay("#3a2a35"), at=(x + turned + eye, y + side * 0.082, 0.662), name="eye")
        t.string([(-0.93, side * 0.482, 0.42), (0, side * 0.492, 0.42), (0.93, side * 0.482, 0.42)], 0.024, clay(CREAM, 0.5), name="trim")
        for x in (-0.58, 0.58):
            button(t, (x, side * 0.485, 0.03), 0.20, CREAM, side)
    for front in (1, -1):
        t.put(rbox((0.04, 0.54, 0.27), 0.019, 0.04), glow(LAMP, 1.5), at=(front * 0.94, 0, 0.68), name="pane")
        t.put(ball((0.06, 0.09, 0.09), 9), glow("#ffe2a0", 6), at=(front * 0.985, 0, 0.38), name="lamp")


def flour(moment):
    m = moment["flour"]
    f = Piece("flour", (m["at"][0], m["at"][1], 0.17), m["faces"])
    f.put(rbox((1.48, 0.86, 0.34), 0.12, 0.045), clay(MUSTARD, 0.45), at=(0, 0, 0.29), by_hand=dict(lump=0.014, thumbs=12, deep=0.018), name="body")
    ring = [(-0.62, -0.34), (0.62, -0.34), (0.74, 0), (0.62, 0.34), (-0.62, 0.34), (-0.74, 0)]
    f.string([(x, y, 0.45) for x, y in ring] + [(ring[0][0], ring[0][1], 0.45)], 0.062, clay("#f6c65a", 0.45), lump=0.10, name="rim")
    for side in (1, -1):
        for x in (-0.45, 0.45):
            button(f, (x, side * 0.455, 0.01), 0.185, "#c8573f", side)
    f.put(ball((0.05, 0.08, 0.08), 9), glow("#ffe2a0", 5), at=(0.76, 0, 0.30), name="lamp")
    if m.get("empty") or moment["mill"]["sack"] < 1:
        return
    prof = [(0, 0), (0.30, 0.0), (0.40, 0.08), (0.42, 0.24), (0.36, 0.40), (0.22, 0.52), (0.105, 0.585), (0.10, 0.62), (0.17, 0.72), (0.19, 0.78), (0.10, 0.775), (0, 0.70)]
    v, q = round_turned(prof, 0.06, 90, 0.03)
    way = np.arctan2(v[:, 1], v[:, 0])
    fold = 0.10 * np.sin(way * 9 + 2.0 * np.sin(way * 2)) * smooth(0.30, 0.58, v[:, 2]) + 0.10 * noise(v, 3.2, 9)
    v[:, :2] *= (1 + fold)[:, None]
    v[:, 0] *= 1.28
    uvw = np.stack([way * 0.4, v[:, 2], v[:, 0]], 1)
    f.put((v, q, uvw), cloth(230), at=(-0.05, 0, 0.36), lift=4, col=lin("#fffaf0"), name="sack")
    a = np.linspace(0, 2 * math.pi, 24, endpoint=False)
    for dz in (0.0, 0.035):
        f.string(np.stack([-0.09 + np.cos(a) * 0.140, np.sin(a) * 0.112, np.full(24, 0.945 + dz)], 1), 0.024, yarn(), col=lin(RED), closed=True, soft=False, name="tie")
    # an ear of wheat, sewn on both broad sides
    for side in (1, -1):
        out = lambda z: 0.425 * np.interp(z, [0.4, 0.6, 0.72, 0.84], [0.95, 1.0, 0.93, 0.72])
        for k in range(4):
            z = 0.50 + k * 0.075
            for way_ in (1, -1):
                f.put(ball((0.026, 0.014, 0.052), 7), yarn(), at=(-0.05 + way_ * 0.042, side * out(z), z), lift=-28 * way_, col=lin("#e0982f"), name="wheat")
        f.string([(-0.05, side * out(z_), z_) for z_ in (0.42, 0.55, 0.68, 0.80)], 0.012, yarn(), col=lin("#e0982f"), sides=6, name="stalk")


def crate(at, faces=0.0):
    c = Piece("crate", at, faces)
    c.put(rbox((0.54, 0.54, 0.46), 0.06, 0.045), clay("#c98b5b", 0.6), at=(0, 0, 0.24), by_hand=dict(lump=0.010, thumbs=6, deep=0.014), name="box")
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        c.put(rbox((0.10, 0.10, 0.50), 0.03, 0.04), clay("#a96a42", 0.6), at=(x * 0.25, y * 0.25, 0.25))
    for z in (0.05, 0.46):
        for a in range(4):
            v, q = rbox((0.56, 0.09, 0.09), 0.03, 0.04)
            c.put((v + [0, 0.255, 0], q), clay("#a96a42", 0.6), at=(0, 0, z), faces=a * 90)
    c.string([(0, -0.31, 0.02), (0, -0.30, 0.50), (0, 0, 0.535), (0, 0.30, 0.50), (0, 0.31, 0.02)], 0.022, yarn(), col=lin(RED))
    c.string([(-0.31, 0, 0.02), (-0.30, 0, 0.50), (0, 0, 0.54), (0.30, 0, 0.50), (0.31, 0, 0.02)], 0.022, yarn(), col=lin(RED))


def boat(moment):
    m = moment["boat"]
    b = Piece("boat", m["at"], m["faces"])
    n, k = 40, 22
    x = -0.88 + 1.78 * np.linspace(0, 1, n) ** 0.85
    wide = 0.47 * np.clip(1 - np.clip((x + 0.05) / 0.97, 0, 1) ** 2.3, 0, 1) ** 0.75 * np.clip(1 - np.clip((-x - 0.45) / 0.55, 0, 1) ** 3 * 0.35, 0, 1)
    sheer = 0.44 + 0.16 * np.clip(x, 0, 1) ** 1.6 + 0.05 * np.clip(-x, 0, 1) ** 2
    rows = []
    for i in range(n):
        a = np.linspace(0, math.pi, k)
        y = -np.cos(a)
        y = np.sign(y) * np.abs(y) ** 0.55 * max(wide[i], 0.02)
        z = sheer[i] - np.sin(a) ** 0.7 * (sheer[i] + 0.10)
        rows.append(np.stack([np.full(k, x[i]), y, z], 1))
    v = np.concatenate(rows)
    q = grid(k, n)[:, ::-1]
    back = v[:k].copy()
    v = np.vstack([v, back * [1, 0.02, 1] + [0, 0, 0]])
    q = np.vstack([q, np.stack([np.arange(k - 1), np.arange(1, k), n * k + np.arange(1, k), n * k + np.arange(k - 1)], 1)])
    bow = v[(n - 1) * k : n * k] * [1, 0, 1] + [0.035, 0, 0]
    at = (n - 1) * k + np.arange(k)
    q = np.vstack([q, np.stack([at[:-1], (n + 1) * k + np.arange(k - 1), (n + 1) * k + np.arange(1, k), at[1:]], 1)])
    v = np.vstack([v, bow])
    b.put((v, q), clay(PETROL, 0.42), by_hand=dict(lump=0.010, thumbs=12, deep=0.014), name="hull")
    deck = np.concatenate([np.stack([np.full(9, x[i]), np.linspace(-1, 1, 9) * wide[i] * 0.97, np.full(9, 0.36)], 1) for i in range(n)])
    b.put((deck, grid(9, n)), clay("#e6bf95"), name="deck")
    rim = [(x[i], wide[i], sheer[i]) for i in range(0, n, 3)] + [(0.93, 0, sheer[-1] + 0.02)] + [(x[i], -wide[i], sheer[i]) for i in range(n - 1, -1, -3)]
    b.string(rim, 0.055, clay(CREAM, 0.5), lump=0.10, name="rim")
    b.string([(-0.88, wide[0], sheer[0]), (-0.90, 0, sheer[0] + 0.01), (-0.88, -wide[0], sheer[0])], 0.055, clay(CREAM, 0.5), name="rim")
    b.put(rbox((0.50, 0.52, 0.40), 0.10, 0.045), clay(CREAM), at=(0.20, 0, 0.56), by_hand=dict(lump=0.012, thumbs=5, deep=0.014), name="cabin")
    b.put(rbox((0.62, 0.64, 0.13), 0.06, 0.045), clay(MUSTARD), at=(0.20, 0, 0.80), by_hand=dict(lump=0.012, thumbs=6, deep=0.014), name="cabin roof")
    for side in ("+x", "+y", "-y"):
        f = WAYS[side]
        o = turn(np.array([[0.255, 0, 0]]), f)[0]
        b.put(rbox((0.05, 0.27, 0.19), 0.024, 0.04), glow(LAMP, 1.5), at=(0.20 + o[0], o[1], 0.61), faces=f, name="pane")
    b.put(round_turned([(0, 0), (0.105, 0), (0.095, 0.24), (0.125, 0.245), (0.125, 0.31), (0, 0.31)], 0.025, 24), clay(RED, 0.45), at=(0.16, 0, 0.84), by_hand=dict(lump=0.008, thumbs=2, deep=0.01), name="funnel")
    for side in (1, -1):
        a = np.linspace(0, 2 * math.pi, 22, endpoint=False)
        ring = np.stack([0.58 + np.cos(a) * 0.09, np.full(22, side * 0.385), 0.32 + np.sin(a) * 0.09], 1)
        b.string(ring, 0.03, yarn(), col=lin(FOAM), closed=True, soft=False, name="ring")
    top = b.out(np.array([[0.14, 0, 1.24]]))[0]
    smoke(top - [0, 0, 0.05], (-1.15, -0.65, 0.05), (0.085, 0.115, 0.15), 31)
    # a string of combed wool for the wave around it
    line = [(x[i], wide[i] + 0.075, 0.035) for i in range(1, n, 4)] + [(1.03, 0, 0.045)] + [(x[i], -wide[i] - 0.075, 0.035) for i in range(n - 1, 0, -4)]
    p = curve(line, 0.05)
    s_ = tube(p, 0.065 * (1 + 0.9 * noise(p, 2.6, 14)), 10)
    w = b.out(s_[0])
    thing("wave", w, s_[1], made_cotton(), col=lin(FOAM))
    fuzz("wave fuzz", w, s_[1], lin(FOAM), per_area=5200, length=0.09, lie=0.72, radius=0.0024, curl=4, tint=0.02, seed=9)
    crate_at = moment["crane"].get("crate")
    if crate_at:
        crate(crate_at, m["faces"] if abs(crate_at[0] - m["at"][0]) < 0.1 else 0)


def bridge(moment):
    d, h = TOWN["bridge"]["deck"], TOWN["bridge"]["hinge"]
    b = Piece("bridge", (h[0], h[1], 0))
    for side in (1, -1):
        b.put(round_turned([(0, -0.3), (0.17, -0.3), (0.17, 0.10), (0.115, 0.16), (0.10, 1.50), (0.15, 1.56), (0.15, 1.66), (0, 1.68)], 0.04, 24), clay(PLUM, 0.5), at=(0, side * 0.69, 0), by_hand=dict(lump=0.012, thumbs=9, deep=0.014, wide=0.12), name="post")
        b.put(ball(0.115, 12), clay(MUSTARD, 0.45), at=(0, side * 0.69, 1.76), name="knob")
    b.put(rbox((0.20, 1.44, 0.20), 0.09, 0.045), clay(PLUM, 0.5), at=(0, 0, 1.60), by_hand=dict(lump=0.014, thumbs=8, deep=0.016, wide=0.12), name="beam")
    wide = d["y"][1] - d["y"][0]
    pose = moment["bridge"]
    leaf = []
    for k in range(7):
        v, q = rbox((0.205, wide - 0.02, 0.09), 0.035, 0.045)
        v = kit.hand(v, q, lump=0.006, freq=3, thumbs=3, deep=0.012, wide=0.10)
        leaf.append((turn(v, rng.normal(0, 0.9)) + [0.115 + k * 0.212, 0, 0.0], q))
    s = join(leaf)
    cols = np.concatenate([np.broadcast_to(lin("#f0a58c" if k % 2 else "#f7d9bf"), leaf[k][0].shape) for k in range(7)])
    b.put((turn(s[0], 0, pose), s[1]), clay("attr", 0.55), col=cols, name="leaf")
    for side in (1, -1):
        edge = turn(np.array([[0.02, side * wide / 2, -0.03], [0.75, side * wide / 2, -0.035], [1.50, side * wide / 2, -0.03]]), 0, pose)
        b.string(edge, 0.062, clay("#e0523f", 0.5), lump=0.08, name="leaf edge")
        rail = turn(np.array([[0.0, side * 0.3, 0.115], [0.75, side * 0.3, 0.115], [1.5, side * 0.3, 0.115]]), 0, pose)
        b.string(rail, 0.045, clay(PLUM, 0.5), name="rail")
        far = turn(np.array([[1.42, side * (wide / 2), 0.03]]), 0, pose)[0]
        mid = (far + [0, side * 0.69, 1.60]) / 2 - [0, 0, 0.05 if pose < 5 else 0.12]
        b.string([(0.04, side * 0.69, 1.60), mid, far], 0.017, yarn(40), col=lin(CREAM), sides=7, name="rope")


def crane(moment):
    c = TOWN["crane"]
    m = moment["crane"]
    p = Piece("crane", c["at"], m["faces"])
    p.put(round_turned([(0, 0), (0.46, 0), (0.45, 0.30), (0.38, 0.42), (0.36, 0.72), (0.24, 0.84), (0, 0.84)], 0.09, 40), clay(FOREST, 0.5), by_hand=dict(lump=0.022, thumbs=14, deep=0.026), name="foot")
    p.put(round_turned([(0, 0.7), (0.20, 0.7), (0.155, 1.6), (0.14, 2.42), (0.20, 2.46), (0.20, 2.60), (0, 2.62)], 0.05, 28), clay(FOREST, 0.5), by_hand=dict(lump=0.016, thumbs=12, deep=0.016, wide=0.12), name="mast")
    tip = 2.82
    jib = curve([(-0.62, 0, 2.38), (0.4, 0, 2.42), (1.6, 0, 2.43), (tip, 0, 2.40)], 0.06)
    p.put(tube(jib, 0.115 - 0.045 * np.clip(jib[:, 0] / tip, 0, 1), 16)[:2], clay("#6aa680", 0.5), by_hand=dict(lump=0.010, thumbs=10, deep=0.014, wide=0.11), name="jib")
    # striped tip, so its end is easy to see
    for k in range(3):
        a = np.linspace(0, 2 * math.pi, 18, endpoint=False)
        x = tip - 0.14 - k * 0.22
        p.string(np.stack([np.full(18, x), np.cos(a) * 0.075, 2.402 + np.sin(a) * 0.075], 1), 0.034, clay(CREAM), closed=True, soft=False)
    p.put(ball((0.24, 0.23, 0.22), 18), clay(RED, 0.5), at=(-0.62, 0, 2.30), by_hand=dict(lump=0.02, thumbs=5, deep=0.022), name="weight")
    p.put(ball(0.12, 12), clay(MUSTARD), at=(0, 0, 2.86), name="top")
    p.put(round_turned([(0, 2.5), (0.075, 2.5), (0.05, 2.86), (0, 2.86)], 0.02, 14), clay(FOREST), name="pin")
    for x in (tip - 0.06, -0.62):
        p.string([(0, 0, 2.84), (x / 2, 0, 2.60), (x, 0, 2.47)], 0.014, yarn(40), col=lin(CREAM), sides=6, name="stay")
    for side in (1, -1):
        button(p, (tip - 0.04, side * 0.075, 2.40), 0.10, MUSTARD, side)
    # turns of thread around the mast
    a = np.linspace(0, 2 * math.pi * 7, 150)
    p.string(np.stack([np.cos(a) * 0.19, np.sin(a) * 0.19, 1.10 + a * 0.0052], 1), 0.018, yarn(), col=lin(CREAM), soft=False, sides=7, name="coil")
    window(p, "+x", 0.375, 0, 0.42, 0.24, 0.20, CREAM)
    crate_at = m.get("crate")
    held = crate_at and abs(crate_at[0] - moment["boat"]["at"][0]) > 0.1 or crate_at and crate_at[2] > 0.01
    low = (crate_at[2] + 0.62) if held else 1.55
    x = np.hypot(crate_at[0] - c["at"][0], crate_at[1] - c["at"][1]) if held else tip - 0.05
    p.string([(tip - 0.05, 0, 2.36), (x, 0, low + 0.12)], 0.016, yarn(40), col=lin(CREAM), soft=False, sides=7, name="rope")
    hook = [(x, 0, low + 0.14), (x, 0, low), (x + 0.10, 0, low - 0.09), (x + 0.02, 0, low - 0.19), (x - 0.10, 0, low - 0.13)]
    p.string(hook, 0.042, clay(RED, 0.45), name="hook")
    if held:
        crate(crate_at)


def mill(moment):
    m = TOWN["mill"]
    p = Piece("mill", m["at"], m["faces"], (0.01, 0.02))
    v, q = round_turned([(0, 0), (0.80, 0), (0.77, 0.16), (0.66, 0.24), (0.50, 2.12), (0.50, 2.34), (0, 2.36)], 0.09, 56)
    p.put((v, q), clay("#f8e6d6"), by_hand=dict(lump=0.03, thumbs=34, deep=0.03, wide=0.19), name="tower")
    for z, r in ((0.23, 0.70), (2.10, 0.525)):
        a = np.linspace(0, 2 * math.pi, 50, endpoint=False)
        p.string(np.stack([np.cos(a) * r, np.sin(a) * r, np.full(50, z)], 1), 0.06, clay("#e08c7e"), closed=True, soft=False, lump=0.12, name="belt")
    # stones pressed into the wall
    parts = []
    for k in range(26):
        a, z = rng.uniform(0, 2 * math.pi), rng.uniform(0.4, 1.9)
        r = 0.66 - (z - 0.24) * 0.085
        v, q = ball((0.035, rng.uniform(0.06, 0.10), rng.uniform(0.045, 0.06)), 7)
        parts.append((turn(v, math.degrees(a)) + [math.cos(a) * r, math.sin(a) * r, z], q))
    p.put(join(parts), clay("#dcb8a6"), name="stones")
    # a knitted hat for a cap
    r0, top = 0.60, 0.72

    def hat(u, v, w):
        a = u * 2 * math.pi
        k = np.clip(v, 0, 1.0)
        r = r0 * np.cos(k * math.pi / 2 * 0.96) ** 0.72 + 0.02
        z = 2.24 + top * np.sin(k * math.pi / 2)
        return p.out(np.stack([np.cos(a) * (r + w), np.sin(a) * (r + w), z + w * 0.5], 1))

    rose, pale = lin("#d9606a"), lin("#f6d3c4")
    knit("hat", hat, 17, 7, lambda row, v: pale if row in (2, 5) else rose, 1 / 17, 1 / 8.6, 0.058)
    v, q = ball((r0 * 0.94, r0 * 0.94, top * 0.92), 18)
    p.put((v, q), felt(), at=(0, 0, 2.24), col=rose * 0.5, name="hat lining")
    a = np.linspace(0, 2 * math.pi, 60, endpoint=False)
    for dz in (0, 0.085):
        p.string(np.stack([np.cos(a) * (r0 + 0.035), np.sin(a) * (r0 + 0.035), np.full(60, 2.20 + dz)], 1), 0.055, yarn(16), col=pale, closed=True, soft=False, name="hat edge")
    pompom(p.out(np.array([[0, 0, 3.08]]))[0], 0.23, "#fff3e4", 2600, 0.010, 77)
    window(p, "+x", 0.60, 0.0, 0.02, 0.32, 0.56, door=PETROL)
    window(p, "+x", 0.555, 0.0, 1.10, 0.24, 0.28)
    window(p, "-y", 0.57, 0.10, 0.95, 0.24, 0.28)
    window(p, "+y", 0.57, 0.10, 0.95, 0.24, 0.28)
    # sails of cloth, sewn on sticks
    hub = Piece("sails", m["hub"], m["faces"])
    turned = moment["mill"]["turned"] % 360
    hub.put(round_turned([(0, -0.35), (0.09, -0.35), (0.09, 0.02), (0.15, 0.03), (0.15, 0.11), (0, 0.13)], 0.025, 24), clay(MUSTARD), lift=-90, name="hub")
    for k in range(4):
        roll = turned + k * 90
        stick = tube(curve([(0.03, 0.02, 0), (0.03, 0.7, 0.01), (0.03, 1.36, 0)], 0.06), 0.040, 9)
        hub.put(stick[:2], clay(COCOA, 0.6), roll=roll, name="stick")
        u, w = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 12))
        sag = 0.05 * np.sin(u * math.pi) * np.sin(w * math.pi)
        s = np.stack([0.02 - sag, 0.24 + u * 1.08, w * 0.40 + 0.02], -1).reshape(-1, 3)
        stripe = blend(lin("#fbf1e2"), lin("#ea9a8e"), ((u * 5).astype(int) % 2 == 1).ravel().astype(float))
        hub.put((s, grid(26, 12), np.stack([u * 1.08, w * 0.4, u], -1).reshape(-1, 3)), cloth(130), roll=roll, col=stripe, name="sail")
        edge = [(0.02, 0.24, 0.02), (0.02, 0.24, 0.42), (0.02, 1.32, 0.42), (0.02, 1.32, 0.02)]
        for a_, b_ in zip(edge, edge[1:]):
            line = np.linspace(a_, b_, 24)
            pts = np.vstack([line])
            hub.put(tube(pts, 0.024, 7), yarn(), roll=roll, col=lin(CREAM), name="hem")


def signal(moment):
    s = TOWN["signal"]
    p = Piece("signal", s["at"], s["faces"])
    p.put(round_turned([(0, 0), (0.27, 0), (0.25, 0.13), (0.11, 0.20), (0, 0.20)], 0.05, 28), clay(PLUM, 0.5), by_hand=dict(lump=0.012, thumbs=5, deep=0.014), name="foot")
    # two rolls of clay twisted together
    a = np.linspace(0, 2 * math.pi * 5, 130)
    z = 0.12 + np.linspace(0, 1, 130) * 1.98
    for k, colour in ((0, CREAM), (math.pi, "#e58e86")):
        p.string(np.stack([np.cos(a + k) * 0.052, np.sin(a + k) * 0.052, z], 1), 0.062, clay(colour, 0.5), soft=False, sides=12, name="post")
    p.put(ball(0.13, 14), clay(MUSTARD, 0.45), at=(0, 0, 2.20), name="knob")
    arm = Piece("signal arm", (s["at"][0] + 0.10 * math.sin(math.radians(s["faces"])), s["at"][1] - 0.10 * math.cos(math.radians(s["faces"])), 1.88), s["faces"])
    lift = moment["signal"]
    v, q = rbox((1.10, 0.10, 0.32), 0.05, 0.035)
    v[:, 2] *= 0.82 + 0.30 * smooth(-0.4, 0.55, v[:, 0])
    c = np.where((np.abs(v[:, 0:1] - 0.24) < 0.085), lin(CREAM), lin(RED))
    arm.put((v + [0.55, 0, 0], q), clay("attr", 0.42), lift=lift, by_hand=dict(lump=0.008, thumbs=7, deep=0.012, wide=0.12), col=c, name="arm")
    button(arm, (0, -0.06, 0), 0.13, CREAM, -1)


def key():
    k = TOWN["key"]
    p = Piece("key", k["at"], k["faces"])
    p.string([(-0.25, 0, 0), (0.1, 0, 0), (0.42, 0, 0)], 0.115, clay("#e8604f", 0.45), sides=16, name="shaft")
    p.put(ball((0.19, 0.17, 0.15), 14), clay("#e8604f", 0.45), at=(0.45, 0, 0), name="middle")
    for side in (1, -1):
        a = np.linspace(0, 2 * math.pi, 46, endpoint=False)
        ring = np.stack([0.56 + np.cos(a) * 0.27, side * (0.41 + np.sin(a) * 0.235 * 1.0), 0 * a], 1)
        v = tube(ring, 0.118, 16, closed=True)
        p.put(v[:2], clay("#e8604f", 0.45), by_hand=dict(lump=0.014, thumbs=8, deep=0.018, wide=0.12), name="wing")
    a = np.linspace(0, 2 * math.pi * 3, 60)
    p.string(np.stack([0.02 + a * 0.004, np.cos(a) * 0.125, np.sin(a) * 0.125], 1), 0.020, yarn(), col=lin(CREAM), soft=False, sides=7, name="wrap")


# ---------------------------------------------------------------- small things
def small_things():
    trees = [
        ((-6.0, -2.55), 0.36, "#ea9aa0", "#f9cac2"), ((-5.35, -3.0), 0.25, "#9cbf8c", "#cfe0ac"),
        ((-2.95, 0.42), 0.27, "#9cbf8c", "#cfe0ac"), ((-3.35, 0.30), 0.19, "#ea9aa0", "#f9cac2"), ((-2.35, -1.75), 0.20, "#c4a6dc", "#e5d0ef"),
        ((-3.4, 3.05), 0.30, "#97bd9e", "#c6dfba"), ((-0.35, 3.0), 0.24, "#ea9aa0", "#f9cac2"),
        ((3.05, 1.55), 0.30, "#9cbf8c", "#cfe0ac"), ((3.0, 0.75), 0.22, "#f4b98e", "#fcdcb6"), ((2.75, -2.55), 0.24, "#9cbf8c", "#cfe0ac"), ((4.75, 3.0), 0.2, "#c4a6dc", "#e5d0ef"),
    ]
    for i, ((x, y), r, colour, light) in enumerate(trees):
        t = Piece("tree", (x, y, 0))
        t.string([(0, 0, -0.02), (0.02, 0.01, r * 0.9)], 0.05 + r * 0.05, clay(COCOA), soft=False)
        pompom((x + 0.02, y, r * 1.35), r, colour, int(2200 + 5200 * r), 0.0095, 100 + i, light)
    # french knots for flowers
    g = np.random.default_rng(4)
    p = np.stack([g.uniform(-6.3, 5.0, 900), g.uniform(-3.3, 3.2, 900), np.zeros(900)], 1)
    far = ~near_track(p, 0.62) & (np.abs(p[:, 0] - 1.3) > 1.15)
    for b in TOWN["buildings"]:
        far &= np.hypot(p[:, 0] - b["at"][0], p[:, 1] - b["at"][1]) > 0.95
    far &= np.hypot(p[:, 0] + 5.75, p[:, 1] - 2.2) > 1.0
    far &= noise(p, 0.9, 12) > 0.02
    p = p[far][:210]
    parts, cols = [], []
    tones = [lin(c) for c in ("#f8e7d0", "#e9707a", "#f3c25e", "#f3b7b4")]
    for x in p:
        r = g.uniform(0.028, 0.05)
        a = np.linspace(0, 2 * math.pi * 2.2, 22)
        s = tube(np.stack([np.cos(a) * r * 0.75, np.sin(a) * r * 0.75, 0.03 + a * 0.0032], 1) + x, r * 0.62, 6)
        parts.append(s)
        cols.append(np.broadcast_to(tones[g.integers(4)], s[0].shape))
    s = join(parts)
    thing("flowers", s[0], s[1], yarn(), col=np.concatenate(cols), uvw=s[2])


def umbrella(at, colour, r=0.34, tilt=14):
    p = Piece("umbrella", at)
    v, q = round_turned([(0, 0.20), (0.08, 0.195), (0.22, 0.13), (r, 0.0), (r - 0.02, -0.03), (0.20, 0.09), (0, 0.13)], 0.03, 40)
    a = np.arctan2(v[:, 1], v[:, 0])
    v[:, 2] -= 0.025 * np.abs(np.sin(a * 4)) * np.hypot(v[:, 0], v[:, 1]) / r
    c = np.where(((a / (math.pi / 4)).astype(int) % 2 == 0)[:, None] ^ (a < 0)[:, None], lin(colour), lin(CREAM))
    p.put((v, q), clay("attr", 0.5), at=(0, 0, 0.42), lift=tilt, col=c, name="top")
    p.string([(0, 0, 0), (-0.02, 0, 0.5)], 0.026, clay(CREAM), soft=False)


def beach():
    umbrella((4.85, -0.95, 0.0), RED, 0.30)
    umbrella((3.05, -3.0, 0.0), PETROL, 0.30, -10)


def town(moment):
    wide_ground()
    cushion("west", TOWN["tray"]["x"][0], CANAL[0] + 0.02, (1.0, 0.42, 0.42, 1.0), 3)
    cushion("east", CANAL[1] - 0.02, TOWN["tray"]["x"][1], (0.42, 1.0, 1.0, 0.42), 12)
    river()
    ways()
    quay()
    bakery()
    station()
    boat_house()
    harbour_light()
    beach_hotel()
    tram(moment)
    flour(moment)
    boat(moment)
    bridge(moment)
    crane(moment)
    mill(moment)
    signal(moment)
    key()
    small_things()
    beach()


def fir(at, high, colour, seed):
    """A felt cone on a clay foot."""
    t = Piece("fir", at, float(seed * 37 % 360), (0.04, 0.02))
    t.string([(0, 0, -0.1), (0, 0, high * 0.3)], 0.07 * high + 0.02, clay(COCOA), soft=False)
    r = high * 0.36
    v, q = round_turned([(0, high * 0.16), (r, high * 0.18), (r * 0.62, high * 0.55), (0.03, high), (0, high)], high * 0.10, 26, 0.05)
    v = v + noise3(v, 3.0 / high, seed) * 0.10 * high
    c = lin(colour) * (0.86 + 0.24 * smooth(0, high, v[:, 2]))[:, None]
    w = t.out(v)
    thing("fir", w, q, felt(), col=c)
    fuzz("fir fuzz", w, q, c, per_area=2300, length=0.07, lie=0.74, radius=0.0034, seed=seed)


def sheep(at, size, faces, seed):
    """Cotton on four clay legs."""
    p = Piece("sheep", at, faces)
    k = size
    for x in (-0.16, 0.16):
        for y in (-0.09, 0.09):
            p.string([(x * k, y * k, -0.05), (x * k, y * k, 0.24 * k)], 0.036 * k, clay(PLUM), soft=False, sides=8)
    cotton(p.out(np.array([[0, 0, 0.36 * k]]))[0], 0.27 * k, "#fffaf4", seed, 0.85, 0.3)
    p.put(ball((0.13 * k, 0.095 * k, 0.11 * k), 12), clay("#f3b9a9"), at=(0.32 * k, 0, 0.43 * k), lift=-16, name="head")
    for side in (1, -1):
        p.put(ball((0.03 * k, 0.07 * k, 0.03 * k), 7), clay("#f3b9a9"), at=(0.25 * k, side * 0.12 * k, 0.49 * k), roll=side * 20, name="ear")
        p.put(ball(0.014 * k, 6), clay("#3a2a35"), at=(0.42 * k, side * 0.05 * k, 0.46 * k), name="eye")


def yarn_ball(at, r, colour, seed=5):
    """The ball the river is knitted from: turns of yarn laid round it from many sides."""
    g = np.random.default_rng(seed)
    parts = [ball(r * 0.93, 24)]
    thing("ball core", parts[0][0] + np.asarray(at, float), parts[0][1], yarn(), col=lin(colour) * 0.6)
    turns, cols = [], []
    for wind in range(9):
        axis = g.normal(0, 1, 3)
        axis /= np.linalg.norm(axis)
        e = np.cross(axis, [0.3, 0.5, 0.8])
        e /= np.linalg.norm(e)
        f = np.cross(axis, e)
        shade = lin(colour) * g.uniform(0.92, 1.10)
        for k in range(-3, 4):
            off = k * 0.105 * r
            a = np.linspace(0, 2 * math.pi, 60, endpoint=False)
            out = r * (0.965 + 0.012 * wind)
            ring = math.sqrt(max(out * out - off * off, 0))
            pts = ring * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * f) + off * axis + 0.012 * r * np.sin(a * 3 + k)[:, None] * axis
            shape = tube(pts + np.asarray(at, float), 0.052 * r, 8, closed=True)
            turns.append(shape)
            cols.append(np.broadcast_to(np.clip(shade, 0, 1), shape[0].shape))
    s = join(turns)
    thing("ball of yarn", s[0], s[1], yarn(14), col=np.concatenate(cols), uvw=s[2])
