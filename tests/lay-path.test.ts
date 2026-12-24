import assert from 'node:assert/strict';
import { test } from 'node:test';
import { pointAt } from '../src/rules/path.ts';
import { layPath } from '../town/lay-path.ts';

const near = (point: readonly number[], x: number, y: number) =>
  assert.ok(Math.hypot((point[0] ?? 0) - x, (point[1] ?? 0) - y) < 0.003, `${point} is not near ${x}, ${y}`);

test('a corner is rounded by a curve of the given radius, to the left and to the right', () => {
  for (const side of [1, -1]) {
    const path = layPath([
      { x: 0, y: 0 },
      { x: 2, y: 0, r: 1 },
      { x: 2, y: 2 * side },
    ]);
    // One metre straight, a quarter of a circle of radius 1, one metre straight.
    assert.equal(path.length, 3.5708);
    near(pointAt(path, 0.5), 0.5, 0);
    near(pointAt(path, 1 + Math.PI / 4), 1.7071, 0.2929 * side);
    near(pointAt(path, path.length), 2, 2 * side);
  }
});

test('the points of a path are equally far apart, so a distance is also an index', () => {
  const { points } = layPath([
    { x: 0, y: 0 },
    { x: 3, y: 0, r: 0.5 },
    { x: 3, y: 1.2 },
  ]);
  const gaps = points
    .slice(1)
    .map((p, i) => Math.hypot(p[0] - (points[i]?.[0] ?? 0), p[1] - (points[i]?.[1] ?? 0)));
  assert.ok(Math.max(...gaps) - Math.min(...gaps) < 0.001);
});

test('a path runs on straight past both ends', () => {
  const path = layPath([
    { x: 0, y: 0 },
    { x: 4, y: 0 },
  ]);
  near(pointAt(path, -0.5), -0.5, 0);
  near(pointAt(path, 4.5), 4.5, 0);
});
