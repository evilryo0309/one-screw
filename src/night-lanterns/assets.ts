import {
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  type Mesh,
  RepeatWrapping,
  RGFormat,
  type Texture,
  TextureLoader,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import town from './assets/town.glb?url';
import type { ViewName } from './framing.ts';

const URLS = import.meta.glob<string>('./assets/**/*.webp', {
  eager: true,
  query: '?url',
  import: 'default',
});
const SEEN = ['still', 'paint', 'wet', 'sea', 'veil', 'bakery', 'station', 'harbour-light'] as const;
const SHARED = ['pools', 'field', 'field-houses', 'round'] as const;

/** What was baked from one camera. */
export type Seen = Readonly<Record<(typeof SEEN)[number], Texture>>;
export interface Assets {
  readonly pictures: Readonly<Record<(typeof SHARED)[number], Texture>>;
  readonly still: Mesh;
  readonly pieces: Mesh;
  readonly feet: Mesh;
  readonly ripple: Texture;
}

const loader = new TextureLoader();
async function load(name: string): Promise<Texture> {
  const url = URLS[`./assets/${name}.webp`];
  if (!url) throw new Error(`there is no picture ${name}`);
  const texture = await loader.loadAsync(url);
  texture.minFilter = LinearFilter;
  texture.generateMipmaps = false;
  return texture;
}
async function all<Name extends string>(names: readonly Name[], folder = ''): Promise<Record<Name, Texture>> {
  const loaded = await Promise.all(names.map(async (name) => [name, await load(folder + name)] as const));
  return Object.fromEntries(loaded) as Record<Name, Texture>;
}

export const loadSeen = (view: ViewName): Promise<Seen> => all(SEEN, `${view}/`);

/** The slope of a small sea that repeats, as two numbers from 0 to 1 round a half. */
function rippleOf(size: number): Texture {
  const waves = Array.from({ length: 14 }, (_, i) => {
    const angle = i * 2.399963;
    const steps = 1 + (i % 5);
    return { x: Math.round(Math.cos(angle) * steps), y: Math.round(Math.sin(angle) * steps), at: i * 1.7 };
  }).filter(({ x, y }) => x || y);
  const values = new Uint8Array(size * size * 2);
  for (let v = 0; v < size; v++)
    for (let u = 0; u < size; u++) {
      let [dx, dy] = [0, 0];
      for (const { x, y, at } of waves) {
        const slope = Math.cos(((x * u + y * v) / size) * 2 * Math.PI + at) / waves.length;
        const long = Math.hypot(x, y);
        dx += (slope * x) / long;
        dy += (slope * y) / long;
      }
      values.set([128 + dx * 300, 128 + dy * 300], (v * size + u) * 2);
    }
  const texture = new DataTexture(values, size, size, RGFormat);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

export async function loadAssets(): Promise<Assets> {
  const [pictures, { scene }] = await Promise.all([
    all(SHARED),
    new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(town),
  ]);
  scene.updateMatrixWorld();
  const mesh = (name: string): Mesh => {
    const found = scene.getObjectByName(name) as Mesh | undefined;
    if (!found?.isMesh) throw new Error(`there is no ${name} in the town`);
    return found;
  };
  return {
    pictures,
    still: mesh('still'),
    pieces: mesh('pieces'),
    feet: mesh('feet'),
    ripple: rippleOf(128),
  };
}
