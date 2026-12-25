import {
  BufferAttribute,
  type BufferGeometry,
  CustomBlending,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  OneFactor,
  OneMinusSrcAlphaFactor,
  OneMinusSrcColorFactor,
  PlaneGeometry,
  Vector3,
} from 'three';
import type { Point } from '../rules/town.ts';
import type { Glow } from './crash.ts';

/** Light over a picture: it adds up and never burns out. */
export const LIGHTENS = {
  blending: CustomBlending,
  blendSrc: OneFactor,
  blendDst: OneMinusSrcColorFactor,
  transparent: true,
  depthWrite: false,
} as const;

/** Paint that also glows: `alpha` says how much of the picture under it is covered. */
export const COVERS = { ...LIGHTENS, blendDst: OneMinusSrcAlphaFactor } as const;

const swapped = ([x = 0, y = 0, z = 0]: readonly number[]): Point => [x, z, -y];

/** One square of two by two for each instance, with numbers of its own. */
export function squares(instances: number, extra: Readonly<Record<string, number>>): InstancedBufferGeometry {
  const shape = new InstancedBufferGeometry();
  const plane = new PlaneGeometry(2, 2);
  shape.index = plane.index;
  shape.setAttribute('position', plane.getAttribute('position'));
  shape.instanceCount = instances;
  for (const [name, size] of Object.entries(extra))
    shape.setAttribute(name, new InstancedBufferAttribute(new Float32Array(instances * size), size));
  return shape;
}

export function put(shape: BufferGeometry, name: string, at: number, values: readonly number[]): void {
  const attribute = shape.getAttribute(name) as BufferAttribute;
  attribute.array.set(values, at * attribute.itemSize);
  attribute.needsUpdate = true;
}

export const halos = (count: number): InstancedBufferGeometry =>
  squares(count, { centre: 4, tint: 4, shape: 4 });

/** How far a halo is drawn nearer to the eye than its lamp, in metres. */
export const standsOff = (halfWide: number): number => 0.12 + halfWide;

/** `piece` is the number of the piece that the glow hangs on. */
export function putHalo(
  shape: BufferGeometry,
  at: number,
  piece: number,
  { place, size, turn, streak, rgb, strength, off = 0.12 }: Glow,
): void {
  put(shape, 'centre', at, [...swapped(place), piece]);
  put(shape, 'tint', at, [...rgb.map((part) => part * strength), off]);
  put(shape, 'shape', at, [...size, turn, streak ? 1 : 0]);
}

export interface Beam {
  readonly piece: string;
  readonly at: readonly number[];
  readonly to: readonly number[];
  /** Its length, and its radius at both ends. */
  readonly shape: readonly number[];
  readonly rgb: readonly number[];
  readonly strength: number;
}

/** Cones of lit mist. */
export function beams(all: readonly Beam[], indexOf: (piece: string) => number): InstancedBufferGeometry {
  const [rows, seams] = [12, 28];
  const points: number[] = [];
  const faces: number[] = [];
  for (let i = 0; i <= rows; i++)
    for (let j = 0; j <= seams; j++) {
      const a = (j / seams) * 2 * Math.PI;
      points.push(i / rows, Math.cos(a), Math.sin(a));
      const at = i * (seams + 1) + j;
      if (i < rows && j < seams)
        faces.push(at, at + 1, at + seams + 1, at + 1, at + seams + 2, at + seams + 1);
    }
  const shape = squares(all.length, { start: 4, way: 4, shape: 4, tint: 3 });
  shape.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
  shape.setIndex(faces);
  all.forEach(({ piece, at, to, shape: long, rgb, strength }, i) => {
    const [from, way] = [new Vector3(...swapped(at)), new Vector3(...swapped(to))];
    put(shape, 'start', i, [...from.toArray(), indexOf(piece)]);
    put(shape, 'way', i, [...way.sub(from).normalize().toArray(), strength]);
    put(shape, 'shape', i, [...long, 0]);
    put(shape, 'tint', i, rgb);
  });
  return shape;
}
