import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { Point } from '../src/rules/town.ts';
import { layout } from '../town/layout.ts';
import { project } from '../town/tap.ts';

const { tray, key, mill, crane, signal, buildings, views } = layout;
/** The edge of the tray, with its round corners. */
const rim = Array.from({ length: 72 }, (_, i) => (i * 5 * Math.PI) / 180).flatMap((angle) => {
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  const x = (cos > 0 ? tray.x[1] - tray.corner : tray.x[0] + tray.corner) + cos * tray.corner;
  const y = (sin > 0 ? tray.y[1] - tray.corner : tray.y[0] + tray.corner) + sin * tray.corner;
  return tray.z.map((z): Point => [x, y, z]);
});

const farthest: Point[] = [
  ...rim,
  ...[-1, 1].map((side): Point => [key.at[0] + key.size[0], key.at[1] + (side * key.size[1]) / 2, key.at[2]]),
  [mill.hub[0], mill.hub[1], mill.hub[2] + mill.sails],
  [mill.at[0], mill.at[1], mill.height + 0.5],
  [crane.at[0], crane.at[1], crane.height],
  [signal.at[0], signal.at[1], signal.height],
  ...buildings.map(({ at, size }): Point => [at[0], at[1], size[2] + 0.4]),
];

for (const [name, view] of Object.entries(views))
  test(`on the ${name} the whole town stays in its part of the screen, clear of the dial`, () => {
    const outside = farthest
      .map((point) => project(view, point).map(Math.round))
      .filter(
        ([x = 0, y = 0]) =>
          x < view.town.x[0] || x > view.town.x[1] || y < view.town.y[0] || y > view.town.y[1],
      );
    assert.deepEqual(outside, []);
  });
