import type { PartId, Point } from '../src/rules/town.ts';
import type { Layout, View } from './layout.ts';
import { standingAt } from './moment.ts';

type Vector = readonly [number, number, number];

const minus = (a: Vector, b: Vector): Vector => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a: Vector, b: Vector): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: Vector, b: Vector): Vector => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const unit = (a: Vector): Vector => {
  const length = Math.sqrt(dot(a, a));
  return [a[0] / length, a[1] / length, a[2] / length];
};
const radians = (degrees: number): number => (degrees * Math.PI) / 180;

/** The camera's own axes, and how many pixels one metre takes at one metre away. */
function cameraOf(view: View): { ahead: Vector; right: Vector; up: Vector; scale: number } {
  const ahead = unit(minus(view.lookAt, view.at));
  const right = unit(cross(ahead, [0, 0, 1]));
  return {
    ahead,
    right,
    up: cross(right, ahead),
    scale: view.screen[1] / 2 / Math.tan(radians(view.fov) / 2),
  };
}

/** Pixels from the top left of the screen, as an ordinary camera with z up sees the point. Infinity behind the camera. */
export function project(view: View, point: Point): readonly [x: number, y: number] {
  const { ahead, right, up, scale } = cameraOf(view);
  const from = minus(point, view.at);
  const depth = dot(from, ahead);
  if (depth <= 0) return [Number.POSITIVE_INFINITY, Number.POSITIVE_INFINITY];
  const near = scale / depth;
  return [view.screen[0] / 2 + dot(from, right) * near, view.screen[1] / 2 - dot(from, up) * near];
}

/** The way a camera looks through one pixel, the other way round from project. */
export function rayAt(view: View, x: number, y: number): Vector {
  const { ahead, right, up, scale } = cameraOf(view);
  const [u, v] = [(x - view.screen[0] / 2) / scale, (view.screen[1] / 2 - y) / scale];
  return [0, 1, 2].map((i) => (ahead[i] ?? 0) + (right[i] ?? 0) * u + (up[i] ?? 0) * v) as unknown as Vector;
}

export function smallestSide(view: View, points: readonly Point[]): number {
  const seen = points.map((point) => project(view, point));
  if (seen.some(([x]) => x === Number.POSITIVE_INFINITY)) return 0;
  const xs = seen.map(([x]) => x);
  const ys = seen.map(([, y]) => y);
  return Math.min(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
}

/** The corners of a box that stands at a point and faces along an angle. */
function box(at: Point, facing: number, along: Vector2, across: Vector2, high: Vector2): Point[] {
  const [cos, sin] = [Math.cos(facing), Math.sin(facing)];
  return along.flatMap((a) =>
    across.flatMap((c) =>
      high.map((h): Point => [at[0] + a * cos - c * sin, at[1] + a * sin + c * cos, at[2] + h]),
    ),
  );
}
type Vector2 = readonly [number, number];
const half = (size: number): Vector2 => [-size / 2, size / 2];

/** Every shape that a finger may have to hit: one per place on a mover's way, one per end of a machine's travel. */
export function shapesOf(layout: Layout, part: PartId): Point[][] {
  switch (part) {
    case 'tram':
    case 'flour':
    case 'boat': {
      const { size, routes } = layout.movers[part];
      return routes.flatMap(({ path }) =>
        path.points.map((_, i) => {
          const { at, faces } = standingAt(path, (i / (path.points.length - 1)) * path.length);
          return box(at, radians(faces), half(size[0]), half(size[1]), [0, size[2]]);
        }),
      );
    }
    case 'bridge': {
      const { deck, hinge, opensTo, frame } = layout.bridge;
      const length = deck.x[1] - deck.x[0];
      return [0, radians(opensTo)].map((lift) => [
        ...box(hinge, 0, half(frame[0]), half(frame[1]), [0, frame[2]]),
        ...deck.y.flatMap((y): Point[] => [
          [hinge[0], y, 0],
          [hinge[0] + length * Math.cos(lift), y, length * Math.sin(lift)],
        ]),
      ]);
    }
    case 'crane': {
      const { at, base, height } = layout.crane;
      return [box(at, 0, half(base), half(base), [0, height])];
    }
    case 'mill': {
      const { at, base, height } = layout.mill;
      return [box(at, 0, half(base), half(base), [0, height])];
    }
    case 'signal': {
      const { at, faces, arm, height } = layout.signal;
      return [
        box(at, radians(faces), [0, arm], half(0.2), [0, height]),
        box(at, radians(faces), [-arm, 0], half(0.2), [0, height]),
      ];
    }
  }
}

/** The least a finger needs, in CSS pixels. */
export const LEAST_TAP = 44;

export const tapSize = (layout: Layout, view: View, part: PartId): number =>
  Math.min(...shapesOf(layout, part).map((shape) => smallestSide(view, shape)));
