import assert from 'node:assert/strict';
import { test } from 'node:test';
import { accidents } from '../town/accidents.ts';
import { crashSeen, isPlain } from '../town/judge-view.ts';
import { layout } from '../town/layout.ts';

for (const name of ['phone', 'sideways', 'desktop'] as const)
  for (const accident of accidents)
    test(`on the ${name}, both things that crash in ${accident.id} are in plain sight from two seconds before`, () => {
      const looks = crashSeen(layout, accident, layout.views[name]);
      assert.equal(looks.length, 2);
      const hidden = looks
        .filter((look) => !isPlain(look))
        .map(
          ({ part, share, side, at }) =>
            `${part}: ${Math.round(share * 100)}% at ${at} s, ${Math.round(side)} px`,
        );
      assert.deepEqual(hidden, []);
    });

test('a crate behind a wall is hidden, however well the rest of the crane can be seen', () => {
  const accident = accidents.find(({ id }) => id === 'the low crate');
  assert.ok(accident);
  // Between the phone's camera and the place where the cart meets the crate. The crane's mast is 2 m to the side.
  const wall = { id: 'wall', at: [-1.2, 0.4, 0], size: [0.2, 1.4, 1.5], faces: 0 } as const;
  const walled = { ...layout, buildings: [...layout.buildings, wall] };
  const crate = crashSeen(walled, accident, layout.views.phone).find(({ part }) => part === 'crane');
  assert.ok(crate && crate.share < 0.2 && !isPlain(crate), JSON.stringify(crate));
});
