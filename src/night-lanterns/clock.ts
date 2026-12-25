import { Matrix4, Vector3 } from 'three';
import type { View } from '../../town/layout.ts';
import { project, rayAt } from '../../town/tap.ts';
import type { Spot } from '../play/look.ts';
import type { Point } from '../rules/town.ts';
import { inScene } from './placing.ts';

/** The dial goes round once in as many seconds as the town runs. */
export const ROUND = 20;
/** harbour.clock_house puts the hand this high over the glass, before the clock house is scaled. */
const HAND = 0.075;
/** The mark of a crash: how far it lies from the middle of the dial, and how far it reaches. In radii. */
export const CRASH = { out: 1, reach: 0.182 };

/** The dial's glass in the layout's metres. Both arrows are as long as its radius. */
export interface Dial {
  readonly middle: Point;
  readonly right: Point;
  readonly up: Point;
  /** How much larger the clock house stands than its model. */
  readonly scale: number;
}

const dot = (a: Point, b: Point): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: Point, b: Point): Point => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const added = (a: Point, b: Point, times = 1): Point => [
  a[0] + b[0] * times,
  a[1] + b[1] * times,
  a[2] + b[2] * times,
];

/** The second under a pixel, and its distance from the middle of the dial in radii. */
export function onDial(
  view: View,
  { middle, right, up }: Omit<Dial, 'scale'>,
  x: number,
  y: number,
): { second: number; far: number } {
  const ray = rayAt(view, x, y);
  const out = cross(right, up);
  const from = added(view.at, middle, -1);
  const hit = added(from, ray, -dot(from, out) / dot(ray, out));
  const [u, v] = [dot(hit, right) / dot(right, right), dot(hit, up) / dot(up, up)];
  const turns = Math.atan2(u, v) / (2 * Math.PI);
  return { second: (turns < 0 ? turns + 1 : turns) * ROUND, far: Math.hypot(u, v) };
}

export function dialSpot(view: View, { middle, right }: Omit<Dial, 'scale' | 'up'>): Spot {
  const [x, y] = project(view, middle);
  const [edge, low] = project(view, added(middle, right));
  return { x, y, reach: Math.hypot(edge - x, low - y) };
}

/** Where the mark of a crash lies on the dial, right and up from its middle, and how far it reaches, all in radii. */
export function crashMark(second: number): {
  readonly at: readonly [number, number];
  readonly reach: number;
} {
  const turn = (second / ROUND) * 2 * Math.PI;
  return { at: [CRASH.out * Math.sin(turn), CRASH.out * Math.cos(turn)], reach: CRASH.reach };
}

/** The hand's model points along its own x. */
export function handMatrix(
  { middle, right, up, scale }: Dial,
  seconds: number,
  into = new Matrix4(),
): Matrix4 {
  const [across, high] = [inScene(right).normalize(), inScene(up).normalize()];
  const out = new Vector3().crossVectors(across, high);
  const turn = (seconds / ROUND) * 2 * Math.PI;
  const along = across.clone().multiplyScalar(Math.sin(turn)).addScaledVector(high, Math.cos(turn));
  const side = new Vector3().crossVectors(out, along);
  return into
    .makeBasis(along, out, side.negate())
    .scale(new Vector3(scale, scale, scale))
    .setPosition(inScene(middle).addScaledVector(out, HAND * scale));
}
