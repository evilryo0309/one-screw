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
import bakery from './assets/bakery.webp?url';
import field from './assets/field.webp?url';
import fieldHouses from './assets/field-houses.webp?url';
import harbourLight from './assets/harbour-light.webp?url';
import paint from './assets/paint.webp?url';
import pools from './assets/pools.webp?url';
import round from './assets/round.webp?url';
import sea from './assets/sea.webp?url';
import station from './assets/station.webp?url';
import still from './assets/still.webp?url';
import town from './assets/town.glb?url';
import veil from './assets/veil.webp?url';
import wet from './assets/wet.webp?url';
import type { House } from './houses.ts';

const PICTURES = { still, paint, wet, sea, veil, pools, field, fieldHouses, round };
export interface Assets {
  readonly pictures: Readonly<Record<keyof typeof PICTURES, Texture>>;
  readonly houses: Readonly<Record<House, Texture>>;
  readonly still: Mesh;
  readonly pieces: Mesh;
  readonly ripple: Texture;
}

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
  const loader = new TextureLoader();
  const load = async (url: string): Promise<Texture> => {
    const texture = await loader.loadAsync(url);
    texture.minFilter = LinearFilter;
    texture.generateMipmaps = false;
    return texture;
  };
  const all = async <Name extends string>(urls: Record<Name, string>): Promise<Record<Name, Texture>> =>
    Object.fromEntries(
      await Promise.all(
        Object.entries<string>(urls).map(async ([name, url]) => [name, await load(url)] as const),
      ),
    ) as Record<Name, Texture>;
  const [pictures, houses, { scene }] = await Promise.all([
    all(PICTURES),
    all<House>({ bakery, station, 'harbour light': harbourLight }),
    new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(town),
  ]);
  scene.updateMatrixWorld();
  const mesh = (name: string): Mesh => {
    const found = scene.getObjectByName(name) as Mesh | undefined;
    if (!found?.isMesh) throw new Error(`there is no ${name} in the town`);
    return found;
  };
  return { pictures, houses, still: mesh('still'), pieces: mesh('pieces'), ripple: rippleOf(128) };
}
