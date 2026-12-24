// Packs the shapes that town.py wrote into the one file the page loads. node looks/white-paper/pack.mjs
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';

const at = (path) => fileURLToPath(new URL(path, import.meta.url));
/** The only thing that is not paper is round, so it alone needs normals. The page works out flat ones by itself. */
const ROUND = ['screw'];

const raw = readFileSync(at('../../models/out/white-paper.bin'));
const long = raw.readUInt32LE(0);
const pieces = Object.entries(JSON.parse(raw.toString('utf8', 4, 4 + long)));

const doc = new Document();
const buffer = doc.createBuffer();
const scene = doc.createScene('town');
let from = 4 + long;
const floats = (count) => {
  const bytes = raw.subarray(from, from + count * 4);
  from += count * 4;
  return new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length));
};
for (const [name, triangles] of pieces) {
  const places = floats(triangles * 9);
  const normals = floats(triangles * 9);
  const papers = Uint8Array.from(raw.subarray(from, from + triangles).toString('latin1'), (c) =>
    c.charCodeAt(0),
  );
  from += triangles;
  const own = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer);
  const shape = doc
    .createPrimitive()
    .setAttribute('POSITION', own('VEC3', places))
    .setAttribute(
      '_PAPER',
      own(
        'SCALAR',
        Uint8Array.from({ length: triangles * 3 }, (_, i) => papers[Math.floor(i / 3)]),
      ),
    );
  if (ROUND.includes(name)) shape.setAttribute('NORMAL', own('VEC3', normals));
  scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(shape)));
}

await MeshoptEncoder.ready;
await doc.transform(
  weld(),
  quantize({ quantizePosition: 16, quantizeNormal: 8, pattern: /^(POSITION|NORMAL)$/ }),
  reorder({ encoder: MeshoptEncoder }),
);
doc
  .createExtension(EXTMeshoptCompression)
  .setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const glb = await io.writeBinary(doc);
mkdirSync(at('../../src/white-paper/assets'), { recursive: true });
writeFileSync(at('../../src/white-paper/assets/town.glb'), glb);
console.log(
  `town.glb ${(glb.length / 1024).toFixed(0)} KB, ${pieces.reduce((n, [, t]) => n + t, 0)} triangles`,
);
