import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Vector3 } from 'three';
import { piecesOf, placesIn } from '../src/night-lanterns/pieces.ts';
import { screwIn } from '../src/night-lanterns/screw.ts';
import { signsOf, wayLamps } from '../src/night-lanterns/signs.ts';
import type { Shown } from '../src/play/look.ts';
import { pointAt } from '../src/rules/path.ts';
import type { Point } from '../src/rules/town.ts';
import { holesOf } from '../town/holes.ts';
import { layout, type View } from '../town/layout.ts';
import { placesOf } from '../town/placing.ts';
import { project } from '../town/tap.ts';
import { Player } from './player.ts';

/** What a look is given at the first crash, some real seconds after it. */
function crashed(age: number, calm = false): Shown {
  const player = new Player({ calm });
  player.rest();
  const { end, ...now } = player.now;
  assert.ok(end);
  return { ...now, end: { ...end, age } };
}
const { end: _, ...resting } = crashed(0);

test('both carts of a crash jump, lean over and stay on the ground, and what lies on them comes along', () => {
  const still = placesOf(layout, resting.moment);
  const up = placesIn(layout, crashed(0.1));
  const after = placesIn(layout, crashed(1.5));
  for (const id of ['tram', 'flour'] as const) {
    assert.ok(up[id].at[2] > still[id].at[2] + 0.08, `${id} does not jump`);
    assert.equal(after[id].at[2], still[id].at[2]);
    assert.ok(Math.abs(after[id].roll) > 2 && Math.abs(after[id].roll) < 12);
  }
  assert.ok(up.sack.at[2] > still.sack.at[2] + 0.08);
  assert.deepEqual(up.boat, still.boat);
});

test('a held part shakes while time moves, and never with reduced motion', () => {
  const held: Shown = { ...resting, strains: ['tram'] };
  const xs = [0, 0.02, 0.04, 0.06].map((more) => placesIn(layout, { ...held, seconds: 9 + more }).tram.at);
  assert.ok(new Set(xs.map(String)).size > 2);
  const { at } = placesOf(layout, held.moment).tram;
  for (const [x, y] of xs) assert.ok(Math.hypot(x - at[0], y - at[1]) < 0.04);
  assert.deepEqual(placesIn(layout, { ...held, calm: true }).tram.at, at);
});

test('the sack is the mill’s until it lies on the cart, and the crate is the crane’s until it has landed', () => {
  const player = new Player();
  player.rest();
  player.do({ is: 'first' });
  assert.deepEqual(piecesOf(player.now.moment, 'flour'), ['flour']);
  assert.ok(piecesOf(player.now.moment, 'mill').includes('sack'));
  assert.ok(piecesOf(player.now.moment, 'crane').includes('crate'));
  player.do({ is: 'last' });
  assert.deepEqual(piecesOf(player.now.moment, 'flour'), ['flour', 'sack']);
  assert.deepEqual(piecesOf(player.now.moment, 'boat'), ['boat', 'crate']);
});

const VIEW: View = {
  screen: [390, 844],
  at: [0, -10, 12],
  lookAt: [0, 0, 0],
  fov: 40,
  town: { x: [0, 390], y: [0, 844] },
};
const POST = { at: [2, -3, 0.4], faces: 30, size: 1.2 } as const;
const HOLE: Point = [0.5, 1, 0.6];
/** Points of the screw's model, with y up and its zero under the head. */
const TIP: Point = [0, -0.94, 0];
const NECK: Point = [0, 0, 0];

function screwAt(screw: Shown['screw']) {
  const { head, thread } = screwIn(VIEW, POST, screw, () => HOLE);
  const place = (matrix: typeof head, point: Point): Point => {
    const { x, y, z } = new Vector3(...point).applyMatrix4(matrix);
    return [x, -z, y];
  };
  const wide = [0, 1, 2, 3, 4, 5].map((i) => {
    const [x, y] = [Math.cos((i * Math.PI) / 6) * 0.31, Math.sin((i * Math.PI) / 6) * 0.31];
    const [a, b] = [project(VIEW, place(head, [x, 0, y])), project(VIEW, place(head, [-x, 0, -y]))];
    return Math.hypot(a[0] - b[0], a[1] - b[1]);
  });
  return {
    tip: project(VIEW, place(thread, TIP)),
    neck: project(VIEW, place(head, NECK)),
    wide: Math.max(...wide),
    fromEye: Math.hypot(...place(head, NECK).map((v, i) => v - (VIEW.at[i] ?? 0))),
    head: place(head, NECK),
  };
}
const apart = (a: readonly number[], b: readonly number[]): number =>
  Math.hypot((a[0] ?? 0) - (b[0] ?? 0), (a[1] ?? 0) - (b[1] ?? 0));

test('the screw waits on its post', () => {
  const { head, tip } = screwAt({ on: 'table' });
  assert.deepEqual(
    head.map((v) => Number(v.toFixed(6))),
    [...POST.at],
  );
  assert.ok(apart(tip, project(VIEW, [2, -3, 0.4 - 0.94 * 1.2])) < 1e-6);
});

test('a carried screw has its tip where the finger puts it, and a head of 34 px', () => {
  for (const [x, y] of [
    [100, 200],
    [350, 700],
  ] as const) {
    const { tip, wide } = screwAt({ on: 'finger', x, y });
    assert.ok(apart(tip, [x, y]) < 0.5, `${tip}`);
    // the head is nearer than the tip, so it looks a little wider
    assert.ok(Math.abs(wide - 34) < 4, `${wide}`);
  }
});

test('a screw goes in at the hole, tip first, until its head covers the hole', () => {
  const hole = project(VIEW, HOLE);
  const touching = screwAt({ on: 'part', part: 'mill', turned: 0 });
  assert.ok(apart(touching.tip, hole) < 1, `${touching.tip} is not ${hole}`);
  const half = screwAt({ on: 'part', part: 'mill', turned: 0.5 });
  assert.ok(apart(half.tip, hole) < 1, 'the thread ends where the hole is');
  const home = screwAt({ on: 'part', part: 'mill', turned: 1 });
  assert.ok(apart(home.neck, hole) < 2, `${home.neck} is not ${hole}`);
  assert.ok(home.wide >= 26, `${home.wide}`);
});

test('nothing in the town stands in front of a screw in the hand or in a part', () => {
  const least = Math.hypot(...VIEW.at) * 0.6;
  assert.ok(screwAt({ on: 'finger', x: 200, y: 400 }).fromEye < least);
  assert.ok(screwAt({ on: 'part', part: 'mill', turned: 1 }).fromEye < least);
});

test('a hole shows on all seven parts at once, the one under the finger larger, or on none', () => {
  const signs = signsOf(layout, { ...resting, strains: [], holes: true, lit: 'crane' });
  assert.equal(signs.length, 7);
  const holes = holesOf(layout, resting.moment);
  const [largest] = [...signs].sort((a, b) => b.size - a.size);
  assert.deepEqual(largest?.at, holes.crane);
  assert.equal(new Set(signs.map(({ size }) => size)).size, 2);
  assert.deepEqual(signsOf(layout, { ...resting, strains: [], holes: false }), []);
});

test('a held part gets a sign over its hole', () => {
  const signs = signsOf(layout, { ...resting, holes: false, strains: ['crane', 'tram'] });
  const holes = holesOf(layout, resting.moment);
  assert.deepEqual(
    signs.map(({ kind, at }) => [kind, at]),
    [
      ['strain', holes.crane],
      ['strain', holes.tram],
    ],
  );
});

test('the lamps of the flour cart’s way lie on that way, and the two ways end apart', () => {
  const ends = (['quay', 'west'] as const).map((way, i) => {
    const path = layout.movers.flour.routes[i]?.path;
    assert.ok(path);
    const line = Array.from({ length: 500 }, (_, step) => pointAt(path, step * 0.01));
    const lamps = wayLamps(layout, way);
    for (const { at } of lamps) assert.ok(Math.min(...line.map((point) => apart(point, at))) < 0.01);
    return lamps.at(-1)?.at ?? [];
  });
  assert.ok(apart(ends[0] ?? [], ends[1] ?? []) > 1);
});
