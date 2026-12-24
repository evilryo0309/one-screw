"""From light to picture: one curve per colour, a cooler dark and a soft edge. The last shader of the page does the same."""
import bpy
import numpy as np

EXPOSURE = 1.4
KNEE = 0.50


def shoulder(x):
    """Straight up to the knee, then ever flatter."""
    room = 1 - KNEE
    return np.where(x < KNEE, x, KNEE + room * (1 - np.exp(-(x - KNEE) / (room * 1.7))))


def curve(rgb):
    """Mostly one factor for all three colours, so a lamp stays amber. The rest runs per colour, so the hottest spots pale."""
    top = np.maximum(rgb.max(axis=-1, keepdims=True), 1e-6)
    return 0.72 * rgb * (shoulder(top) / top) + 0.28 * shoulder(rgb)


def develop(light_file, out, whole, corner=(0, 0), half=None):
    """`whole` is the full picture's size and `corner` where this crop begins, so the soft edge stays in its place."""
    image = bpy.data.images.load(light_file)
    w, h = image.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgb = np.maximum(pixels.reshape(h, w, 4)[..., :3], 0) * EXPOSURE

    grey = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    dark = np.exp(-grey * 14)[..., None]
    rgb = rgb * (1 + dark * np.array([-0.08, 0.0, 0.12])) + dark * np.array([0.0, 0.0006, 0.0030])
    # rows count from the bottom in Blender
    v, u = np.mgrid[0:h, 0:w]
    x = (u + corner[0]) / whole[0] * 2 - 1
    y = (v + corner[1]) / whole[1] * 2 - 1
    rgb = rgb * (1 - 0.26 * np.clip((np.abs(x) ** 3 + np.abs(y) ** 3) / 2, 0, 1))[..., None]
    rgb = np.clip(curve(rgb), 0, 1)
    save(rgb, out)
    if half:
        a, b = h // 2, w // 2
        save(rgb[: a * 2, : b * 2].reshape(a, 2, b, 2, 3).mean(axis=(1, 3)), half)


def save(rgb, out):
    h, w, _ = rgb.shape
    coded = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(np.maximum(rgb, 1e-6), 1 / 2.4) - 0.055)
    picture = bpy.data.images.new("picture", w, h, alpha=False)
    picture.colorspace_settings.name = "Non-Color"
    flat = np.ones((h, w, 4), dtype=np.float32)
    flat[..., :3] = coded
    picture.pixels.foreach_set(flat.ravel())
    picture.file_format = "PNG"
    picture.filepath_raw = out
    picture.save()
