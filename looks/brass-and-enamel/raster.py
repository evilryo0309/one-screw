"""The same town through a plain raster renderer: no traced reflections, no bounced light, no baked shading.
It shows the floor of what a browser gives before any baking, and prints the triangle count.

blender --background --factory-startup --python looks/brass-and-enamel/raster.py -- <phone|desktop> <out.png> [scale]
"""
import sys
from pathlib import Path

import bpy

town = Path(__file__).resolve().parent / "town.py"
source = town.read_text("utf8")
exec(compile(source[: source.index('scene.render.engine = "CYCLES"')], str(town), "exec"), {"__file__": str(town)})
scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
triangles = 0
for thing in scene.objects:
    if thing.type in ("MESH", "CURVE"):
        built = thing.evaluated_get(graph)
        triangles += sum(len(face.vertices) - 2 for face in built.to_mesh().polygons)
        built.to_mesh_clear()
print("triangles", triangles, "objects", len(scene.objects))
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.use_raytracing = False
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(Path(sys.argv[sys.argv.index("--") + 2]).resolve())
bpy.ops.render.render(write_still=True)
