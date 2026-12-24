"""Paints the clouds, seen from each camera, under the same sun as the island. They become cards with soft edges.

blender --background --factory-startup --python clouds.py -- <phone|desktop> [samples]
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
import openvdb
from mathutils import Vector

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
bpy.ops.wm.read_factory_settings(use_empty=True)
import light  # noqa: E402

name, *rest = sys.argv[sys.argv.index("--") + 1 :]
view = json.loads((HERE / "views.json").read_text("utf8"))[name]
look = (Vector(view["lookAt"]) - Vector(view["at"])).normalized()
WHITEST = 4.0


def lattice_noise(shape, cells, rng):
    """Smooth noise on a box of points."""
    g = rng.random([int(c) + 2 for c in cells])
    axes = [np.linspace(0, c, n, endpoint=False) for n, c in zip(shape, cells)]
    for k, t in enumerate(axes):
        i = np.floor(t).astype(int)
        f = t - i
        f = f * f * (3 - 2 * f)
        form = [1, 1, 1]
        form[k] = len(t)
        f = f.reshape(form)
        g = np.take(g, i, k) * (1 - f) + np.take(g, i + 1, k) * f
    return g


def cloud(seed, wide, deep, tall, lumps, torn):
    """Round heads on a flat foot, torn at the edges. Returns the voxels, 0.04 apart."""
    rng = np.random.default_rng(seed)
    d = 0.04
    shape = [int(s / d) for s in (wide * 1.35, deep * 1.5, tall * 1.6)]
    x, y, z = np.meshgrid(*[(np.arange(n) - n / 2) * d for n in shape[:2]], np.arange(shape[2]) * d, indexing="ij")
    field = np.full(shape, -9.0)
    for _ in range(lumps):
        u = rng.uniform(-1, 1)
        cx, cy = u * wide * 0.40, rng.normal(0, 0.16) * deep
        r = tall * (0.52 * (1 - 0.65 * abs(u)) + rng.uniform(0, 0.12))
        cz = tall * 0.22 + rng.uniform(0, 0.42) * tall * (1 - abs(u)) + r * 0.25
        field = np.maximum(field, 1 - np.sqrt(((x - cx) / 1.25) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / r)
    n = sum(a * (lattice_noise(shape, [s * d * f for s in shape], rng) - 0.5) for f, a in ((1.6, 1.0), (3.4, 0.60), (7.0, 0.38), (13.0, 0.24)))
    body = field + n * torn
    foot = np.clip((z - tall * 0.10 - 0.10 * n) / 0.16, 0, 1)
    return np.clip(body / 0.20, 0, 1) * foot, d


def photograph(tag, voxels, d, wide, samples, thick):
    scene = bpy.context.scene
    for thing in list(bpy.data.objects):
        bpy.data.objects.remove(thing)
    light.hour(scene, 1.35)
    grid = openvdb.FloatGrid()
    grid.copyFromArray(voxels.astype(np.float32))
    grid.name = "density"
    n = voxels.shape
    grid.transform = openvdb.createLinearTransform([[d, 0, 0, 0], [0, d, 0, 0], [0, 0, d, 0], [-n[0] * d / 2, -n[1] * d / 2, -n[2] * d * 0.42, 1]])
    file = Path(tempfile.gettempdir()) / f"living-island-{name}-{tag}.vdb"
    openvdb.write(str(file), grids=[grid])
    data = bpy.data.volumes.new(tag)
    data.filepath = str(file)
    body = bpy.data.objects.new(tag, data)
    scene.collection.objects.link(body)
    # long side across the picture
    side = Vector((-look.y, look.x, 0)).normalized()
    body.rotation_euler = (0, 0, math.atan2(side.y, side.x))
    mat = bpy.data.materials.new(tag)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    v, out = nt.nodes.new("ShaderNodeVolumePrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
    v.inputs["Color"].default_value = (0.97, 0.965, 0.96, 1)
    v.inputs["Density"].default_value = thick
    v.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    data.materials.append(mat)
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", wide * 1.35
    cam.location = -look * 30
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = 100
    scene.camera = cam
    light.fast(scene, samples)
    scene.cycles.volume_bounces, scene.cycles.max_bounces = 10, 12
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = 900, 640
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"
    raw = Path(tempfile.gettempdir()) / f"living-island-{name}-{tag}.exr"
    scene.render.filepath = str(raw)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(raw))
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    alpha = np.clip(a[..., 3:], 0, 1)
    rgb = np.clip(a[..., :3] / np.maximum(alpha, 1e-3) / WHITEST, 0, 1)
    # lit side gold, shaded side the colour of evening air
    lum = rgb @ np.array((0.2126, 0.7152, 0.0722))
    lo, hi = np.percentile(lum[alpha[..., 0] > 0.6], (6, 96))
    t = np.clip((lum - lo) / (hi - lo), 0, 1)[..., None] ** 1.5
    shade, gold = np.array((0.20, 0.19, 0.265)), np.array((1.55, 0.93, 0.47))
    rgb = (shade * (1 - t) + gold * t) / WHITEST
    rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
    # nothing may touch the edge of the card
    gx = np.minimum(np.arange(w), np.arange(w)[::-1]) / 60
    gy = np.minimum(np.arange(h), np.arange(h)[::-1]) / 60
    alpha = alpha * np.clip(np.minimum(gx[None], gy[:, None]), 0, 1)[..., None]
    pic = bpy.data.images.new(tag, w, h, alpha=True)
    pic.pixels.foreach_set(np.concatenate([rgb, alpha], 2).astype(np.float32).ravel())
    (HERE / "sky").mkdir(exist_ok=True)
    pic.filepath_raw, pic.file_format = str(HERE / "sky" / f"{name}-{tag}.png"), "PNG"
    pic.save()
    print("SHOT", tag, w, h)


samples = int(rest[0]) if rest else 96
for tag, seed, wide, deep, tall, lumps, torn, thick in (("heap", 4, 4.2, 2.4, 1.7, 15, 1.15, 7), ("bank", 9, 5.2, 2.4, 1.0, 18, 1.60, 4), ("wisp", 14, 5.0, 2.0, 0.75, 11, 2.10, 2.2)):
    voxels, d = cloud(seed, wide, deep, tall, lumps, torn)
    photograph(tag, voxels, d, wide, samples, thick)
