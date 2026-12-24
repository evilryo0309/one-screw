"""The room round the table: what the tin mirrors, and the light that is not the sun.

One function gives the light from every direction. Blender bakes with it and the page mirrors it, so what stands
still and what moves are lit by the same room.
"""
import math

import numpy as np

W, H = 512, 256
BRIGHTEST = 9.0


def _window(d, az, el, wide, high, bars, edge=0.012):
    """How much of a window with glazing bars lies in each direction, from 0 to 1."""
    a, e = math.radians(az), math.radians(el)
    ahead = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    side = np.array([-math.sin(a), math.cos(a), 0.0])
    up = np.cross(ahead, side)
    depth = d @ ahead
    with np.errstate(divide="ignore", invalid="ignore"):
        u, v = (d @ side) / depth / math.tan(math.radians(wide / 2)), (d @ up) / depth / math.tan(math.radians(high / 2))
    soft = lambda x, w: np.clip((w - np.abs(x)) / edge + 0.5, 0, 1)
    seen = np.where(depth > 0.05, soft(u, 1.0) * soft(v, 1.0), 0.0)
    nx, ny = bars
    for i in range(1, nx):
        seen = seen * (1 - soft(u - (2 * i / nx - 1), 0.035))
    for i in range(1, ny):
        seen = seen * (1 - soft(v - (2 * i / ny - 1), 0.035))
    return np.nan_to_num(seen)


def light(d, mirrored=False):
    """Radiance along unit directions d, shape (..., 3), in the layout's axes with z up.

    mirrored=True is the room as the lacquer shows it, where the far window is as bright as the sky behind it and
    dark beams cross the ceiling.
    """
    z = d[..., 2:3]
    wall, ceiling = np.array([0.52, 0.53, 0.55]), np.array([0.88, 0.90, 0.92])
    # the table: sunny close by, dim toward the edge of the room, so that metal has something to show
    near = np.clip((-z - 0.30) / 0.55, 0, 1)
    floor = np.array([0.45, 0.40, 0.36]) + np.array([2.2, 2.05, 1.8]) * (near * near * (3 - 2 * near))
    up = np.clip(z, 0, 1) ** 0.7
    if mirrored:
        flat = np.clip(z, 0.15, 1)
        along = (d[..., 0:1] * 0.80 + d[..., 1:2] * 0.60) / flat
        beam = np.clip(1.6 * np.sin(along * 4.6 + 0.9) - 0.1, 0, 1)
        ceiling = ceiling * (1.45 - 1.05 * beam)
    out = wall * (1 - up) + ceiling * up
    out = np.where(z < 0, wall * (1 - np.clip(-z / 0.12, 0, 1)) + floor * np.clip(-z / 0.12, 0, 1), out)
    # the window the sun comes through, and a paler one across the room
    out = out + _window(d, -48, 40, 74, 58, (3, 2))[..., None] * np.array([4.3, 4.9, 5.7])
    out = out + _window(d, 150, 47, 62, 44, (3, 2))[..., None] * np.array([1.2, 1.3, 1.45]) * (5.5 if mirrored else 1)
    return out


def picture(mirrored=False):
    """The room as a long picture, its bottom row first. Blender and three.js read it the same way."""
    u, v = (np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H
    a, e = np.meshgrid((u - 0.5) * 2 * math.pi, (v - 0.5) * math.pi)
    return light(np.stack([np.cos(a) * np.cos(e), -np.sin(a) * np.cos(e), np.sin(e)], axis=-1), mirrored)
