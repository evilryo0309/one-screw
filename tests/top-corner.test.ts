import assert from 'node:assert/strict';
import { test } from 'node:test';
import { frame as nightFrame, viewFor } from '../src/night-lanterns/framing.ts';
import { planOf } from '../src/night-lanterns/plans.ts';
import { filmOf } from '../src/play/film.ts';
import { frame as tinFrame } from '../src/tin/framing.ts';
import { frameFor } from '../src/white-paper/framing.ts';
import { accidents } from '../town/accidents.ts';
import { boxesOf } from '../town/boxes.ts';
import { layout, type View } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { cornersOf } from '../town/sight.ts';
import { project } from '../town/tap.ts';

const VIEWS: Readonly<Record<string, (width: number, height: number) => View>> = {
  'white-paper': (width, height) => frameFor(layout, width, height).view,
  'night-lanterns': (width, height) => {
    const { view, plate } = planOf(layout, viewFor(width, height));
    return nightFrame(view, plate, width, height).view;
  },
  tin: (width, height) => tinFrame(layout.views, width, height).view,
};
/** Phones on their side, then tablets and desktops. */
const WIDE = [
  [568, 320],
  [667, 375],
  [740, 360],
  [844, 390],
  [932, 430],
  [1024, 768],
  [1280, 800],
  [1920, 1080],
] as const;
/** docs/PLAY.md, "Where things sit on the page": six buttons in a row, and the words below them. */
const BUTTONS = { wide: 264, high: 44 };
const WORDS = { wide: 234, high: 100 };

const boxes = accidents.flatMap((accident) =>
  filmOf(accident)
    .states.filter((_, tick) => tick % 25 === 0)
    .flatMap((state) => boxesOf(layout, momentOf(layout, accident, state))),
);

for (const [look, viewIn] of Object.entries(VIEWS))
  test(`${look} keeps the town out of the corner with the buttons and the words in a wide window`, () => {
    const covered = WIDE.flatMap(([width, height]) => {
      const view = viewIn(width, height);
      return boxes.flatMap((box) => {
        const seen = cornersOf(box).map((corner) => project(view, corner));
        const right = Math.max(...seen.map(([x]) => x));
        const top = Math.min(...seen.map(([, y]) => y));
        return [BUTTONS, WORDS].some(({ wide, high }) => right > width - wide && top < high)
          ? [`${box.piece} at ${width} x ${height}`]
          : [];
      });
    });
    assert.deepEqual([...new Set(covered)], []);
  });
