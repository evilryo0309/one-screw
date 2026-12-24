import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
import { paceAt, speedUp } from '../src/play/pace.ts';
import { accidents } from '../town/accidents.ts';

const [lift] = accidents;
const alone = filmOf(lift);
const saved = filmOf(lift, { part: 'bridge', tick: 325 }, alone);

test('the accident left alone runs at normal speed from start to crash', () => {
  assert.deepEqual(
    [0, 5, 12, 12.7].map((at) => paceAt(alone, alone, at)),
    [1, 1, 1, 1],
  );
});

test('after the screw the dull parts go fast, an arrival at normal speed and the old crash slowly', () => {
  // The tram arrives at 11.62 and the flour at 18.60. The old crash was at 12.72.
  const pace = (...seconds: number[]) => seconds.map((at) => paceAt(saved, alone, at));
  assert.deepEqual(pace(6.5, 8, 10.4), [2.5, 2.5, 2.5]);
  assert.deepEqual(pace(10.44, 11.62, 12.3), [1, 1, 1]);
  assert.deepEqual(pace(12.34, 12.72, 12.9), [0.5, 0.5, 0.5]);
  assert.deepEqual(pace(12.94, 17.38), [2.5, 2.5]);
  assert.deepEqual(pace(17.42, 18.6, 19.1), [1, 1, 1]);
});

test('a run played again slows down just before the screw goes in', () => {
  assert.deepEqual(
    [3, 6.1, 6.48].map((at) => paceAt(saved, alone, at)),
    [2.5, 1, 1],
  );
});

test('the pace of the old crash gives nothing away: a run that crashes again slows down in the same way', () => {
  const same = filmOf(lift, { part: 'signal', tick: 325 }, alone);
  assert.deepEqual(
    [12.34, 12.5, 12.7].map((at) => paceAt(same, alone, at)),
    [0.5, 0.5, 0.5],
  );
});

test('the speed never changes at once, and is there within a fifth of a second', () => {
  assert.equal(speedUp(1, 2.5, 0.05), 1.5);
  assert.equal(speedUp(2.5, 0.5, 0.1), 1.5);
  assert.equal(speedUp(2.5, 0.5, 0.2), 0.5);
  assert.equal(speedUp(1, 1, 0.1), 1);
});
