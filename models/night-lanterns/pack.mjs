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
const VIEWS = ['phone', 'sideways', 'desktop'];

/** Each camera has these pictures of its own. */
const SEEN = {
  still: { quality: 90 },
  paint: { quality: 84 },
  wet: { quality: 74, alphaQuality: 60 },
  sea: { quality: 74, half: true },
  veil: { quality: 80, half: true },
  bakery: { quality: 80 },
  station: { quality: 80 },
  'harbour-light': { quality: 80 },
};
const SHARED = {
  pools: { quality: 90, alphaQuality: 90 },
  field: { quality: 90 },
  'field-houses': { quality: 90 },
  round: { quality: 90 },
};
async function shrink(name, { half, ...options }) {
  const picture = sharp(from(`${name}.png`));
  const { width } = await picture.metadata();
  await picture
    .resize({ width: half ? Math.round(width / 2) : width })
    .webp({ effort: 6, smartSubsample: true, ...options })
    .toFile(`${out}/${name}.webp`);
}
for (const view of VIEWS) {
  mkdirSync(`${out}/${view}`, { recursive: true });
  for (const [name, options] of Object.entries(SEEN)) await shrink(`${view}/${name}`, options);
}
for (const [name, options] of Object.entries(SHARED)) await shrink(name, options);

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
for (const [name, extras] of Object.entries({
  still: [],
  feet: ['kind'],
  pieces: ['paint', 'light', 'kind'],
})) {
  const shape = doc
    .createPrimitive()
    .setAttribute(
      'POSITION',
      attribute('position', 'VEC3', numbers(`${name}.position`, Float32Array), false),
    );
  // the feet are only ever seen as an edge of light
  if (name !== 'feet')
    shape.setAttribute('NORMAL', attribute('normal', 'VEC3', numbers(`${name}.normal`, Float32Array), false));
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
const read = (path) => JSON.parse(readFileSync(path, 'utf8'));
const views = Object.fromEntries(VIEWS.map((view) => [view, read(from(`${view}/settings.json`))]));
const night = { light: read(at('light.json')), ...read(from('settings.json')), views };
writeFileSync(`${out}/night.json`, `${JSON.stringify(night, short, 1)}\n`);

const weigh = (names) => names.reduce((sum, name) => sum + statSync(`${out}/${name}`).size, 0) / 1024;
const shared = weigh([...Object.keys(SHARED).map((name) => `${name}.webp`), 'town.glb', 'night.json']);
console.log('for every camera'.padEnd(20), `${shared.toFixed(0)} KB`);
for (const view of VIEWS) {
  const own = weigh(Object.keys(SEEN).map((name) => `${view}/${name}.webp`));
  console.log(view.padEnd(20), `${own.toFixed(0)} KB, ${(own + shared).toFixed(0)} KB in all`);
}
