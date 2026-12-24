import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
import type { Shown } from '../src/play/look.ts';
import { pointAt } from '../src/rules/path.ts';
import { holesOn } from '../src/white-paper/framing.ts';
import { lampsOf, strainStrokes, wayArrows } from '../src/white-paper/signs.ts';
import { accidents } from '../town/accidents.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';

const [accident] = accidents;
if (!accident) throw new Error('no accident');
const [state] = filmOf(accident).states;
if (!state) throw new Error('no state');
const shown: Shown = {
  moment: momentOf(layout, accident, state),
  seconds: 0,
  marks: {},
  screw: { on: 'table' },
  holes: false,
  strains: [],
  served: { tram: false, flour: false, boat: false },
  calm: false,
};

test('a building lights up when its job is done, and goes dark when time goes back', () => {
  assert.deepEqual(lampsOf(shown), { station: 'dark', bakery: 'dark', light: 'dark' });
  assert.deepEqual(lampsOf({ ...shown, served: { tram: true, flour: false, boat: false } }), {
    station: 'lit',
    bakery: 'dark',
    light: 'dark',
  });
  assert.deepEqual(lampsOf({ ...shown, served: { tram: false, flour: true, boat: true } }), {
    station: 'dark',
    bakery: 'lit',
    light: 'lit',
  });
});

test('the building of the missing job blinks three times in a second and a half, and then stays red', () => {
  const bakeryAt = (age: number, calm = false) =>
    lampsOf({
      ...shown,
      calm,
      served: { tram: true, flour: false, boat: true },
      end: { age, missing: 'flour' },
    }).bakery;
  const seen = Array.from({ length: 150 }, (_, i) => bakeryAt(i / 100));
  const goesOn = seen.filter((lamp, i) => lamp === 'red' && seen[i - 1] !== 'red').length;
  assert.equal(goesOn, 3);
  assert.equal(bakeryAt(1.5), 'red');
  assert.ok(
    [0, 0.4, 0.9].every((age) => bakeryAt(age, true) === 'red'),
    'with reduced motion it does not blink',
  );
});

for (const [way, nth] of [
  ['quay', 0],
  ['west', 1],
] as const)
  test(`the arrows of the ${way} way lie between its rails and point along it`, () => {
    const route = layout.movers.flour.routes[nth];
    assert.ok(route);
    const arrows = wayArrows(layout, way);
    assert.ok(arrows.length >= 4);
    for (const { outline, at } of arrows) {
      const [x, y] = pointAt(route.path, at);
      const [ax, ay] = pointAt(route.path, at + 0.1);
      const along = ([px, py]: readonly [number, number]) =>
        ((px - x) * (ax - x) + (py - y) * (ay - y)) / 0.1;
      const beside = ([px, py]: readonly [number, number]) =>
        Math.abs((px - x) * (ay - y) - (py - y) * (ax - x)) / 0.1;
      const nose = outline.reduce((a, b) => (along(b) > along(a) ? b : a));
      assert.ok(along(nose) > 0.1 && beside(nose) < 0.03, 'the nose is ahead, in the middle');
      for (const corner of outline) assert.ok(beside(corner) < 0.26, `a corner is ${beside(corner)} m aside`);
    }
  });

test('the two ways share no arrow, so a new way is a new sign', () => {
  const [quay, west] = [wayArrows(layout, 'quay'), wayArrows(layout, 'west')];
  const middle = ({ outline }: (typeof quay)[number]) => outline[0] ?? [0, 0];
  for (const a of quay)
    for (const b of west)
      assert.ok(Math.hypot(middle(a)[0] - middle(b)[0], middle(a)[1] - middle(b)[1]) > 0.15);
});

test('three strokes stand over the hole of a held part, in the plane that faces the reader', () => {
  const holes = holesOn(layout, shown.moment);
  const eye = [67.972, -0.05, 96.501] as const;
  const strokes = strainStrokes(holes.crane, eye);
  assert.equal(strokes.length, 3);
  const [hx, hy, hz] = holes.crane;
  const away = [eye[0] - hx, eye[1] - hy, eye[2] - hz] as const;
  const far = Math.hypot(...away);
  for (const stroke of strokes)
    for (const [x, y, z] of stroke) {
      assert.ok(z > hz, 'a stroke reaches below the hole');
      const off = ((x - hx) * away[0] + (y - hy) * away[1] + (z - hz) * away[2]) / far;
      assert.ok(Math.abs(off - 0.1) < 0.1, `a corner is ${off} m before the hole`);
    }
});
