import type { Path, Point } from './town.ts';

/** Past either end the path runs on straight, so a cart's nose and tail always have a place. */
export function pointAt(path: Path, s: number): Point {
  const last = path.points.length - 1;
  const along = (s / path.length) * last;
  const i = Math.min(Math.max(Math.floor(along), 0), last - 1);
  const [a, b] = [path.points[i], path.points[i + 1]];
  if (!a || !b) throw new Error('a path needs at least two points');
  const f = along - i;
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
}
