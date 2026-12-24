import { Vector3 } from 'three';
import type { Layout } from '../../town/layout.ts';
import { standingAt } from '../../town/moment.ts';
import type { Shown } from '../play/look.ts';
import type { MoverId, Point } from '../rules/town.ts';
import type { Outline, Spot2 } from './card.ts';

const DEGREE = Math.PI / 180;

export type Lamp = 'dark' | 'lit' | 'red';
/** Where each job shows. */
const JOBS = { station: 'tram', bakery: 'flour', light: 'boat' } as const satisfies Record<string, MoverId>;
export type Building = keyof typeof JOBS;

const BLINK = { every: 0.5, on: 0.3, over: 1.5 };

/** The lamps in the three buildings that wait for something. A job that was never done shows in red. */
export function lampsOf({ served, end, calm }: Shown): Record<Building, Lamp> {
  const blinksOn = calm || !end || end.age >= BLINK.over || end.age % BLINK.every < BLINK.on;
  const lamp = (building: Building): Lamp => {
    const job = JOBS[building];
    if (served[job]) return 'lit';
    return end?.missing === job && blinksOn ? 'red' : 'dark';
  };
  return { station: lamp('station'), bakery: lamp('bakery'), light: lamp('light') };
}

export interface Arrow {
  readonly outline: Outline;
  /** Metres along the way. */
  readonly at: number;
}
const ARROWS = [1.5, 2.05, 2.6, 3.15, 3.7];
/** One arrow that points along +x: half as wide as it is between the rails. */
const CHEVRON: Outline = [
  [0.19, 0],
  [-0.03, 0.24],
  [-0.21, 0.24],
  [0.01, 0],
  [-0.21, -0.24],
  [-0.03, -0.24],
];

/** The first stretch of the way that the flour cart would take now, marked between its rails. */
export function wayArrows(layout: Layout, way: 'quay' | 'west'): Arrow[] {
  const route = layout.movers.flour.routes[way === 'quay' ? 0 : 1];
  if (!route) throw new Error(`the flour cart has no ${way} way`);
  return ARROWS.map((at) => {
    const stands = standingAt(route.path, at);
    const [cos, sin] = [Math.cos(stands.faces * DEGREE), Math.sin(stands.faces * DEGREE)];
    const outline = CHEVRON.map(
      ([x, y]): Spot2 => [stands.at[0] + x * cos - y * sin, stands.at[1] + x * sin + y * cos],
    );
    return { outline, at };
  });
}

const STROKES = { angles: [-38, 0, 38], from: 0.42, to: 0.86, wide: 0.1, before: 0.1 };

/** Three strokes over a part that pulls and does not move, as a comic draws them. They are cards that face the reader. */
export function strainStrokes(hole: Point, eye: Point): Point[][] {
  const at = new Vector3(...hole);
  const toEye = new Vector3(...eye).sub(at).normalize();
  const right = new Vector3(0, 0, 1).cross(toEye).normalize();
  const up = toEye.clone().cross(right);
  const middle = at.addScaledVector(toEye, STROKES.before);
  return STROKES.angles.map((angle) => {
    const [sin, cos] = [Math.sin(angle * DEGREE), Math.cos(angle * DEGREE)];
    const out = right.clone().multiplyScalar(sin).addScaledVector(up, cos);
    const side = right.clone().multiplyScalar(cos).addScaledVector(up, -sin);
    return (
      [
        [STROKES.from, -0.12],
        [STROKES.to, -0.5],
        [STROKES.to, 0.5],
        [STROKES.from, 0.12],
      ] as const
    ).map(([far, half]): Point => {
      const corner = middle
        .clone()
        .addScaledVector(out, far)
        .addScaledVector(side, half * STROKES.wide);
      return [corner.x, corner.y, corner.z];
    });
  });
}
