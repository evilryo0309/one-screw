import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
import { screwAt } from '../src/play/screw.ts';
import { PARTS } from '../src/rules/answers.ts';
import { accidents } from '../town/accidents.ts';

const alone = accidents.map((accident) => filmOf(accident));

test('a screw goes in where the hand is, except in a bridge that is nearly flat', () => {
  const moved = alone.flatMap((film, i) =>
    PARTS.flatMap((part) =>
      Array.from({ length: film.last }, (_, tick) => ({ i, part, tick, to: screwAt(film, part, tick).tick })),
    ).filter(({ tick, to }) => tick !== to),
  );
  assert.ok(moved.length > 0);
  assert.deepEqual([...new Set(moved.map(({ part }) => part))], ['bridge']);
  assert.ok(moved.every(({ tick, to }) => Math.abs(to - tick) <= 5));
});

test('a nearly flat bridge waits for the nearest moment when it is flat', () => {
  const [lift] = alone;
  assert.ok(lift);
  const at = (seconds: number) => screwAt(lift, 'bridge', Math.round(seconds * 50)).tick / 50;
  // The bridge is flat from 6.00 to 7.60, between its two lifts.
  assert.deepEqual([5.88, 5.9, 5.98, 6, 7.6, 7.62, 7.7, 7.72].map(at), [5.88, 6, 6, 6, 7.6, 7.6, 7.6, 7.72]);
});

test('for the player the bridge saves the first accident from 5.90 to 7.70', () => {
  const [film] = alone;
  assert.ok(film);
  const saves = Array.from({ length: film.last }, (_, tick) => tick).filter(
    (tick) => filmOf(film.accident, screwAt(film, 'bridge', tick), film).ending.result === 'saved',
  );
  assert.deepEqual([saves[0], saves.at(-1), saves.length], [295, 385, 91]);
});
