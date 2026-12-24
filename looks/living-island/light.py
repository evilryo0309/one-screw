"""The hour: one low sun, one warm sky. Shared by the island and by the clouds."""
import math

import bpy
from mathutils import Vector

ELEVATION, AZIMUTH = 24.0, math.degrees(math.atan2(0.47, -0.88))
SUN = Vector((math.cos(math.radians(AZIMUTH)) * math.cos(math.radians(ELEVATION)), math.sin(math.radians(AZIMUTH)) * math.cos(math.radians(ELEVATION)), math.sin(math.radians(ELEVATION))))
SUN_RGB, SUN_POWER = (1.0, 0.63, 0.30), 9.5


def hour(scene, fill=1.0):
    lamp = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    lamp.data.energy, lamp.data.color, lamp.data.angle = SUN_POWER, SUN_RGB, math.radians(1.2)
    lamp.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(lamp)
    world = scene.world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    nt = world.node_tree
    where = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    part = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(where, part.inputs[0])
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    flat = Vector((SUN.x, SUN.y, 0.12)).normalized()
    dot.inputs[1].default_value = flat
    nt.links.new(where, dot.inputs[0])
    import kit

    near = kit.ramp(nt, dot.outputs["Value"], -0.2, 1.0)
    up = kit.ramp(nt, part.outputs[2], 0.0, 0.75)
    low = kit.blend(nt, near, (0.46, 0.46, 0.60), (2.10, 1.05, 0.42))
    high = kit.blend(nt, near, (0.22, 0.38, 0.68), (0.42, 0.48, 0.60))
    ground = nt.nodes["Background"]
    nt.links.new(kit.blend(nt, up, low, high), ground.inputs[0])
    ground.inputs[1].default_value = fill
    return lamp


def fast(scene, samples):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                break
        except TypeError:
            continue
    c = scene.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.02
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 3, 2, 2
    c.transparent_max_bounces = 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    c.use_denoising = True
