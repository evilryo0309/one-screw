// Puts what bake.py made into the files that the page loads. node models/night-lanterns/pack.mjs
import { mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

const at = (path) => fileURLToPath(new URL(path, import.meta.url));
const from = (name) => at(`../out/night-lanterns/${name}`);
const out = at('../../src/night-lanterns/assets');
mkdirSync(out, { recursive: true });

const PICTURES = {
  still: { quality: 90 },
  paint: { quality: 84 },
  wet: { quality: 74, alphaQuality: 60 },
  sea: { quality: 74, half: true },
  veil: { quality: 80, half: true },
  bakery: { quality: 80 },
  station: { quality: 80 },
  'harbour-light': { quality: 80 },
  pools: { quality: 90, alphaQuality: 90 },
  field: { quality: 90 },
  'field-houses': { quality: 90 },
  round: { quality: 90 },
};
for (const [name, { half, ...options }] of Object.entries(PICTURES)) {
  const picture = sharp(from(`${name}.png`));
  const { width } = await picture.metadata();
  await picture
    .resize({ width: half ? width / 2 : width })
    .webp({ effort: 6, smartSubsample: true, ...options })
    .toFile(`${out}/${name}.webp`);
}

await MeshoptEncoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = new Document();
const buffer = doc.createBuffer();
const scene = doc.createScene('town');
const numbers = (name, Kind) => {
  const { buffer: bytes, byteOffset, length } = readFileSync(from(`${name}.bin`));
  return new Kind(bytes.slice(byteOffset, byteOffset + length));
};
const attribute = (name, type, values, normalized) =>
  doc.createAccessor(name).setType(type).setArray(values).setNormalized(normalized).setBuffer(buffer);
for (const [name, extras] of Object.entries({ still: [], pieces: ['paint', 'light', 'kind'] })) {
  const shape = doc
    .createPrimitive()
    .setAttribute('POSITION', attribute('position', 'VEC3', numbers(`${name}.position`, Float32Array), false))
    .setAttribute('NORMAL', attribute('normal', 'VEC3', numbers(`${name}.normal`, Float32Array), false));
  for (const extra of extras)
    shape.setAttribute(
      `_${extra.toUpperCase()}`,
      attribute(extra, 'VEC4', numbers(`${name}.${extra}`, Uint8Array), true),
    );
  scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(shape)));
}
await doc.transform(
  weld(),
  quantize({ quantizePosition: 13, quantizeNormal: 8 }),
  reorder({ encoder: MeshoptEncoder }),
);
doc
  .createExtension(EXTMeshoptCompression)
  .setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
writeFileSync(`${out}/town.glb`, await io.writeBinary(doc));

const short = (_, value) => (typeof value === 'number' ? Number(value.toFixed(4)) : value);
const settings = JSON.parse(readFileSync(from('settings.json'), 'utf8'));
const light = JSON.parse(readFileSync(at('light.json'), 'utf8'));
writeFileSync(`${out}/night.json`, `${JSON.stringify({ light, ...settings }, short, 1)}\n`);

let all = 0;
for (const name of [...Object.keys(PICTURES).map((each) => `${each}.webp`), 'town.glb', 'night.json']) {
  const { size } = statSync(`${out}/${name}`);
  all += size;
  console.log(name.padEnd(20), `${(size / 1024).toFixed(0)} KB`);
}
console.log('all'.padEnd(20), `${(all / 1024).toFixed(0)} KB`);
