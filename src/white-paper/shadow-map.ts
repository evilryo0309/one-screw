import { Matrix4, Vector3 } from 'three';

/** Half of the sun's width in the sky. A little more than the real one, as in the drawn pictures. */
const SUN = (0.45 * Math.PI) / 180;
/** The lowest and the highest place that throws or takes a shadow. */
export const LOW = -0.7;
export const HIGH = 4.8;

/** How far on the page half of the sun's width reaches for each metre up: away from the sun, and across. */
export const sunReach = (sun: Vector3): readonly [number, number] => [SUN / sun.z ** 2, SUN / sun.z];

/** Where each place of the town lies in the picture that the sun sees. */
export interface ShadowMap {
  /** To the map's clip space. Nearer to the sun is in front. */
  readonly matrix: Matrix4;
  /** Half of a shadow's soft edge on the page, away from the sun and across, for each metre that the blocker is up. */
  readonly along: Vector3;
  readonly across: Vector3;
  /** How much the depth changes for each metre up along a ray of sun. */
  readonly rise: number;
}

/** Everything is in widths of the map, as a picture is read: a step of 1 goes from edge to edge. */
function measured(matrix: Matrix4, sun: Vector3): ShadowMap {
  const place = (x: number, y: number, z = 0): Vector3 =>
    new Vector3(x, y, z).applyMatrix4(matrix).multiplyScalar(0.5);
  const flat = Math.hypot(sun.x, sun.y);
  const [ux, uy] = [sun.x / flat, sun.y / flat];
  const [far, wide] = sunReach(sun);
  const middle = place(0, 0);
  return {
    matrix,
    along: place(ux * far, uy * far).sub(middle),
    across: place(-uy * wide, ux * wide).sub(middle),
    rise: place(sun.x / sun.z, sun.y / sun.z, 1).z - middle.z,
  };
}

/**
 * A map that lies on the page and is seen by the reader's own camera. Every place slides down its ray of sun to the
 * page, and from there to the screen. So a pixel of the map is a pixel of the page, and it stays there while the sun turns.
 */
export function pageMap(onScreen: Matrix4, sun: Vector3, [wide, high]: readonly [number, number]): ShadowMap {
  const [sx, sy] = [sun.x / sun.z, sun.y / sun.z];
  const slide = new Matrix4().set(1, 0, -sx, 0, 0, 1, -sy, 0, 0, 0, 0, 0, 0, 0, 0, 1);
  const matrix = new Matrix4().multiplyMatrices(onScreen, slide);
  const e = matrix.elements as number[];
  const away = e[15] ?? 1;
  const by = (-1.8 * away) / (HIGH - LOW);
  const base = 0.9 - (by * LOW) / away;
  for (let column = 0; column < 4; column++) {
    const [x = 0, y = 0, , w = 0] = e.slice(column * 4, column * 4 + 4);
    e[column * 4] = x / wide;
    e[column * 4 + 1] = y / high;
    e[column * 4 + 2] = base * w + (column === 2 ? by : 0);
  }
  return measured(matrix, sun);
}
