"""Clay, felt, wool and thread. Every shape is made of numbers here, nothing is loaded.

Test Exclusion: a throwaway sketch in Blender. Its proof is the picture it makes.
"""
import math

import bpy
import numpy as np

rng = np.random.default_rng(11)


# ---------------------------------------------------------------- noise
_perm = np.random.default_rng(5).permutation(256)
_perm = np.concatenate([_perm, _perm, _perm])
_grad = np.random.default_rng(6).normal(size=(256, 3))
_grad /= np.linalg.norm(_grad, axis=1)[:, None]


def noise(p, freq=1.0, seed=0.0):
    """Smooth noise, about -0.6 to 0.6."""
    p = np.asarray(p, float) * freq + seed * 17.31
    i = np.floor(p).astype(int)
    f = p - i
    w = f * f * f * (f * (f * 6 - 15) + 10)
    i &= 255
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _perm[_perm[_perm[i[:, 0] + dx] + i[:, 1] + dy] + i[:, 2] + dz]
                d = f - np.array([dx, dy, dz])
                k = (w[:, 0] if dx else 1 - w[:, 0]) * (w[:, 1] if dy else 1 - w[:, 1]) * (w[:, 2] if dz else 1 - w[:, 2])
                out = out + k * np.einsum("ij,ij->i", _grad[h], d)
    return out


def fbm(p, freq=1.0, octaves=3, seed=0.0):
    return sum(noise(p, freq * 2**o, seed + o * 3.7) / 2**o for o in range(octaves))


def noise3(p, freq, seed=0.0):
    return np.stack([noise(p, freq, seed + k * 9.1) for k in range(3)], 1)


# ---------------------------------------------------------------- colour
def lin(colour):
    """#rrggbb to linear rgb."""
    c = np.array([int(colour[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def blend(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + b * t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- materials
_mats = {}


class Nodes:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.shader = self.nt.nodes["Principled BSDF"]

    def add(self, kind, inputs=None, **props):
        node = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (inputs or {}).items():
            self.set(node, k, v)
        return node

    def set(self, node, key, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.nt.links.new(value, node.inputs[key])
        else:
            node.inputs[key].default_value = value

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        return self.add("ShaderNodeMath", {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]

    def step(self, value, a, b):
        return self.add("ShaderNodeMapRange", {0: value, 1: a, 2: b}, interpolation_type="SMOOTHSTEP").outputs[0]

    def mix(self, t, a, b, how="MIX"):
        n = self.add("ShaderNodeMix", data_type="RGBA", blend_type=how)
        self.set(n, 0, t)
        self.set(n, 6, a)
        self.set(n, 7, b)
        return n.outputs[2]

    def where(self):
        return self.add("ShaderNodeNewGeometry").outputs["Position"]

    def noise(self, scale, detail=2.0, vector=None, rough=0.5):
        n = self.add("ShaderNodeTexNoise", {"Scale": scale, "Detail": detail, "Roughness": rough})
        self.nt.links.new(vector or self.where(), n.inputs["Vector"])
        return n.outputs[0]

    def attr(self, name):
        return self.add("ShaderNodeAttribute", attribute_name=name)

    def bump(self, height, distance, normal=None):
        n = self.add("ShaderNodeBump", {"Height": height, "Distance": distance})
        if normal:
            self.nt.links.new(normal, n.inputs["Normal"])
        return n.outputs[0]


def rgba(colour):
    return (*lin(colour), 1) if isinstance(colour, str) else (*colour, 1)


def made(key, build):
    if key not in _mats:
        _mats[key] = build()
    return _mats[key]


def clay(colour, rough=0.56, prints=1.0):
    """Plasticine: soft light inside, a dull shine, thumb prints and small scrapes. "attr" takes the colour of the mesh."""

    def build():
        n = Nodes("clay " + str(colour))
        blotch = n.step(n.noise(2.3, 3), 0.32, 0.70)
        tone = n.mix(blotch, (0.82, 0.78, 0.84, 1), (1.14, 1.06, 1.02, 1))
        base = n.attr("col").outputs["Color"] if colour == "attr" else rgba(colour)
        n.set(n.shader, "Base Color", n.mix(1.0, tone, base, "MULTIPLY"))
        n.set(n.shader, "Subsurface Weight", 0.22)
        n.set(n.shader, "Subsurface Radius", (1.0, 0.55, 0.40))
        n.set(n.shader, "Subsurface Scale", 0.09)
        n.set(n.shader, "Roughness", n.math("MULTIPLY_ADD", n.noise(9, 3), 0.30, rough - 0.15))
        n.set(n.shader, "Specular IOR Level", 0.42)
        # a print is a set of bent rings around the middle of a cell
        cell = n.add("ShaderNodeTexVoronoi", {"Vector": n.where(), "Scale": 2.6, "Randomness": 1.0})
        bent = n.math("MULTIPLY_ADD", n.noise(5.5, 1), 1.05, cell.outputs["Distance"])
        ring = n.math("SINE", n.math("MULTIPLY", bent, 105.0))
        there = n.math("SUBTRACT", 1.0, n.step(cell.outputs["Distance"], 0.26, 0.46))
        some = n.step(n.add("ShaderNodeSeparateColor", {0: cell.outputs["Color"]}).outputs[0], 0.30, 0.42)
        mark = n.math("MULTIPLY", n.math("MULTIPLY", ring, there), n.math("MULTIPLY", some, prints))
        one = n.bump(mark, 0.0042)
        two = n.bump(n.noise(13, 4, rough=0.62), 0.030, one)
        n.set(n.shader, "Normal", n.bump(n.noise(3.4, 2), 0.09, two))
        return n.mat

    return made(("clay", colour, rough, prints), build)


def wool(name, height, distance, sheen):
    """The base of everything woollen: no shine, a soft edge, and the colour of the mesh."""
    n = Nodes(name)
    n.set(n.shader, "Roughness", 1.0)
    n.set(n.shader, "Specular IOR Level", 0.08)
    n.set(n.shader, "Sheen Weight", sheen)
    n.set(n.shader, "Sheen Roughness", 0.45)
    n.set(n.shader, "Sheen Tint", (1, 0.93, 0.9, 1))
    value, dark, light, a, b, under = height(n)
    n.set(n.shader, "Base Color", n.mix(1.0, n.attr("col").outputs["Color"], n.mix(n.step(value, a, b), dark, light), "MULTIPLY"))
    n.set(n.shader, "Normal", n.bump(value, distance, under))
    return n.mat


def felt():
    """Pressed wool: short fibres lying in all directions."""

    def height(n):
        place, lines = n.where(), []
        bent = n.add("ShaderNodeTexNoise", {"Vector": place, "Scale": 1.7, "Detail": 1.0})
        warp = n.add("ShaderNodeVectorMath", {0: bent.outputs["Color"], 1: (1.3, 1.3, 1.3)}, operation="MULTIPLY_ADD")
        n.nt.links.new(place, warp.inputs[2])
        for way, stretch in ((0.4, (11, 62, 34)), (1.5, (13, 58, 40)), (2.6, (12, 66, 36))):
            m = n.add("ShaderNodeMapping", {"Vector": warp.outputs[0], "Rotation": (0.3, 0.2, way), "Scale": stretch})
            lines.append(n.noise(1.0, 3, m.outputs[0]))
        speck = n.math("ADD", n.math("MAXIMUM", lines[0], lines[1]), lines[2])
        return speck, (0.90, 0.89, 0.90, 1), (1.08, 1.07, 1.06, 1), 0.92, 1.32, n.bump(n.noise(4.5, 3), 0.08)

    return made("felt", lambda: wool("felt", height, 0.012, 0.6))


def yarn(ply=30.0):
    """Spun wool. The twist comes from the length and the turn along the tube."""

    def height(n):
        uv = n.add("ShaderNodeSeparateXYZ", {0: n.attr("uvw").outputs["Vector"]})
        twist = n.math("ADD", n.math("MULTIPLY", uv.outputs[0], ply), n.math("MULTIPLY", uv.outputs[1], 3.0))
        strand = n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", twist, math.pi)))
        return n.math("MULTIPLY_ADD", n.noise(38, 3), 0.5, strand), (0.78, 0.76, 0.80, 1), (1.07, 1.06, 1.05, 1), 0.2, 0.95, None

    return made(("yarn", ply), lambda: wool("yarn", height, 0.013, 0.6))


def cloth(weave=60.0):
    def height(n):
        uv = n.add("ShaderNodeSeparateXYZ", {0: n.attr("uvw").outputs["Vector"]})
        a, b = (n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", uv.outputs[k], weave))) for k in (0, 1))
        return n.math("MULTIPLY", a, b), (0.86, 0.85, 0.86, 1), (1.05, 1.05, 1.04, 1), 0.0, 0.6, None

    return made(("cloth", weave), lambda: wool("cloth", height, 0.012, 0.3))


def fibre(through=0.35):
    """Loose wool. Light goes a little way through it."""

    def build():
        n = Nodes("fibre")
        col = n.attr("col").outputs["Color"]
        n.nt.nodes.remove(n.shader)
        a = n.add("ShaderNodeBsdfDiffuse", {"Color": col})
        b = n.add("ShaderNodeBsdfTranslucent", {"Color": col})
        both = n.add("ShaderNodeMixShader", {0: through, 1: a.outputs[0], 2: b.outputs[0]})
        n.nt.links.new(both.outputs[0], n.nt.nodes["Material Output"].inputs["Surface"])
        return n.mat

    return made(("fibre", through), build)


def glow(colour, power=2.0):
    def build():
        n = Nodes("glow")
        n.set(n.shader, "Base Color", rgba(colour))
        n.set(n.shader, "Emission Color", rgba(colour))
        n.set(n.shader, "Emission Strength", power)
        n.set(n.shader, "Roughness", 0.35)
        return n.mat

    return made(("glow", colour, power), build)


def brass():
    def build():
        n = Nodes("brass")
        n.set(n.shader, "Base Color", rgba("#f0c877"))
        n.set(n.shader, "Metallic", 1.0)
        n.set(n.shader, "Roughness", n.math("MULTIPLY_ADD", n.noise(5, 4), 0.22, 0.10))
        n.set(n.shader, "Normal", n.bump(n.noise(22, 3), 0.004))
        return n.mat

    return made("brass", build)


def amber():
    """Cast resin: deep honey that lets the light through."""

    def build():
        n = Nodes("amber")
        n.set(n.shader, "Base Color", n.mix(n.step(n.noise(1.6, 3), 0.3, 0.7), rgba("#e8720a"), rgba("#ff9d1c")))
        n.set(n.shader, "Subsurface Weight", 0.75)
        n.set(n.shader, "Subsurface Radius", (1.0, 0.42, 0.08))
        n.set(n.shader, "Subsurface Scale", 0.55)
        n.set(n.shader, "Roughness", 0.10)
        n.set(n.shader, "Coat Weight", 0.8)
        n.set(n.shader, "Coat Roughness", 0.04)
        n.set(n.shader, "Emission Color", rgba("#ff8a10"))
        n.set(n.shader, "Emission Strength", 0.30)
        return n.mat

    return made("amber", build)


# ---------------------------------------------------------------- meshes
def thing(name, verts, quads, mat, col=None, uvw=None):
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, np.float32)
    quads = np.asarray(quads, np.int32).reshape(-1, 4)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", (np.arange(len(quads)) * 4).astype(np.int32))
    if col is not None:
        full = np.ones((len(verts), 4), np.float32)
        full[:, :3] = col
        me.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", full.ravel())
    if uvw is not None:
        me.attributes.new("uvw", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(uvw, np.float32).ravel())
    me.update(calc_edges=True)
    me.validate()
    me.shade_smooth()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid(nu, nv, wrap_u=False, wrap_v=False):
    """Quads over points in rows of nu, nv rows."""
    u, v = np.meshgrid(np.arange(nu if wrap_u else nu - 1), np.arange(nv if wrap_v else nv - 1))
    w, x = (v + 1) % nv, (u + 1) % nu
    return np.stack([v * nu + u, v * nu + x, w * nu + x, w * nu + u], -1).reshape(-1, 4)


def weld(v, q):
    _, first, back = np.unique(np.round(v / 1e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return v[first], back.ravel()[q]


def cube(nx, ny, nz):
    """The six faces of a cube from -1 to 1, cut fine."""
    vs, qs, at, n = [], [], 0, [nx, ny, nz]
    for axis, sign in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)):
        a, b = [(1, 2), (2, 0), (0, 1)][axis]
        g = np.stack(np.meshgrid(np.linspace(-1, 1, n[a]), np.linspace(-1, 1, n[b])), -1).reshape(-1, 2)
        p = np.zeros((len(g), 3))
        p[:, axis], p[:, a], p[:, b] = sign, g[:, 0], g[:, 1]
        q = grid(n[a], n[b])
        qs.append((q if sign > 0 else q[:, ::-1]) + at)
        vs.append(p)
        at += len(p)
    return np.concatenate(vs), np.concatenate(qs)


def rbox(size, r, step=0.045):
    """A box with round edges, its middle at zero."""
    h = np.asarray(size, float) / 2
    r = min(r, *(h - 1e-4))
    v, q = cube(*[max(5, int(2 * k / step) + 2) for k in h])
    # more points near the edges, where the round is
    v = np.sin(v * math.pi / 2) * 0.35 + v * 0.65
    p = v * h
    inner = np.clip(p, -(h - r), h - r)
    d = p - inner
    return weld(inner + d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None] * r, q)


def ball(radius, n=20):
    v, q = cube(n, n, n)
    v = np.tan(v * math.pi / 4)
    v /= np.linalg.norm(v, axis=1)[:, None]
    return weld(v * np.asarray(radius, float), q)


def lathe(profile, n=48):
    """Turns (radius, height) around z."""
    prof = np.asarray(profile, float)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = np.stack([np.outer(prof[:, 0], np.cos(a)), np.outer(prof[:, 0], np.sin(a)), np.repeat(prof[:, 1][:, None], n, 1)], -1)
    return v.reshape(-1, 3), grid(n, len(prof), wrap_u=True)


def round_turned(profile, r=0.06, n=48, step=0.05):
    """A turned shape with soft corners: the profile is rounded first, and closed at both ends."""
    p = [np.asarray(x, float) for x in profile]
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        k = min(r, la * 0.48, lc * 0.48)
        s, e = b + (a - b) / la * k, b + (c - b) / lc * k
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, 6)]
    out.append(p[-1])
    fine = [out[0]]
    for a, b in zip(out, out[1:]):
        m = max(1, int(np.linalg.norm(b - a) / step))
        fine += [a + (b - a) * i / m for i in range(1, m + 1)]
    return lathe([(max(x, 1e-4), z) for x, z in fine], n)


def curve(points, step):
    """Even steps along a soft line through the points."""
    p = np.asarray(points, float)
    if len(p) > 2:
        fine = np.linspace(0, len(p) - 1, len(p) * 14)
        i = np.clip(np.floor(fine).astype(int), 0, len(p) - 2)
        f = (fine - i)[:, None]
        q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
        p = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    at = np.linspace(0, s[-1], max(2, int(s[-1] / step) + 1))
    return np.stack([np.interp(at, s, p[:, k]) for k in range(3)], 1)


def tube(points, radius, sides=10, closed=False):
    """A rolled string along points: verts, quads and uvw (length, turn, 0)."""
    p = np.asarray(points, float)
    n = len(p)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    side = np.cross([0, 0, 1.0] if abs(t[0, 2]) < 0.9 else [1.0, 0, 0], t[0])
    s = []
    for i in range(n):
        side = side - t[i] * side.dot(t[i])
        side = side / max(np.linalg.norm(side), 1e-9)
        s.append(side)
    s = np.array(s)
    u = np.cross(t, s)
    r = np.broadcast_to(np.asarray(radius, float), (n,)).copy()
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    if not closed:
        # three short rings make a round end
        out, small = [0.95, 0.72, 0.36], [0.02, 0.66, 0.92]
        head = [p[0] - t[0] * r[0] * o for o in out]
        tail = [p[-1] + t[-1] * r[-1] * o for o in out[::-1]]
        p = np.vstack([head, p, tail])
        s, u = (np.vstack([[w[0]] * 3, w, [w[-1]] * 3]) for w in (s, u))
        r = np.concatenate([[r[0] * k for k in small], r, [r[-1] * k for k in small[::-1]]])
        along = np.concatenate([[along[0]] * 3, along, [along[-1]] * 3])
        n += 6
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    v = p[:, None] + r[:, None, None] * (s[:, None] * np.cos(a)[None, :, None] + u[:, None] * np.sin(a)[None, :, None])
    uvw = np.stack([np.repeat(along[:, None], sides, 1), np.repeat((a / (2 * math.pi))[None], n, 0), np.zeros((n, sides))], -1)
    return v.reshape(-1, 3), grid(sides, n, wrap_u=True, wrap_v=closed), uvw.reshape(-1, 3)


def join(parts):
    """Several shapes into one. The second item of each holds the quads."""
    at, out = 0, [[] for _ in parts[0]]
    for part in parts:
        for i, x in enumerate(part):
            out[i].append(x + at if i == 1 else x)
        at += len(part[0])
    return tuple(np.concatenate(o) for o in out)


# ---------------------------------------------------------------- shaping by hand
def normals(v, q):
    a, b, c, d = (v[q[:, k]] for k in range(4))
    face = np.cross(c - a, d - b)
    n = np.zeros_like(v)
    for k in range(4):
        np.add.at(n, q[:, k], face)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def hand(v, q, lump=0.02, freq=1.6, thumbs=6, deep=0.022, wide=0.17):
    """What a hand does to a neat shape: slow lumps and a few thumb dents."""
    v = v + noise3(v, freq, float(rng.uniform(0, 90))) * lump * 2
    n = normals(v, q)
    push = np.zeros(len(v))
    for i in rng.integers(0, len(v), thumbs):
        d = np.linalg.norm(v - v[i], axis=1) / (wide * rng.uniform(0.75, 1.25))
        facing = np.clip(n @ n[i], 0, 1)
        push += (-deep * np.exp(-((d / 0.62) ** 4)) + deep * 0.45 * np.exp(-(((d - 1.0) / 0.22) ** 2))) * facing
    return v + n * push[:, None]


def turn(v, faces=0.0, lift=0.0, roll=0.0):
    """Degrees: roll around x, then lift the front, then face around z."""
    v = np.asarray(v, float)
    r, l, f = map(math.radians, (roll, lift, faces))
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    y, z = y * math.cos(r) - z * math.sin(r), y * math.sin(r) + z * math.cos(r)
    x, z = x * math.cos(l) - z * math.sin(l), x * math.sin(l) + z * math.cos(l)
    x, y = x * math.cos(f) - y * math.sin(f), x * math.sin(f) + y * math.cos(f)
    return np.stack([x, y, z], 1)


class Piece:
    """A place on the set. Shapes are given in its own axes, x to the front."""

    def __init__(self, name, at=(0, 0, 0), faces=0.0, lean=(0.0, 0.0)):
        self.name, self.at, self.faces, self.lean = name, np.asarray(at, float), faces, lean

    def out(self, v):
        v = np.asarray(v, float)
        v = v + np.stack([v[:, 2] * self.lean[0], v[:, 2] * self.lean[1], np.zeros(len(v))], 1)
        return turn(v, self.faces) + self.at

    def put(self, shape, mat, at=(0, 0, 0), faces=0.0, lift=0.0, roll=0.0, by_hand=None, col=None, name=""):
        v, q = shape[0], shape[1]
        if by_hand is not None:
            v = hand(v, q, **by_hand)
        v = turn(v, faces, lift, roll) + np.asarray(at, float)
        return thing(f"{self.name} {name}".strip(), self.out(v), q, mat, col=col, uvw=shape[2] if len(shape) > 2 else None)

    def string(self, points, radius, mat, step=0.05, sides=10, col=None, closed=False, name="string", soft=True, lump=0.0):
        p = curve(points, step) if soft else np.asarray(points, float)
        r = radius * (1 + lump * 2 * noise(p, 4.0, float(rng.uniform(0, 50)))) if lump else radius
        return self.put(tube(p, r, sides, closed), mat, col=col, name=name)


# ---------------------------------------------------------------- loose fibres
def fibres(name, roots, dirs, lengths, cols, radius=0.0042, curl=0.5, points=5, mat=None, droop=0.0, seed=1):
    """One short bent hair for each root."""
    k = len(roots)
    r = np.random.default_rng(seed)
    d = dirs / np.maximum(np.linalg.norm(dirs, axis=1), 1e-9)[:, None]
    p = np.zeros((k, points, 3))
    p[:, 0] = roots
    side = r.normal(size=(k, 3))
    for i in range(1, points):
        d = d + side * curl / points + r.normal(size=(k, 3)) * curl * 0.35 / points
        d[:, 2] -= droop / points
        d /= np.linalg.norm(d, axis=1)[:, None]
        p[:, i] = p[:, i - 1] + d * (lengths / (points - 1))[:, None]
    data = bpy.data.hair_curves.new(name)
    data.add_curves([points] * k)
    data.points.foreach_set("position", p.astype(np.float32).ravel())
    if "radius" not in data.attributes:
        data.attributes.new("radius", "FLOAT", "POINT")
    taper = np.linspace(1, 0.35, points)[None] * np.broadcast_to(np.asarray(radius, float), (k,))[:, None]
    data.attributes["radius"].data.foreach_set("value", taper.astype(np.float32).ravel())
    full = np.ones((k, 4), np.float32)
    full[:, :3] = cols
    data.attributes.new("col", "FLOAT_COLOR", "CURVE").data.foreach_set("color", full.ravel())
    data.materials.append(mat or fibre())
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def fuzz(name, v, q, col, per_area=420, length=0.09, lie=0.75, radius=0.0042, curl=0.9, keep=None, seed=3, tint=0.10):
    """Wool that stands a little out of a felt mesh, given in world axes."""
    r = np.random.default_rng(seed)
    a, b, c, d = (v[q[:, k]] for k in range(4))
    nrm = np.cross(c - a, d - b)
    w = np.linalg.norm(nrm, axis=1) / 2 * (keep((a + b + c + d) / 4) if keep else 1.0)
    count = int(w.sum() * per_area)
    if count == 0:
        return None
    pick = r.choice(len(q), count, p=w / w.sum())
    s, t = r.random((2, count, 1))
    root = (a[pick] * (1 - s) + b[pick] * s) * (1 - t) + (d[pick] * (1 - s) + c[pick] * s) * t
    n = nrm[pick] / np.maximum(np.linalg.norm(nrm[pick], axis=1), 1e-12)[:, None]
    flat = r.normal(size=(count, 3))
    flat -= n * np.einsum("ij,ij->i", flat, n)[:, None]
    flat /= np.linalg.norm(flat, axis=1)[:, None]
    up = (1 - lie) * r.uniform(0.2, 1.3, (count, 1))
    colour = np.broadcast_to(col, (len(v), 3))[q[pick, 0]] * (1 + r.normal(size=(count, 1)) * tint) * (1 + r.normal(size=(count, 3)) * tint * 0.35)
    lengths = length * r.gamma(5.0, 0.2, count)
    return fibres(name, root - n * 0.004, flat * lie + n * up, lengths, np.clip(colour, 0, 1), radius, curl, seed=seed + 1)
