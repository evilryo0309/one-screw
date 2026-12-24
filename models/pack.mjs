// Puts the baked meshes and pictures into the files the page loads. node models/pack.mjs
import { mkdirSync, statSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from '@gltf-transform/extensions';
import {
  dedup,
  mergeDocuments,
  prune,
  quantize,
  reorder,
  unpartition,
  weld,
} from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

const at = (path) => fileURLToPath(new URL(path, import.meta.url));
const out = at('../src/page/assets');
mkdirSync(out, { recursive: true });
await MeshoptEncoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder });

const webp = (name, width, options) =>
  sharp(at(`out/${name}.png`))
    .resize({ width })
    .removeAlpha()
    .webp({ effort: 6, smartSubsample: true, ...options })
    .toBuffer();

const doc = new Document();
doc.createBuffer();
const scene = doc.createScene('town');
doc.createExtension(EXTTextureWebP).setRequired(true);
const sizes = {};
for (const [group, widths] of Object.entries({
  ground: { colour: 2560, metal: 1024, normal: 1280, light: 1024 },
  fixed: { colour: 2048, metal: 1024, normal: 1024, light: 1024 },
  moving: { colour: 2048, metal: 1024, normal: 1024, light: 1024 },
})) {
  const source = await io.read(at(`out/${group}.glb`));
  mergeDocuments(doc, source);
  const picture = async (kind, options) => {
    const image = await webp(`${group}-${kind}`, widths[kind], options);
    sizes[`${group} ${kind}`] = image.length;
    return doc.createTexture(`${group} ${kind}`).setMimeType('image/webp').setImage(image);
  };
  const material = doc
    .createMaterial(group)
    .setBaseColorTexture(await picture('colour', { quality: 82 }))
    .setMetallicRoughnessTexture(await picture('metal', { quality: 60 }))
    .setNormalTexture(await picture('normal', { quality: 82 }))
    .setOcclusionTexture(await picture('light', { quality: 82 }))
    .setRoughnessFactor(1)
    .setMetallicFactor(1);
  for (const other of doc
    .getRoot()
    .listScenes()
    .filter((s) => s !== scene)) {
    for (const node of other.listChildren()) {
      scene.addChild(node);
      for (const prim of node.getMesh()?.listPrimitives() ?? []) prim.setMaterial(material);
    }
    other.dispose();
  }
}
await doc.transform(
  unpartition(),
  dedup(),
  weld(),
  quantize({ quantizePosition: 14, quantizeTexcoord: 13, quantizeNormal: 10 }),
  reorder({ encoder: MeshoptEncoder }),
  prune(),
);
doc
  .createExtension(EXTMeshoptCompression)
  .setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
const glb = await io.writeBinary(doc);
writeFileSync(`${out}/town.glb`, glb);
writeFileSync(`${out}/table-light.webp`, await webp('table-light', 512, { quality: 88 }));
writeFileSync(`${out}/wood.webp`, await webp('wood', 2048, { quality: 78 }));
writeFileSync(`${out}/room.webp`, await webp('room', 512, { quality: 90 }));

const kb = (bytes) => `${(bytes / 1024).toFixed(0)} KB`;
for (const [name, bytes] of Object.entries(sizes)) console.log(name.padEnd(16), kb(bytes));
for (const name of ['town.glb', 'table-light.webp', 'wood.webp', 'room.webp'])
  console.log(name.padEnd(16), kb(statSync(`${out}/${name}`).size));
