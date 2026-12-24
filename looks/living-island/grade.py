"""From the raw light to the picture: haze over the far sea, a little bloom, and the film curve three.js has.

blender --background --factory-startup --python grade.py -- <phone|desktop> <raw.exr> <out.png> [scale]
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

EXPOSURE = 1.0


def _blur(a, r):
    """Three box blurs make a soft round one."""
    r = max(1, int(r))
    for _ in range(3):
        for axis in (0, 1):
            pad = [(0, 0)] * 3
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
            n = a.shape[axis]
            hi, lo = np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis), np.take(c, range(0, n), axis)
            a = (hi - lo) / (2 * r + 1)
    return a


def _aces(c):
    """ACES filmic as three.js runs it."""
    c = c / 0.6
    a = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]])
    b = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]])
    v = c @ a.T
    v = (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081)
    return np.clip(v @ b.T, 0, 1)


def _rays(view, w, h):
    turn = np.array((Vector(view["lookAt"]) - Vector(view["at"])).to_track_quat("-Z", "Y").to_matrix())
    t = math.tan(math.radians(view["fov"]) / 2)
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, (np.arange(h) + 0.5) / h * 2 - 1)
    d = np.stack([x * t * w / h, y * t, -np.ones_like(x)], -1) @ turn.T
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def develop(raw, out, view, sun, scale=1.0):
    img = bpy.data.images.load(str(raw))
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., :3].astype(np.float64)
    d = _rays(view, w, h)
    far = -view["at"][2] / np.minimum(d[..., 2], -1e-3)
    middle = np.linalg.norm(np.array(view["at"]) - np.array(view["lookAt"]))
    thick = 1 - np.exp(-np.maximum(far - middle * view.get("near", 1.06), 0) / (middle * view.get("clear", 1.25)))
    toward = np.clip((d[..., 0] * sun.x + d[..., 1] * sun.y) / np.hypot(d[..., 0], d[..., 1]) / math.hypot(sun.x, sun.y), 0, 1) ** 2
    haze = np.array((0.50, 0.50, 0.62)) * (1 - toward[..., None]) + np.array((1.20, 0.66, 0.29)) * toward[..., None]
    a = a * (1 - thick[..., None]) + haze * thick[..., None]
    # very bright things keep their colour instead of burning out to white
    top = a.max(-1, keepdims=True)
    a = a * np.where(top > 1, (1 + 1.25 * (1 - np.exp(-(top - 1) / 1.25))) / np.maximum(top, 1), 1)
    lit = np.minimum(a, 12)
    bright = np.maximum(lit - 1.1, 0)
    a = a + 0.10 * _blur(bright, 2.0 * scale) + 0.07 * _blur(bright, 9 * scale) + 0.05 * _blur(bright, 34 * scale)
    c = _aces(a * EXPOSURE)
    # shadows a little blue, lights a little gold
    lum = (c @ np.array((0.2126, 0.7152, 0.0722)))[..., None]
    c = c + (1 - lum) ** 3 * np.array((-0.004, 0.002, 0.012)) + lum * (1 - lum) * np.array((0.020, 0.004, -0.018))
    lights = np.clip((lum - 0.45) / 0.5, 0, 1)
    c = np.clip(lum + (c - lum) * (1.06 + 0.42 * lights), 0, 1)
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    pic = bpy.data.images.new("picture", w, h, alpha=False, float_buffer=False)
    pic.pixels.foreach_set(np.concatenate([s, np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    pic.filepath_raw, pic.file_format = str(out), "PNG"
    pic.save()


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    import light

    name, raw, out, *rest = sys.argv[sys.argv.index("--") + 1 :]
    plan = json.loads((Path(__file__).parents[2] / "town" / "layout.json").read_text("utf8"))["views"][name]
    own = json.loads((Path(__file__).parent / "views.json").read_text("utf8"))[name]
    develop(Path(raw).resolve(), Path(out).resolve(), {**plan, **own}, light.SUN, float(rest[0]) if rest else 1.0)
