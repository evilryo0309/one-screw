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

/** Pixels from the top left of the screen, as an ordinary camera with z up sees the point. */
export function project(view: View, point: Point): readonly [x: number, y: number] {
  const [width, height] = view.screen;
  const ahead = unit(minus(view.lookAt, view.at));
  const right = unit(cross(ahead, [0, 0, 1]));
  const up = cross(right, ahead);
  const from = minus(point, view.at);
  const scale = height / 2 / Math.tan(radians(view.fov) / 2) / dot(from, ahead);
  return [width / 2 + dot(from, right) * scale, height / 2 - dot(from, up) * scale];
}

export function smallestSide(view: View, points: readonly Point[]): number {
  const seen = points.map((point) => project(view, point));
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

export const tapSize = (layout: Layout, view: View, part: PartId): number =>
  Math.min(...shapesOf(layout, part).map((shape) => smallestSide(view, shape)));
