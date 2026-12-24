import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { answers, faults, PARTS } from '../src/rules/answers.ts';
import { play } from '../src/rules/play.ts';
import { accidents } from '../town/accidents.ts';
import { layout } from '../town/layout.ts';
import { layoutText } from '../town/layout-text.ts';
import { plan } from '../town/plan.ts';
import { tapSize } from '../town/tap.ts';

test('town/layout.json is what the plan says. Run npm run layout after a change to the plan', () => {
  assert.equal(readFileSync(new URL('../town/layout.json', import.meta.url), 'utf8'), layoutText(plan));
});

const expected = [
  { id: 'the second lift', crash: ['tram', 'flour'], answer: 'bridge' },
  { id: 'the late boat', crash: ['boat', 'bridge'], answer: 'flour' },
  { id: 'the low crate', crash: ['flour', 'crane'], answer: 'signal' },
];

for (const [i, accident] of accidents.entries())
  test(`${accident.id}: it happens, one part saves the town, and that part is not in the crash`, () => {
    const run = play(layout, accident);
    const found = answers(layout, accident);
    assert.deepEqual(
      { id: accident.id, crash: run.crash?.parts, answer: found.map(({ part }) => part).join() },
      expected[i],
    );
    assert.deepEqual(faults(layout, accident, found), []);
    // Six seconds of town to watch before anything goes wrong.
    assert.ok(run.states.length - 1 >= 5.9 * layout.clock.ticksPerSecond);
  });

for (const [name, view] of Object.entries(layout.views))
  test(`a finger has 44 px or more for every part, everywhere it goes, on the ${name}`, () => {
    const small = PARTS.filter((part) => tapSize(layout, view, part) < 44);
    assert.deepEqual(small, []);
  });
