import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  type Mesh,
  RepeatWrapping,
  RGBAFormat,
  Vector3,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import townUrl from './assets/town.glb?url';

/** The highest triangles first. The camera looks down, so what they cover is not lit for nothing. */
export function highFirst(geometry: BufferGeometry): BufferGeometry {
  const { index } = geometry;
  if (!index) throw new Error('a shape without an index');
  const places = geometry.getAttribute('position');
  const high = (corner: number): number => places.getZ(index.getX(corner));
  const order = Array.from({ length: index.count / 3 }, (_, i) => {
    const top = Math.max(high(i * 3), high(i * 3 + 1), high(i * 3 + 2));
    return { i, step: Math.round(top / 0.02) };
  }).sort((a, b) => b.step - a.step);
  const sorted = index.array.slice();
  for (const [to, { i }] of order.entries())
    for (const k of [0, 1, 2]) sorted[to * 3 + k] = index.getX(i * 3 + k);
  return geometry.setIndex(new BufferAttribute(sorted, 1));
}

/** Plain numbers in metres, so that every piece can be drawn by the same shader. */
function unpacked(mesh: Mesh): BufferGeometry {
  const { position, normal, _paper } = mesh.geometry.attributes;
  if (!position || !_paper) throw new Error(`${mesh.name} has no paper`);
  mesh.updateWorldMatrix(true, false);
  const places = new Float32Array(position.count * 3);
  const papers = new Uint8Array(position.count);
  const at = new Vector3();
  for (let i = 0; i < position.count; i++) {
    at.fromBufferAttribute(position, i)
      .applyMatrix4(mesh.matrixWorld)
      .toArray(places, i * 3);
    papers[i] = Math.round(_paper.getX(i));
  }
  const geometry = new BufferGeometry()
    .setAttribute('position', new BufferAttribute(places, 3))
    .setAttribute('paper', new BufferAttribute(papers, 1))
    .setIndex(mesh.geometry.index);
  if (normal) geometry.setAttribute('normal', normal);
  return geometry;
}

export async function loadShapes(): Promise<ReadonlyMap<string, BufferGeometry>> {
  const town = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(townUrl);
  const shapes = new Map<string, BufferGeometry>();
  town.scene.traverse((node) => {
    if ((node as Mesh).isMesh) shapes.set(node.name, unpacked(node as Mesh));
  });
  return shapes;
}

const SIDE = 256;
const FIBRES = 420;

/** The tooth of the card: slopes of a small bumpy tile. The same every time. */
export function toothOfCard(): DataTexture {
  let state = 11;
  const next = (): number => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
  const heights = new Float32Array(SIDE * SIDE);
  for (const [cells, weight] of [
    [16, 1.4],
    [64, 1],
    [128, 0.7],
  ] as const) {
    const grid = Float32Array.from({ length: cells * cells }, next);
    const at = (x: number, y: number): number => grid[(y % cells) * cells + (x % cells)] ?? 0;
    for (let i = 0; i < heights.length; i++) {
      const [x, y] = [((i % SIDE) / SIDE) * cells, (Math.floor(i / SIDE) / SIDE) * cells];
      const [ix, iy] = [Math.floor(x), Math.floor(y)];
      const [u, v] = [x - ix, y - iy].map((t) => t * t * (3 - 2 * t)) as [number, number];
      const low = at(ix, iy) * (1 - u) + at(ix + 1, iy) * u;
      const high = at(ix, iy + 1) * (1 - u) + at(ix + 1, iy + 1) * u;
      heights[i] = (heights[i] ?? 0) + (low * (1 - v) + high * v) * weight;
    }
  }
  const height = (x: number, y: number): number => heights[(y % SIDE) * SIDE + (x % SIDE)] ?? 0;
  const slopes = new Uint8Array(SIDE * SIDE * 4);
  for (let i = 0; i < SIDE * SIDE; i++) {
    const [x, y] = [i % SIDE, Math.floor(i / SIDE)];
    slopes[i * 4] = 128 + (height(x + 1, y) - height(x, y)) * 160;
    slopes[i * 4 + 1] = 128 + (height(x, y + 1) - height(x, y)) * 160;
  }
  // the movers are cut from a rougher card, with fibres in it
  for (let i = 0; i < FIBRES; i++) {
    const [x, y, turn, long, dark] = [
      next() * SIDE,
      next() * SIDE,
      next() * Math.PI,
      2 + next() * 5,
      90 + next() * 165,
    ];
    for (let far = 0; far < long; far += 0.5) {
      const [px, py] = [
        Math.floor(x + far * Math.cos(turn)) % SIDE,
        Math.floor(y + far * Math.sin(turn)) % SIDE,
      ];
      slopes[(((py + SIDE) % SIDE) * SIDE + ((px + SIDE) % SIDE)) * 4 + 2] = dark;
    }
  }
  const texture = new DataTexture(slopes, SIDE, SIDE, RGBAFormat);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}
