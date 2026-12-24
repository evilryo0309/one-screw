import assert from 'node:assert/strict';
import { test } from 'node:test';
import { spread } from '../src/page/spread.ts';

test('the first picture is taken from the middle, so nothing jumps when the town comes to rest', () => {
  assert.deepEqual(
    [spread(0, 0), spread(0, 1), spread(0, 2)],
    [
      [0, 0],
      [0, 0],
      [0, 0],
    ],
  );
});

test('the pictures lie evenly round the middle, and none outside the lens', () => {
  for (const which of [0, 1, 2]) {
    const all = Array.from({ length: 72 }, (_, i) => spread(i, which));
    assert.ok(all.every(([x, y]) => Math.hypot(x, y) <= 1));
    const [mx, my] = [0, 1].map((k) => all.reduce((sum, p) => sum + (p[k] ?? 0), 0) / all.length);
    assert.ok(Math.hypot(mx ?? 1, my ?? 1) < 0.04, `${mx} ${my}`);
    const far = all.filter(([x, y]) => Math.hypot(x, y) > Math.SQRT1_2).length;
    assert.ok(far > 30 && far < 42, `${far} of 72 in the outer half`);
  }
});

test('the lens, the sun and the dot do not move together', () => {
  assert.notDeepEqual(spread(5, 0), spread(5, 1));
  assert.notDeepEqual(spread(5, 1), spread(5, 2));
});
