import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { Box3, Matrix4, Vector3 } from 'three';
import { filmOf } from '../src/play/film.ts';
import type { Shown } from '../src/play/look.ts';
import { knocksOf, PIECES, type PieceName, papersOf, placedPieces } from '../src/white-paper/pieces.ts';
import { accidents } from '../town/accidents.ts';
import { boxesOf } from '../town/boxes.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { cornersOf } from '../town/sight.ts';

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.readBinary(readFileSync(new URL('../src/white-paper/assets/town.glb', import.meta.url)));
const corners = new Map<string, Vector3[]>();
for (const node of doc.getRoot().listNodes()) {
  const places = node.getMesh()?.listPrimitives()[0]?.getAttribute('POSITION');
  if (!places) continue;
  const matrix = new Matrix4().fromArray(node.getWorldMatrix());
  corners.set(
    node.getName(),
    Array.from({ length: places.getCount() }, (_, i) =>
      new Vector3().fromArray(places.getElement(i, [])).applyMatrix4(matrix),
    ),
  );
}

const shownAt = (which: number, seconds: number): Shown => {
  const accident = accidents[which];
  if (!accident) throw new Error('no accident');
  const film = filmOf(accident);
  const tick = Math.min(Math.round(seconds * 50), film.last);
  const state = film.states[tick];
  if (!state) throw new Error('no state');
  return {
    moment: momentOf(layout, accident, state),
    seconds: tick / 50,
    marks: {},
    screw: { on: 'table' },
    holes: false,
    strains: [],
    served: { tram: false, flour: false, boat: false },
    calm: true,
  };
};

const middle = (points: readonly Vector3[]) => new Box3().setFromPoints([...points]).getCenter(new Vector3());

test('the file holds every piece, and the screw', () => {
  assert.deepEqual([...corners.keys()].sort(), [...PIECES, 'screw'].sort());
});

for (const [piece, box] of [
  ['tram', 'body'],
  ['flour', 'cart'],
  ['boat', 'hull'],
  ['crate', 'crate'],
  ['leaf', 'leaf'],
] as const)
  test(`the paper ${piece} stands where the simulation has it, in all accidents`, () => {
    for (const which of [0, 1, 2])
      for (const seconds of [0, 2, 5, 7, 9.5, 12, 13]) {
        const shown = shownAt(which, seconds);
        const part = piece === 'crate' ? 'crane' : piece === 'leaf' ? 'bridge' : piece;
        const all = boxesOf(layout, shown.moment).filter((b) => b.part === part);
        const own = all.filter((b) => (piece === 'crate' || piece === 'leaf' ? b.piece === piece : true));
        const wanted = middle(own.flatMap(cornersOf).map((p) => new Vector3(...p)));
        const matrix = placedPieces(layout, shown)[piece];
        const found = middle((corners.get(piece) ?? []).map((p) => p.clone().applyMatrix4(matrix)));
        const off = Math.hypot(wanted.x - found.x, wanted.y - found.y);
        assert.ok(off < 0.2, `${box} is ${off.toFixed(2)} m off at ${seconds} s of accident ${which}`);
        const high = Math.abs(wanted.z - found.z);
        assert.ok(
          high < 0.45,
          `${box} is ${high.toFixed(2)} m too high or low at ${seconds} s of accident ${which}`,
        );
      }
  });

test('the paper boat floats: its flat bottom lies on the water', () => {
  const { boat } = placedPieces(layout, shownAt(1, 5));
  const lowest = new Box3().setFromPoints(
    (corners.get('boat') ?? []).map((p) => p.clone().applyMatrix4(boat)),
  ).min.z;
  assert.ok(Math.abs(lowest - layout.canal.water) < 0.04, `the bottom is at ${lowest.toFixed(2)} m`);
});

test('every piece that turns keeps its turning point: the sails on the mill, the jib on the crane, the arm on its post', () => {
  for (const seconds of [0, 3, 8]) {
    const at = placedPieces(layout, shownAt(0, seconds));
    const zero = (piece: PieceName) =>
      new Vector3()
        .applyMatrix4(at[piece])
        .toArray()
        .map((v) => +v.toFixed(3));
    assert.deepEqual(zero('sails'), [-5.02, 1.59, 2.45]);
    assert.deepEqual(zero('jib'), [-1.4, 2.9, 0]);
    assert.deepEqual(zero('leaf'), [0.55, -0.8, 0]);
    const arm = zero('arm');
    assert.ok(Math.hypot((arm[0] ?? 0) + 2.6, (arm[1] ?? 0) - 2.4) < 0.2);
  }
});

test('the sack goes down from the mill and rides on the flour cart', () => {
  const shown = shownAt(0, 12);
  const { sack } = placedPieces(layout, shown);
  const at = middle((corners.get('sack') ?? []).map((p) => p.clone().applyMatrix4(sack)));
  const cart = shown.moment.flour.at;
  assert.equal(shown.moment.mill.sack, 1);
  assert.ok(Math.hypot(at.x - cart[0], at.y - cart[1]) < 0.4);
});

test('in a crash the thing that drives is amber and the thing it hits is red, and nothing else has a colour', () => {
  const shown: Shown = {
    ...shownAt(0, 20),
    end: { age: 1.5, crash: { parts: ['tram', 'flour'], at: [-0.74, -0.52] } },
  };
  const papers = papersOf(shown);
  assert.deepEqual(
    [papers.tram, papers.flour, papers.crane, papers.leaf],
    ['amber', 'red', 'cream', 'cream'],
  );
});

test('the low crate alone turns red, not the crane', () => {
  const shown: Shown = {
    ...shownAt(2, 20),
    end: { age: 1.5, crash: { parts: ['flour', 'crane'], at: [-1.2, 0.6] } },
  };
  const papers = papersOf(shown);
  assert.deepEqual(
    [papers.flour, papers.crate, papers.crane, papers.jib],
    ['amber', 'red', 'cream', 'cream'],
  );
});

test('the part under the finger is amber', () => {
  const papers = papersOf({ ...shownAt(0, 2), lit: 'signal' });
  assert.deepEqual([papers.signal, papers.arm, papers.mill], ['amber', 'amber', 'cream']);
});

test('a crate that lies on the boat keeps its own card, so that the boat reads as a boat with a load', () => {
  const hanging = papersOf({ ...shownAt(0, 0), lit: 'crane' });
  assert.deepEqual([hanging.crane, hanging.jib, hanging.crate], ['amber', 'amber', 'amber']);
  const landed = shownAt(0, 12);
  const crane = papersOf({ ...landed, lit: 'crane' });
  assert.deepEqual([crane.crane, crane.jib, crane.crate], ['amber', 'amber', 'cream']);
  const boat = papersOf({ ...landed, lit: 'boat' });
  assert.deepEqual([boat.boat, boat.crate, boat.jib], ['amber', 'cream', 'cream']);
  const late = papersOf({ ...landed, end: { age: 1, crash: { parts: ['boat', 'bridge'], at: [0, 0] } } });
  assert.deepEqual([late.boat, late.crate, late.leaf], ['amber', 'cream', 'red']);
});

test('what rides on a part is knocked and shaken with it', () => {
  const landed = shownAt(0, 12);
  const moves = (piece: PieceName, shown: Shown) =>
    placedPieces(layout, shown)[piece].multiply(placedPieces(layout, landed)[piece].invert());
  const same = (a: Matrix4, b: Matrix4) =>
    a.elements.every((value, i) => Math.abs(value - (b.elements[i] ?? 0)) < 1e-9);
  const knocked: Shown = { ...landed, end: { age: 1.5, crash: { parts: ['boat', 'bridge'], at: [0, 0] } } };
  assert.ok(!same(moves('boat', knocked), new Matrix4()), 'the boat was not knocked');
  assert.ok(same(moves('crate', knocked), moves('boat', knocked)), 'the crate stayed behind');
  const shaken: Shown = { ...landed, strains: ['boat', 'flour'], calm: false };
  assert.ok(!same(moves('boat', shaken), new Matrix4()), 'the boat did not shake');
  assert.ok(same(moves('crate', shaken), moves('boat', shaken)), 'the crate did not shake');
  assert.ok(same(moves('sack', shaken), moves('flour', shaken)), 'the sack did not shake');
});

test('a held part shakes, but not with reduced motion', () => {
  const still = placedPieces(layout, { ...shownAt(0, 9.53), strains: ['tram'] });
  const shaken = placedPieces(layout, { ...shownAt(0, 9.53), strains: ['tram'], calm: false });
  assert.notDeepEqual(shaken.tram.elements, still.tram.elements);
  assert.deepEqual(still.tram.elements, placedPieces(layout, shownAt(0, 9.53)).tram.elements);
});

test('two that crash turn against each other, and with reduced motion they lie so at once', () => {
  const after = (age: number, calm: boolean) =>
    placedPieces(layout, {
      ...shownAt(0, 20),
      end: { age, crash: { parts: ['tram', 'flour'], at: [-0.74, -0.52] } },
      calm,
    }).flour.elements;
  assert.notDeepEqual(after(0, false), after(1.5, false));
  assert.deepEqual(after(0, true), after(1.5, false));
});

test('the string of the sack is cut from the card of the cart, once the sack rides on it', () => {
  const crash: Shown['end'] = { age: 1, crash: { parts: ['tram', 'flour'], at: [-1, -1] } };
  assert.equal(papersOf({ ...shownAt(0, 3), end: crash }).sack, 'cream');
  assert.equal(papersOf({ ...shownAt(0, 12), end: crash }).sack, 'red');
});

test('a screw moves with the cart that it holds when something runs into it', () => {
  const shown = shownAt(0, 12);
  const crash = { parts: ['flour', 'tram'] as const, at: [-0.8, -0.6] as const };
  const held: Shown = {
    ...shown,
    screw: { on: 'part', part: 'tram', turned: 1 },
    end: { age: 1.5, crash },
  };
  const { tram } = knocksOf(held);
  assert.ok(tram);
  const before = placedPieces(layout, { ...held, end: { age: 1.5 } }).tram;
  const after = placedPieces(layout, held).tram;
  assert.ok(after.equals(before.clone().premultiply(tram)));
  assert.equal(knocksOf(shown).tram, undefined);
});
