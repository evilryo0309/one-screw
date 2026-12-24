import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, PARTS } from '../src/rules/answers.ts';
import { accidents } from '../town/accidents.ts';
import { leastSeen, OPEN_AT_LEAST, outside, WALL } from '../town/judge-view.ts';
import { layout } from '../town/layout.ts';

const { views } = layout;
const runs = accidents.map((accident) => ({ accident, found: answers(layout, accident) }));

for (const [name, view] of Object.entries(views)) {
  test(`on the ${name} the whole town stays in its part of the screen, clear of the dial`, () => {
    const out = outside(layout, accidents, view);
    assert.deepEqual(
      out.filter((piece) => piece !== WALL),
      [],
    );
  });

  test(`on the ${name} no part is ever lost behind the others, left alone or saved`, () => {
    const looks = runs.flatMap(({ accident, found }) => leastSeen(layout, accident, view, found));
    assert.equal(looks.length, 2 * PARTS.length * accidents.length);
    const lost = looks
      .filter(({ share }) => share < OPEN_AT_LEAST)
      .map(({ accident, part, share, at }) => `${accident}: ${part} ${Math.round(share * 100)}% at ${at} s`);
    assert.deepEqual(lost, []);
  });
}

test('upright and on the desktop the front wall of the tray is on the screen too', () => {
  for (const view of [views.phone, views.desktop])
    assert.ok(!outside(layout, accidents, view).includes(WALL));
});

test('a camera that comes too close is told what it cuts off', () => {
  const { at, lookAt } = views.phone;
  const near = at.map((v, i) => (v + (lookAt[i] ?? 0)) / 2) as unknown as typeof at;
  const out = outside(layout, accidents, { ...views.phone, at: near });
  for (const piece of ['ground', WALL, 'sail', 'beach hotel']) assert.ok(out.includes(piece), piece);
});
