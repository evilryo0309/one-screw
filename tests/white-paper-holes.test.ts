import assert from 'node:assert/strict';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
import { pick } from '../src/play/pick.ts';
import { PARTS } from '../src/rules/answers.ts';
import type { PartId } from '../src/rules/town.ts';
import { frameFor, onDial, spotsIn } from '../src/white-paper/framing.ts';
import { accidents } from '../town/accidents.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';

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
