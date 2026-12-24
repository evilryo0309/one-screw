import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
import { strainsAt, wayAt } from '../src/play/signs.ts';
import { accidents } from '../town/accidents.ts';

const alone = accidents.map((accident) => filmOf(accident));
const film = (i: number) => {
  const found = alone[i];
  assert.ok(found);
  return found;
};

/** Where a sign shows, as `sign from-to` in seconds. */
function spans(last: number, signAt: (tick: number) => string | undefined): string[] {
  const found: string[] = [];
  let from = 0;
  for (let tick = 1; tick <= last + 1; tick++) {
    const sign = signAt(from);
    if (tick <= last && signAt(tick) === sign) continue;
    if (sign) found.push(`${sign} ${(from / 50).toFixed(2)}-${((tick - 1) / 50).toFixed(2)}`);
    from = tick;
  }
  return found;
}
const strains = (i: number) => spans(film(i).last, (tick) => strainsAt(film(i), tick).join('+'));
const ways = (i: number) => spans(film(i).last, (tick) => wayAt(film(i), tick));

test('the tram strains while the second lift holds it up', () => {
  assert.deepEqual(strains(0), ['tram 7.62-10.68']);
});

test('the crane strains while the cart stands on the plate, and the tram before the bridge that the boat hits', () => {
  // The tram leaves at 10.00 and needs 2.32 s to the bridge, as in the second lift, where it leaves at 5.30.
  assert.deepEqual(strains(1), ['crane 8.30-10.28', 'tram 12.32-13.36']);
});

test('nothing strains in the low crate', () => {
  assert.deepEqual(strains(2), []);
});

test('in the low crate the way is west exactly while the signal is the answer', () => {
  assert.deepEqual(ways(2), ['quay 0.00-1.28', 'west 1.30-3.90', 'quay 3.92-4.60']);
});

test('the way shows until the cart leaves the mill', () => {
  assert.deepEqual(ways(0), ['quay 0.00-9.00']);
  assert.deepEqual(ways(1), ['west 0.00-0.50']);
});

test('a part with the screw in it never strains, and a held cart shows no way', () => {
  const held = filmOf(accidents[1], { part: 'crane', tick: 450 }, film(1));
  assert.deepEqual(strainsAt(held, 440), ['crane']);
  assert.deepEqual(strainsAt(held, 450), []);
  const cart = filmOf(accidents[2], { part: 'flour', tick: 100 }, film(2));
  assert.deepEqual([wayAt(cart, 99), wayAt(cart, 100)], ['west', undefined]);
});

test('a tram that waits for good strains to the end', () => {
  const open = filmOf(accidents[0], { part: 'bridge', tick: 400 }, film(0));
  assert.equal(open.ending.line, 'bridge.tram');
  assert.deepEqual(strainsAt(open, open.last), ['tram']);
});
