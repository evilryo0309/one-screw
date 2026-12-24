"""Turns work/<view>.exr into the picture. Every step here is a sum a browser shader can do too.

blender --background --factory-startup --python grade.py -- <phone|desktop> <render scale>
"""
import sys
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio

HERE = Path(__file__).parent
VIEW, SCALE = sys.argv[sys.argv.index("--") + 1 :][:2]
SCALE = int(float(SCALE))
GAP = {"phone": 0.15, "desktop": 0.11}[VIEW]
FILE = str(HERE / f"work/{VIEW}.exr")
layers = {}
for i in range(oiio.ImageBuf(FILE).nsubimages):
    buf = oiio.ImageBuf(FILE, i, 0)
    layers[buf.spec().channelnames[0].split(".")[1]] = buf.get_pixels(oiio.FLOAT)
sun, sky = layers["Combined_sun"][..., :3], layers["Combined_sky"][..., :3]
high, wide = sun.shape[:2]
albedo = layers["Diffuse Color"][..., :3]
index = layers["Object Index"][..., 0]
place, normal = layers["Position"], layers["Normal"]
grey = np.array([0.2126, 0.7152, 0.0722])
rng = np.random.default_rng(7)


def noise(cells, seed):
    """Smooth noise from -1 to 1, one cell being `cells` pixels of the finished picture."""
    step = cells * SCALE
    r = np.random.default_rng(seed)
    grid = r.uniform(-1, 1, (int(high / step) + 3, int(wide / step) + 3))
    y, x = np.arange(high) / step, np.arange(wide) / step
    i, j = y.astype(int), x.astype(int)
    v, u = [(t - t.astype(int))[...] for t in (y, x)]
    v, u = (v * v * (3 - 2 * v))[:, None], (u * u * (3 - 2 * u))[None]
    a, b = grid[np.ix_(i, j)], grid[np.ix_(i, j + 1)]
    c, d = grid[np.ix_(i + 1, j)], grid[np.ix_(i + 1, j + 1)]
    top, low = a + (b - a) * u, c + (d - c) * u
    return top + (low - top) * v


rows, cols = np.indices((high, wide))


def warp(image, amount, cells, seed):
    dy, dx = noise(cells, seed) * amount * SCALE, noise(cells, seed + 1) * amount * SCALE
    return image[np.clip(rows + dy, 0, high - 1).astype(int), np.clip(cols + dx, 0, wide - 1).astype(int)]


# Light: warm sun over blue-violet shade.
lit = np.clip((sun @ grey) / np.maximum(albedo @ grey, 0.03) / 1.1, 0, 1)
shade = np.clip(1 - lit * 2.2, 0, 1)
picture = sun * [1.0, 0.975, 0.91] + sky * [0.35, 0.37, 0.51]

# Colour stays full in the shade, as if painted with a darker pot and not with grey.
tone = (picture @ grey)[..., None]
picture = np.maximum(tone + (picture - tone) * (1 + 0.28 * shade[..., None]), 0)

# Shade is drawn, not only dark: loose pen strokes that lie on the surface.
flat = np.abs(normal[..., 2]) > 0.6
along = np.where(flat, place[..., 0] * 0.6 + place[..., 1] * 0.8, place[..., 2] + 0.35 * (place[..., 0] + place[..., 1]))
stroke = np.abs(((along / GAP + 0.35 * noise(26, 3)) % 1) - 0.5) * 2
pen = np.clip((0.30 + 0.12 * noise(9, 5) - stroke) * 6, 0, 1) * shade * np.where(flat, 1, 0.45)
picture = picture * (1 - 0.24 * pen[..., None])

# Ink round every separate part.
part = index
edge = np.zeros((high, wide), bool)
for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
    other = np.roll(part, (-dy, -dx), (0, 1))
    edge |= np.abs(part - other) > 0.01
edge[:2] = edge[-2:] = False
edge[:, :2] = edge[:, -2:] = False
radius = 0.5 * SCALE
reach = int(np.ceil(radius * 1.6))
near = np.full((high, wide), 99.0)
for dy in range(-reach, reach + 1):
    for dx in range(-reach, reach + 1):
        near = np.where(np.roll(edge, (dy, dx), (0, 1)), np.minimum(near, np.hypot(dy, dx)), near)
near = warp(near, 0.5, 14, 11)
press = radius * (1.0 + 0.45 * noise(22, 13))
ink = np.clip(press + 0.5 - near, 0, 1)[..., None] * 0.92
picture = picture * (1 - ink) + np.array([0.022, 0.022, 0.065]) * ink

# Print curve, then the tooth of the paper.
picture = np.clip(picture, 0, None)
picture = np.where(picture > 0.7, 0.7 + 0.3 * np.tanh((picture - 0.7) / 0.3 * 0.8), picture)


def write(image, scale, name):
    k = SCALE // scale
    small = image[: high // k * k, : wide // k * k].reshape(high // k, k, wide // k, k, 3).mean((1, 3))
    out = np.where(small <= 0.0031308, small * 12.92, 1.055 * np.maximum(small, 1e-6) ** (1 / 2.4) - 0.055)
    out = out + rng.normal(0, 0.0045, out.shape[:2])[..., None]
    data = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
    buf = oiio.ImageBuf(oiio.ImageSpec(data.shape[1], data.shape[0], 3, oiio.UINT8))
    buf.set_pixels(oiio.ROI(), data)
    buf.specmod().attribute("CompressionQuality", 93)
    buf.write(str(HERE / name))


write(picture, 1, f"work/{VIEW}.png")
if SCALE % 2 == 0:
    write(picture, 2, f"work/{VIEW}@2x.png")
print("graded", VIEW)
