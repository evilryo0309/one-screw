"""Hands the shapes to the browser: triangles, each with its paper, about the point that its piece turns on."""
import json
import struct
from pathlib import Path

import bpy
from mathutils import Matrix

# the numbers that src/white-paper/papers.ts knows
PAPERS = ("white", "cream", "red", "amber", "dark", "shade", "lacquer", "page", "blue", "glass", "ink", "ruled", "squared", "print", "tracing")
CUT = 16
# groups that turn inside a part, by their name and the part they are in
TURNS = {"boat": "boat", "hub": "sails", "leaf": "leaf", ("arm", "crane"): "jib", ("arm", "signal"): "arm"}


def at_rest(moment):
    """Every mover at the zero of its own axes, and nothing opened or turned."""
    still = {"at": [0, 0, 0], "faces": 0}
    rest = {"tram": still, "flour": still, "boat": still, "bridge": 0, "crane": {"faces": 0, "crate": [0, 0, 0]}}
    return moment | rest | {"mill": {"turned": 0, "sack": 0}, "signal": 0}


def _home(thing, part):
    """The piece that a shape belongs to, and the empty that this piece turns with, which is the outermost one."""
    if thing.name.startswith(("sack", "string")):
        return "sack", None
    found, up = (part, None), thing.parent
    while up:
        name = up.name.partition(".")[0]
        piece = TURNS.get(name) or TURNS.get((name, part))
        if piece:
            found = piece, up
        up = up.parent
    return found


def _paper(material):
    name, _, edge = material.name.partition(" ")
    return PAPERS.index(name) + (CUT if edge else 0)


def write(file, made):
    """One file: the length of its head, the head as JSON, then for each piece its places, normals and papers."""
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    pieces = {}
    for part, things in made.items():
        for thing in things:
            if thing.type != "MESH":
                continue
            piece, home = _home(thing, part)
            seen = thing.evaluated_get(graph)
            data = seen.to_mesh()
            to = (home.matrix_world.inverted() if home else Matrix()) @ thing.matrix_world
            turn = to.to_3x3().inverted().transposed()
            places, normals, papers = pieces.setdefault(piece, ([], [], []))
            corner = data.corner_normals
            for tri in data.loop_triangles:
                papers.append(_paper(data.materials[min(tri.material_index, len(data.materials) - 1)]))
                for v, loop in zip(tri.vertices, tri.loops):
                    places.extend(to @ data.vertices[v].co)
                    normals.extend((turn @ corner[loop].vector).normalized())
            seen.to_mesh_clear()
    head = json.dumps({name: len(papers) for name, (_, _, papers) in pieces.items()}).encode()
    with Path(file).open("wb") as out:
        out.write(struct.pack("<I", len(head)) + head)
        for places, normals, papers in pieces.values():
            out.write(struct.pack(f"<{len(places)}f", *places))
            out.write(struct.pack(f"<{len(normals)}f", *normals))
            out.write(bytes(papers))
    for name, (_, _, papers) in pieces.items():
        print(f"[live] {name:10} {len(papers):6} triangles")
