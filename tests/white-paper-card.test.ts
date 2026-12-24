import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Card, type Outline } from '../src/white-paper/card.ts';
import { fanPlaces, numeral, scaleOf } from '../src/white-paper/fan.ts';
import { LEVEL_BELOW, openAfter, REACH, tearAt } from '../src/white-paper/tear.ts';

const areaOf = (places: readonly number[]): number => {
  let all = 0;
  for (let i = 0; i < places.length; i += 9) {
    const [ax = 0, ay = 0, , bx = 0, by = 0, , cx = 0, cy = 0] = places.slice(i, i + 9);
    all += Math.abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2;
  }
  return all;
};
const square = (r: number): Outline => [
  [-r, -r],
  [r, -r],
  [r, r],
  [-r, r],
];

test('a sheet with a hole covers its outline without the hole, and its sides show the core of the card', () => {
  const card = new Card();
  card.sheet(square(1), [square(0.5)], 0, 0.1, 'white');
  // from above the sides are lines, so only the top has an area: 4 less 1
  assert.equal(areaOf(card.places).toFixed(6), '3.000000');
  const cut = card.papers.filter((paper) => paper === 16).length;
  // four sides outside and four inside, two triangles of three corners each
  assert.equal(cut, 8 * 2 * 3);
});

test('the fan opens two folds for each second, and what is not open yet lies at the hand', () => {
  const fan = { right: 0, start: 0, sweep: 180 };
  const angles = (seconds: number) => {
    const places = fanPlaces(fan, seconds);
    return Array.from({ length: places.length / 6 }, (_, i) =>
      ((Math.atan2(-(places[i * 6 + 4] ?? 0), places[i * 6 + 3] ?? 0) * 180) / Math.PI).toFixed(1),
    );
  };
  assert.deepEqual(angles(20).slice(0, 5), ['0.0', '4.5', '9.0', '13.5', '18.0']);
  assert.equal(angles(20).at(-1), '180.0');
  assert.deepEqual(angles(1).slice(0, 5), ['0.0', '4.5', '9.0', '9.0', '9.0']);
  assert.equal(angles(1).at(-1), '9.0');
});

test('every number of the scale stands upright beside its second, clear of the slits and of the rim', () => {
  const fan = { right: 90, start: -13, sweep: 154 };
  const { numbers } = scaleOf(fan, undefined);
  assert.deepEqual(
    numbers.map(({ text }) => text),
    ['0', '5', '10', '15'],
  );
  for (const { corners } of numbers)
    for (const [x, y] of corners) {
      const far = Math.hypot(x, y);
      assert.ok(far > 1.11 && far < 1.35, `a number reaches ${far}`);
    }
});

for (const fan of [
  { right: 90, start: -13, sweep: 154 },
  { right: 24, start: -74, sweep: 104 },
])
  test(`on a fan of ${fan.sweep} degrees a number near the tear makes room for it and stays the nearest number to its second`, () => {
    for (let crash = 2; crash <= 20; crash += 0.1) {
      const torn = fan.start - (fan.sweep * crash) / 20;
      for (const { text, corners } of scaleOf(fan, crash).numbers) {
        const past = corners
          .map(([x, y]) => torn - (Math.atan2(y, x) * 180) / Math.PI)
          .map((by) => ((by + 540) % 360) - 180);
        const [low, high] = [Math.min(...past), Math.max(...past)];
        assert.ok(high < -1.5 || low > 6.5, `${text} covers the tear at ${crash.toFixed(1)} s`);
        const off = (low + high) / 2 - (Number(text) - crash) * (fan.sweep / 20);
        assert.ok(Math.abs(off) < 10, `${text} is ${off} degrees from its second at ${crash.toFixed(1)} s`);
      }
    }
  });

test('a number near the flag makes room for it, also when the scale tears beside it', () => {
  const fan = { right: 24, start: -74, sweep: 104 };
  for (const crash of [undefined, 7.4, 13.5])
    for (let screw = 0; screw <= 20; screw += 0.1) {
      const flag = fan.start - (fan.sweep * screw) / 20;
      for (const { text, corners } of scaleOf(fan, crash, screw).numbers) {
        const past = corners.map(
          ([x, y]) => ((((flag - (Math.atan2(y, x) * 180) / Math.PI + 540) % 360) + 360) % 360) - 180,
        );
        const [low, high] = [Math.min(...past), Math.max(...past)];
        assert.ok(
          high < -1.3 || low > 1.3,
          `${text} is under the flag at ${screw.toFixed(1)} s, crash at ${crash} s`,
        );
      }
    }
});

test('a number has the height it is asked for', () => {
  for (const text of ['0', '1', '5']) {
    const high = numeral(text).flatMap(({ outline }) => outline.map(([, y]) => y));
    assert.ok(Math.abs(Math.max(...high) - 1) < 0.02 && Math.abs(Math.min(...high)) < 0.02, text);
  }
});

test('the scale tears at the second of the crash, and nowhere without one', () => {
  const fan = { right: 90, start: -13, sweep: 154 };
  const pieces = (crash?: number) => scaleOf(fan, crash).pieces;
  assert.equal(pieces(undefined).length, 1);
  assert.equal(pieces(12.72).length, 2);
});

const crossing = (outline: Outline): boolean => {
  const side = (a: readonly number[], b: readonly number[], c: readonly number[]) =>
    ((b[0] ?? 0) - (a[0] ?? 0)) * ((c[1] ?? 0) - (a[1] ?? 0)) -
    ((b[1] ?? 0) - (a[1] ?? 0)) * ((c[0] ?? 0) - (a[0] ?? 0));
  return outline.some((a, i) => {
    const b = outline[(i + 1) % outline.length] ?? a;
    return outline.some((c, j) => {
      if (j <= i + 1 || (i === 0 && j === outline.length - 1)) return false;
      const d = outline[(j + 1) % outline.length] ?? c;
      return side(a, b, c) * side(a, b, d) < 0 && side(c, d, a) * side(c, d, b) < 0;
    });
  });
};

for (const faces of [180, -89, 30])
  test(`a tear from a thing that drove at ${faces} degrees is made of clean cracks that end in points`, () => {
    const { cracks } = tearAt(faces);
    assert.ok(cracks.length >= 5);
    for (const outline of cracks) {
      assert.ok(!crossing(outline), 'a crack crosses itself');
      for (const [x, y] of outline)
        assert.ok(Math.hypot(x, y) < REACH, 'a crack leaves the picture of the tear');
    }
  });

test('the torn edges stand up from the page, and the red lies below it', () => {
  const { card } = tearAt(180);
  const heights = new Map<number, number[]>();
  card.papers.forEach((paper, i) => {
    heights.set(paper, [...(heights.get(paper) ?? []), card.places[i * 3 + 2] ?? 0]);
  });
  assert.ok(Math.min(...(heights.get(0) ?? [])) >= 0 && Math.max(...(heights.get(0) ?? [])) > 0.05);
  assert.deepEqual([...new Set(heights.get(2))], [-LEVEL_BELOW]);
});

test('the same crash tears the page the same way', () => {
  assert.deepEqual(tearAt(180).cracks, tearAt(180).cracks);
});

test('no crack leaves the ground that tears: it ends in a point before the edge', () => {
  // the crash of the late boat: the water is 1.5 m wide and very long
  const room = [-0.75, -9, 0.75, 9] as const;
  for (const faces of [-90, 0, 37])
    for (const outline of tearAt(faces, room).cracks)
      for (const [x, y] of outline)
        assert.ok(x >= room[0] && x <= room[2] && y >= room[1] && y <= room[3], `a crack goes to ${x}, ${y}`);
  const longest = Math.max(
    ...tearAt(-90, room)
      .cracks.flat()
      .map(([, y]) => Math.abs(y)),
  );
  assert.ok(longest > 1.5, `along the water a crack still runs ${longest} m`);
});

test('in a narrow canal the tear runs along the water: three cracks go farther than 1.4 m', () => {
  const { cracks } = tearAt(-90, [-0.75, -9, 0.75, 9]);
  const long = cracks.filter((outline) => outline.some(([, y]) => Math.abs(y) > 1.4));
  assert.ok(long.length >= 3, `only ${long.length} do`);
  for (const outline of cracks) assert.ok(!crossing(outline), 'a crack crosses itself');
});

test('the page tears open within a fifth of a second, and with reduced motion it is open at once', () => {
  assert.ok(openAfter(0, false) > 0.2 && openAfter(0, false) < 0.5);
  assert.equal(openAfter(0.2, false), 1);
  assert.equal(openAfter(0, true), 1);
});
