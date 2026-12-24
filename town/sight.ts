import type { Point } from '../src/rules/town.ts';
import type { Box } from './boxes.ts';
import type { Range, View } from './layout.ts';
import { project, rayAt } from './tap.ts';

export interface Seen {
  /** How much of the thing's own picture on the screen nothing else covers, from 0 to 1. */
  readonly share: number;
  /** The side of a square, in pixels, that is as large as the piece of it that can be seen. */
  readonly side: number;
}

type Matrix = readonly [Point, Point, Point];

/** The box's own three axes. A box is rolled round x, then lifted at the nose, then turned on the ground. */
function axesOf({ faces, lift, roll }: Box): Matrix {
  const [turn, up, over] = [faces, lift, roll].map((v) => (v * Math.PI) / 180) as [number, number, number];
  const [ct, st, cu, su] = [Math.cos(turn), Math.sin(turn), Math.cos(up), Math.sin(up)];
  const [co, so] = [Math.cos(over), Math.sin(over)];
  return [
    [ct * cu, st * cu, su],
    [-st * co - ct * su * so, ct * co - st * su * so, cu * so],
    [st * so - ct * su * co, -ct * so - st * su * co, cu * co],
  ];
}

const dot = (a: Point, b: Point): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** How far along a ray from the camera a box begins. Infinity where the ray misses it. */
function meets(box: Box, camera: Point): (ray: Point) => number {
  const axes = axesOf(box);
  const from: Point = [camera[0] - box.at[0], camera[1] - box.at[1], camera[2] - box.at[2]];
  const slabs = [box.x, box.y, box.z].map(([low, high], i) => {
    const axis = axes[i] as Point;
    const start = dot(from, axis);
    return { axis, low: low - start, high: high - start };
  });
  return (ray) => {
    let [enter, leave] = [0, Number.POSITIVE_INFINITY];
    for (const { axis, low, high } of slabs) {
      const speed = dot(ray, axis) || 1e-12;
      const [a, b] = [low / speed, high / speed];
      enter = Math.max(enter, Math.min(a, b));
      leave = Math.min(leave, Math.max(a, b));
    }
    return enter <= leave ? enter : Number.POSITIVE_INFINITY;
  };
}

export function cornersOf(box: Box): Point[] {
  const [along, across, up] = axesOf(box);
  return box.x.flatMap((a) =>
    box.y.flatMap((b) =>
      box.z.map(
        (c): Point => [
          box.at[0] + along[0] * a + across[0] * b + up[0] * c,
          box.at[1] + along[1] * a + across[1] * b + up[1] * c,
          box.at[2] + along[2] * a + across[2] * b + up[2] * c,
        ],
      ),
    ),
  );
}

interface Patch {
  readonly x: Range;
  readonly y: Range;
}

/** The part of the screen that some boxes can be on. All of it, once a corner is behind the camera. */
function patchOf(view: View, boxes: readonly Box[]): Patch {
  const [width, height] = view.screen;
  const corners = boxes.flatMap(cornersOf).map((corner) => project(view, corner));
  if (!corners.every(([x]) => Number.isFinite(x))) return { x: [0, width], y: [0, height] };
  const span = (axis: 0 | 1, end: number): Range => {
    const values = corners.map((corner) => corner[axis]);
    return [Math.max(Math.min(...values), 0), Math.min(Math.max(...values), end)];
  };
  return { x: span(0, width), y: span(1, height) };
}

const overlap = (a: Range, b: Range): boolean => a[0] < b[1] && b[0] < a[1];

/** Enough for any part of any ordinary view. Only a thing that fills the screen gets fewer looks per pixel. */
const MOST_LOOKS = 4000;

/** Looks through one pixel in every `least` each way, and asks what is nearest there. */
export function seen(view: View, boxes: readonly Box[], isIt: (box: Box) => boolean, least = 1): Seen {
  const own = boxes.filter(isIt);
  const patch = patchOf(view, own);
  const area = Math.max(patch.x[1] - patch.x[0], 0) * Math.max(patch.y[1] - patch.y[0], 0);
  const step = Math.max(least, Math.sqrt(area / MOST_LOOKS));
  const mine = own.map((box) => meets(box, view.at));
  const others = boxes
    .filter((box) => !isIt(box))
    .filter((box) => {
      const { x, y } = patchOf(view, [box]);
      return overlap(x, patch.x) && overlap(y, patch.y);
    })
    .map((box) => meets(box, view.at));
  let [whole, open] = [0, 0];
  for (let x = patch.x[0] + step / 2; x < patch.x[1]; x += step)
    for (let y = patch.y[0] + step / 2; y < patch.y[1]; y += step) {
      const ray = rayAt(view, x, y);
      const far = Math.min(...mine.map((reach) => reach(ray)));
      if (far === Number.POSITIVE_INFINITY) continue;
      whole++;
      if (others.every((reach) => reach(ray) > far)) open++;
    }
  return { share: whole ? open / whole : 0, side: Math.sqrt(open) * step };
}
