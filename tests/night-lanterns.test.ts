import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Vector3 } from 'three';
import { dialSpot, handMatrix, onDial } from '../src/night-lanterns/clock.ts';
import { frame } from '../src/night-lanterns/framing.ts';
import { burning } from '../src/night-lanterns/houses.ts';
import { fewLamps, type Lamp } from '../src/night-lanterns/lamps.ts';
import { matrixOf, onGround } from '../src/night-lanterns/placing.ts';
import type { Shown } from '../src/play/look.ts';
import type { View } from '../town/layout.ts';
import { project } from '../town/tap.ts';

const near = (seen: readonly number[], wanted: readonly number[], slack = 1e-6): void => {
  assert.equal(seen.length, wanted.length);
  seen.forEach((v, i) => {
    assert.ok(Math.abs(v - (wanted[i] ?? Number.NaN)) <= slack, `${seen} is not ${wanted}`);
  });
};
const stand = { at: [1, 2, 0], faces: 0, lift: 0, roll: 0 } as const;

test('a piece turns, lifts its nose and rolls as the layout says, with y up', () => {
  const seen = (place: Parameters<typeof matrixOf>[0], x: number, y: number, z: number): number[] =>
    new Vector3(x, z, -y).applyMatrix4(matrixOf(place)).toArray();
  near(seen(stand, 1, 0, 0), [2, 0, -2]);
  near(seen({ ...stand, faces: 90 }, 1, 0, 0), [1, 0, -3]);
  near(seen({ ...stand, lift: 90 }, 1, 0, 0), [1, 1, -2]);
  near(seen({ ...stand, faces: 90, lift: 90 }, 1, 0, 0), [1, 1, -2]);
  near(seen({ ...stand, roll: 90 }, 0, 1, 0), [1, 1, -2]);
  near(seen({ ...stand, length: 3 }, 1, 0, 0), [4, 0, -2]);
});

test('a pool of light lies on the ground under its piece, and turns with it', () => {
  const pool = { x: [-1, 3], y: [-2, 2] } as const;
  const straight = onGround(stand, pool);
  near(straight.corner, [0, 0]);
  near(straight.along, [4, 0]);
  near(straight.across, [0, 4]);
  const turned = onGround({ ...stand, faces: 90 }, pool);
  near(turned.corner, [3, 1]);
  near(turned.along, [0, 4]);
  near(turned.across, [-4, 0]);
});

test('the pool of an arm that swings over lies on the other side of its mast', () => {
  const pool = { x: [0, 2], y: [-1, 1] } as const;
  const over = onGround({ ...stand, lift: 180 }, pool);
  near(over.corner, [1, 1]);
  near(over.along, [-2, 0]);
  near(over.across, [0, 2]);
});

/** Looks north at the origin from ten metres, and one metre there is 100 pixels. */
const view: View = {
  screen: [400, 400],
  at: [0, -10, 0],
  lookAt: [0, 0, 0],
  fov: (Math.atan(0.2) * 360) / Math.PI,
  town: { x: [0, 400], y: [0, 400] },
};

test('a finger on an upright dial reads the second and how far out it is', () => {
  const dial = { middle: [0, 0, 0], right: [1, 0, 0], up: [0, 0, 1] } as const;
  const seen = (x: number, y: number): number[] => Object.values(onDial(view, dial, x, y));
  near(seen(200, 99.999), [0, 1.00001], 1e-4);
  near(seen(300, 200), [5, 1]);
  near(seen(200, 300), [10, 1]);
  near(seen(150, 200), [15, 0.5]);
  near(Object.values(dialSpot(view, dial)), [200, 200, 100]);
});

test('a dial that leans back is read on its glass, not on the screen', () => {
  const lean = Math.SQRT1_2;
  const dial = { middle: [0.5, 0, 0.2], right: [1, 0, 0], up: [0, lean, lean] } as const;
  for (const [second, right, up] of [
    [2.5, lean, lean],
    [10, 0, -1],
    [17.5, -lean, lean],
  ] as const) {
    const [x, y] = project(view, [0.5 + right, up * lean, 0.2 + up * lean]);
    near(Object.values(onDial(view, dial, x, y)), [second, 1], 1e-6);
  }
});

test('the hand lies over the glass and points at its second', () => {
  const dial = { middle: [5, 0, 1], right: [2, 0, 0], up: [0, 0, 2], scale: 1.5 } as const;
  const tip = (seconds: number): number[] =>
    new Vector3(1, 0, 0).applyMatrix4(handMatrix(dial, seconds)).toArray();
  const over = 0.075 * 1.5;
  near(tip(0), [5, 2.5, over]);
  near(tip(5), [6.5, 1, over]);
  near(tip(10), [5, -0.5, over]);
});

test('in any upright window every baked pixel still lies on the thing it was baked from', () => {
  const plan = { ...view, screen: [390, 844] as const, at: [35, 1, 26] as const, fov: 22 };
  for (const [w, h] of [
    [390, 844],
    [430, 932],
    [360, 800],
    [320, 844],
    [390, 780],
  ] as const) {
    const { view: here, plate } = frame(plan, w, h);
    assert.deepEqual(here.screen, [w, h]);
    for (const point of [
      [2, 0, 0],
      [-3, 2, 1],
      [6, -2, 0],
    ] as const) {
      const [x, y] = project(here, point);
      const [px, py] = project(plan, point);
      const share = [0.5 + (x / w - 0.5) * plate[0], 0.5 + (y / h - 0.5) * plate[1]];
      near(share, [px / 390, py / 844], 1e-9);
    }
    assert.ok(plate[0] <= 1 + 1e-9 && plate[1] <= 1 + 1e-9, 'the window never looks past the picture');
  }
});

const shown = (more: Partial<Shown>): Pick<Shown, 'served' | 'end' | 'calm'> => ({
  served: { tram: false, flour: false, boat: false },
  calm: false,
  ...more,
});

test('a house burns low until its cart has come', () => {
  const low = burning(shown({}));
  assert.ok(low.station > 0 && low.station < 0.35);
  assert.deepEqual(burning(shown({ served: { tram: true, flour: false, boat: true } })), {
    station: 1,
    bakery: low.bakery,
    'harbour light': 1,
  });
});

test('the house that stayed dark blinks three times at the end, or glows still with reduced motion', () => {
  const bakery = (age: number, calm = false): number =>
    burning(shown({ calm, end: { age, missing: 'flour' } })).bakery;
  const low = burning(shown({})).bakery;
  const ages = Array.from({ length: 151 }, (_, i) => bakery(i / 100));
  const rises = ages.filter((v, i) => i > 0 && v > 0.6 && (ages[i - 1] ?? 1) <= 0.6).length;
  assert.equal(rises, 3);
  assert.equal(bakery(1.5), low);
  assert.equal(bakery(0, true), bakery(0.7, true));
  assert.ok(bakery(0, true) > low);
});

test('a page counts few lamps: every spot stays, and the soft ones of a piece become one with all their light', () => {
  const lamp = (more: Partial<Lamp>): Lamp => ({
    piece: 'boat',
    at: [0, 0, 1],
    rgb: [1, 1, 1],
    watts: 1,
    ...more,
  });
  const spot = lamp({ piece: 'tram', to: [1, 0, 0], angle: 48, blend: 0.5, watts: 70 });
  const few = fewLamps([
    lamp({ at: [0, 0, 1], watts: 3 }),
    spot,
    lamp({ at: [4, 0, 1], watts: 1, rgb: [1, 0, 0] }),
  ]);
  assert.equal(few.length, 2);
  assert.ok(few.includes(spot));
  const soft = few.find((each) => !each.to);
  assert.deepEqual(soft, { piece: 'boat', at: [1, 0, 1], rgb: [1, 0.75, 0.75], watts: 4 });
});
