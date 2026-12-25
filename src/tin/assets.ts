import {
  ClampToEdgeWrapping,
  DataTexture,
  EquirectangularReflectionMapping,
  FloatType,
  LinearFilter,
  type Mesh,
  type MeshStandardMaterial,
  PMREMGenerator,
  RepeatWrapping,
  RGBAFormat,
  SRGBColorSpace,
  type Texture,
  TextureLoader,
  type WebGLRenderer,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { type GLTF, GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import roomUrl from './assets/room.webp?url';
import tableLightUrl from './assets/table-light.webp?url';
import townUrl from './assets/town.glb?url';
import woodUrl from './assets/wood.webp?url';

/** room.BRIGHTEST in models/room.py: the room's picture holds square roots of light, up to this much. */
const ROOM_BRIGHTEST = 9;

export type BakedMesh = Mesh & { material: MeshStandardMaterial };

export interface Assets {
  readonly models: ReadonlyMap<string, BakedMesh>;
  readonly tableLight: Texture;
  readonly wood: Texture;
  readonly room: Texture;
}

function roomLight(picture: Texture, renderer: WebGLRenderer): Texture {
  const image = picture.image as HTMLImageElement;
  const { width, height } = image;
  const canvas = new OffscreenCanvas(width, height);
  const context = canvas.getContext('2d');
  if (!context) throw new Error('this browser cannot read a picture');
  context.scale(1, -1);
  context.drawImage(image, 0, -height);
  const values = Float32Array.from(context.getImageData(0, 0, width, height).data, (byte, i) =>
    i % 4 === 3 ? 1 : (byte / 255) ** 2 * ROOM_BRIGHTEST,
  );
  const long = new DataTexture(
    values,
    width,
    height,
    RGBAFormat,
    FloatType,
    EquirectangularReflectionMapping,
  );
  long.minFilter = long.magFilter = LinearFilter;
  long.needsUpdate = true;
  const generator = new PMREMGenerator(renderer);
  const { texture } = generator.fromEquirectangular(long);
  generator.dispose();
  long.dispose();
  picture.dispose();
  return texture;
}

type Files = readonly [town: GLTF, tableLight: Texture, wood: Texture, room: Texture];

export function fetchFiles(): Promise<Files> {
  const pictures = new TextureLoader();
  return Promise.all([
    new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(townUrl),
    pictures.loadAsync(tableLightUrl),
    pictures.loadAsync(woodUrl),
    pictures.loadAsync(roomUrl),
  ]);
}

export function assetsOf([town, tableLight, wood, room]: Files, renderer: WebGLRenderer): Assets {
  const models = new Map<string, BakedMesh>();
  town.scene.traverse((node) => {
    if ((node as Mesh).isMesh) models.set(node.name, node as BakedMesh);
  });
  tableLight.wrapS = tableLight.wrapT = ClampToEdgeWrapping;
  wood.colorSpace = SRGBColorSpace;
  wood.wrapS = RepeatWrapping;
  return { models, tableLight, wood, room: roomLight(room, renderer) };
}
