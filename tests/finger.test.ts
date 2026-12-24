import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
import { pick } from '../src/play/pick.ts';
import { PARTS } from '../src/rules/answers.ts';
import { accidents } from '../town/accidents.ts';
import { spotsOf } from '../town/holes.ts';
import { layout, type View } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';

const { phone, sideways, desktop } = layout.views;
const WINDOWS: Record<string, View> = {
  'the upright phone': phone,
  'the upright phone with its bars': { ...phone, screen: [390, 664] },
  'the phone sideways': sideways,
  'the desktop': desktop,
};
const moments = accidents.flatMap((accident) => {
  const { states, last } = filmOf(accident);
  return states.slice(0, last).map((state) => momentOf(layout, accident, state));
});

for (const [name, view] of Object.entries(WINDOWS))
  test(`16 px off its hole a finger still picks the right part on ${name}`, () => {
    const wrong = new Set<string>();
    for (const moment of moments) {
      const spots = spotsOf(layout, view, moment);
      for (const part of PARTS)
        for (let i = 0; i < 16; i++) {
          const { x, y } = spots[part];
          const angle = (i / 16) * 2 * Math.PI;
          const found = pick(spots, x + 16 * Math.cos(angle), y + 16 * Math.sin(angle));
          if (found !== part) wrong.add(`${part} gives ${found}`);
        }
    }
    const tramUnderBridge = ['tram gives bridge', 'bridge gives tram'];
    assert.deepEqual(
      [...wrong].filter((pair) => !tramUnderBridge.includes(pair)),
      [],
    );
  });

test('a finger reaches every part from 44 px away, and a large part from further', () => {
  for (const view of Object.values(WINDOWS))
    for (const moment of moments.filter((_, i) => i % 50 === 0))
      for (const spot of Object.values(spotsOf(layout, view, moment))) assert.ok(spot.reach >= 44);
  const [start] = moments;
  assert.ok(start);
  // docs/TOWN.md gives the mill 168 px on its shorter side, and half of the longer one counts.
  const { reach } = spotsOf(layout, desktop, start).mill;
  assert.ok(reach > 84 && reach < 168, `${reach}`);
});
