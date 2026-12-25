import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
import { pick } from '../src/play/pick.ts';
import { PARTS } from '../src/rules/answers.ts';
import type { PartId } from '../src/rules/town.ts';
import { frameFor, holesOn, onDial, spotsIn } from '../src/white-paper/framing.ts';
import { accidents } from '../town/accidents.ts';
import { type Box, boxesOf } from '../town/boxes.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { seen } from '../town/sight.ts';

/** The four windows of docs/PLAY.md, each also with the 44 px bar of a site that hosts the game. */
const WINDOWS = [
  [390, 844],
  [390, 800],
  [390, 664],
  [390, 620],
  [844, 390],
  [844, 346],
  [1280, 800],
  [1280, 756],
] as const;
/** docs/PLAY.md, "What a look must offer": these four stand close together, and accident 3 is won among them. */
const CLOSE: readonly PartId[] = ['signal', 'crane', 'mill', 'flour'];
const APART = 40;
/** The play code takes a finger that comes down nearer than this, in fan radii, as one on the dial. */
const DIAL_ENDS = 1.3;
const moments = accidents.flatMap((accident) => {
  const { states, last } = filmOf(accident);
  return states.slice(0, last).map((state) => momentOf(layout, accident, state));
});

/** The hole as a thing of its own, a little above the part it is in. */
const holeBox = (part: PartId, at: Box['at']): Box => ({
  piece: 'hole',
  part,
  at,
  faces: 0,
  lift: 0,
  roll: 0,
  x: [-0.1, 0.1],
  y: [-0.1, 0.1],
  z: [0.02, 0.03],
});

for (const [width, height] of WINDOWS) {
  const size = `${width} x ${height}`;
  const frame = frameFor(layout, width, height);

  test(`the holes of signal, crane, mill and flour cart are ${APART} px apart before every crash at ${size}`, () => {
    const nearest = new Map<string, number>();
    for (const moment of moments) {
      const { parts } = spotsIn(layout, frame, moment);
      for (const [i, one] of CLOSE.entries())
        for (const other of CLOSE.slice(i + 1)) {
          const far = Math.hypot(parts[one].x - parts[other].x, parts[one].y - parts[other].y);
          const pair = `${one} and ${other}`;
          nearest.set(pair, Math.min(far, nearest.get(pair) ?? far));
        }
    }
    const close = [...nearest]
      .filter(([, far]) => far < APART)
      .map(([pair, far]) => `${pair}: ${far.toFixed(1)}`);
    assert.deepEqual(close, []);
  });

  test(`nothing stands before the holes of signal and crane for long at ${size}`, () => {
    const some = moments.filter((_, i) => i % 25 === 0);
    for (const part of ['signal', 'crane'] as const) {
      const open = some.filter((moment) => {
        const hole = holeBox(part, holesOn(layout, moment)[part]);
        return seen(frame.view, [...boxesOf(layout, moment), hole], (box) => box === hole).share >= 0.5;
      });
      const share = open.length / some.length;
      assert.ok(share >= 0.8, `the ${part}'s is open ${(share * 100).toFixed()}% of the time`);
    }
  });

  test(`16 px off its hole a finger still picks the right part, and never the dial or the screw, at ${size}`, () => {
    const wrong = new Set<string>();
    for (const moment of moments) {
      const { parts, screw } = spotsIn(layout, frame, moment);
      for (const part of PARTS)
        for (let i = 0; i < 16; i++) {
          const { x, y } = parts[part];
          const angle = (i / 16) * 2 * Math.PI;
          const [fx, fy] = [x + 16 * Math.cos(angle), y + 16 * Math.sin(angle)];
          const found = pick(parts, fx, fy);
          if (found !== part) wrong.add(`${part} gives ${found}`);
          if (onDial(frame, fx, fy).far <= DIAL_ENDS) wrong.add(`${part} gives the dial`);
          if (Math.hypot(fx - screw.x, fy - screw.y) < screw.reach) wrong.add(`${part} gives the screw`);
        }
    }
    const tramUnderBridge = ['tram gives bridge', 'bridge gives tram'];
    assert.deepEqual(
      [...wrong].filter((pair) => !tramUnderBridge.includes(pair)),
      [],
    );
  });
}
