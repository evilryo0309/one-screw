import assert from 'node:assert/strict';
import { test } from 'node:test';
import { COLOURS, type Colour } from '../src/white-paper/papers.ts';

/** Oklab, by Björn Ottosson: steps of the same length look the same size to an eye. */
function toTheEye([r, g, b]: Colour): Colour {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [
    0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
  ];
}
function apart(one: Colour, other: Colour): number {
  const [a, b] = [toTheEye(one), toTheEye(other)];
  return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
}

test('what moves is told at a glance from the white town, and still from what is lit or hit', () => {
  const { white, cream, amber, red } = COLOURS;
  assert.ok(apart(cream, white) >= 0.1, `${apart(cream, white).toFixed(3)} from the town`);
  assert.ok(apart(cream, amber) >= 0.13, `${apart(cream, amber).toFixed(3)} from what is lit`);
  assert.ok(apart(cream, red) >= 0.3, `${apart(cream, red).toFixed(3)} from what is hit`);
});
