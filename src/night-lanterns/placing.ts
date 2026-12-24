import { Euler, Matrix4, Quaternion, Vector3 } from 'three';
import type { Range } from '../../town/layout.ts';
import type { Place } from '../../town/placing.ts';

const DEGREE = Math.PI / 180;

/** The layout has z up, and three.js has y up. */
export const inScene = ([x, y, z]: readonly [number, number, number]): Vector3 => new Vector3(x, z, -y);

export function matrixOf({ at, faces, lift, roll, length = 1 }: Place, into = new Matrix4()): Matrix4 {
  const turn = new Quaternion().setFromEuler(new Euler(roll * DEGREE, faces * DEGREE, lift * DEGREE, 'YZX'));
  return into.compose(inScene(at), turn, new Vector3(length, 1, 1));
}

/** How far a piece throws its light, in metres from its own zero. */
export interface Pool {
  readonly x: Range;
  readonly y: Range;
}

type Flat = readonly [x: number, y: number];
export interface OnGround {
  readonly corner: Flat;
  readonly along: Flat;
  readonly across: Flat;
}

/** Where the picture of a piece's light lies on the ground, in the layout's metres. */
export function onGround({ at, faces, lift }: Place, { x, y }: Pool): OnGround {
  const [cos, sin] = [Math.cos(faces * DEGREE), Math.sin(faces * DEGREE)];
  const reach = Math.cos(lift * DEGREE);
  const turned = (a: number, b: number): Flat => [a * reach * cos - b * sin, a * reach * sin + b * cos];
  const [dx, dy] = turned(x[0], y[0]);
  return {
    corner: [at[0] + dx, at[1] + dy],
    along: turned(x[1] - x[0], 0),
    across: turned(0, y[1] - y[0]),
  };
}
