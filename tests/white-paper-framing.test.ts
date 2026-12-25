import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers } from '../src/rules/answers.ts';
import { play } from '../src/rules/play.ts';
import type { PartId } from '../src/rules/town.ts';
import { scaleCard } from '../src/white-paper/fan.ts';
import { frameFor, holesOn, onDial, spotsIn } from '../src/white-paper/framing.ts';
import { accidents } from '../town/accidents.ts';
import { crashSeen, isPlain, leastSeen, OPEN_AT_LEAST } from '../town/judge-view.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { project, tapSize } from '../town/tap.ts';

/** 44 px less than a window: a site that hosts the game has its bar there. */
const HOSTED = [
  [390, 800],
  [390, 620],
  [844, 346],
  [1280, 756],
] as const;
const WINDOWS = [
  ...HOSTED,
  [390, 844],
  [390, 664],
  [360, 640],
  [844, 390],
  [1280, 800],
  [1920, 1080],
] as const;
/** The play code takes a finger that comes down nearer than this, in fan radii, as one on the dial. */
const DIAL_ENDS = 1.3;
/** Half the width of the smallest place that a finger can hit. */
const FINGER = 22;
/** docs/PLAY.md, check 11: a finger may miss a hole by this much. */
const MISSES = 16;
const PARTS: readonly PartId[] = ['tram', 'flour', 'boat', 'bridge', 'crane', 'mill', 'signal'];
const moments = accidents.map((accident) =>
  play(layout, accident).states.map((s) => momentOf(layout, accident, s)),
);

for (const [width, height] of WINDOWS) {
  const name = `${width} x ${height}`;
  const frame = frameFor(layout, width, height);
  const { view, fan } = frame;

  test(`${name}: the fan lies whole inside the window, and a finger can hold it`, () => {
    assert.ok(fan.pixels >= 70, `its radius is ${fan.pixels} px`);
    for (let second = 0; second <= 20; second++) {
      const [x, y] = frame.onFan(second, 1.37);
      assert.ok(x >= 0 && x <= width && y >= 0 && y <= height, `${second} s is at ${x}, ${y}`);
    }
  });

  test(`${name}: the card below the fan has air round it on every side`, () => {
    const { places } = scaleCard(fan.plan, {});
    const turned = (fan.plan.right * Math.PI) / 180;
    const [cos, sin] = [Math.cos(turned) * fan.size, Math.sin(turned) * fan.size];
    for (let i = 0; i < places.length; i += 3) {
      const [px = 0, py = 0, pz = 0] = places.slice(i, i + 3);
      const [ax, ay, az] = fan.at;
      const [x, y] = project(view, [ax + px * cos - py * sin, ay + px * sin + py * cos, az + pz * fan.size]);
      assert.ok(x >= 4 && x <= width - 4 && y >= 4 && y <= height - 4, `a corner is at ${x}, ${y}`);
    }
  });

  test(`${name}: a finger on the fan reads the second below it`, () => {
    for (const far of [0.4, 0.8, 1.2])
      for (const second of [0, 3.3, 10, 12.72, 20]) {
        const [x, y] = frame.onFan(second, far);
        const read = onDial(frame, x, y);
        assert.ok(
          Math.abs(read.second - second) < 0.02 && Math.abs(read.far - far) < 0.01,
          `${read.second}, ${read.far}`,
        );
      }
  });

  test(`${name}: a finger beside either end of the fan holds the hand there`, () => {
    for (const [end, beside] of [
      [0, -0.6],
      [20, 20.6],
    ] as const) {
      const { second, far } = onDial(frame, ...frame.onFan(beside, 0.8));
      assert.ok(Math.abs(second - end) < 1.5 && far < DIAL_ENDS, `${second}, ${far}`);
    }
  });

  test(`${name}: a finger on the screw or on any part is not on the dial`, () => {
    const isOff = (what: string, { x, y }: { x: number; y: number }) => {
      for (let i = 0; i < 8; i++) {
        const angle = (i * Math.PI) / 4;
        const { far } = onDial(frame, x + Math.cos(angle) * FINGER, y + Math.sin(angle) * FINGER);
        assert.ok(far > DIAL_ENDS, `${what} at ${x.toFixed()}, ${y.toFixed()}: ${far.toFixed(2)}`);
      }
    };
    for (const run of moments)
      for (const moment of run.filter((_, tick) => tick % 25 === 0)) {
        const { screw, parts } = spotsIn(layout, frame, moment);
        isOff('the screw', screw);
        for (const part of PARTS) isOff(part, parts[part]);
      }
  });

  test(`${name}: a finger that misses a hole by a little means that part and not the screw beside it`, () => {
    for (const [i, run] of moments.entries())
      for (const [tick, moment] of run.entries()) {
        if (tick % 5) continue;
        const { screw, parts } = spotsIn(layout, frame, moment);
        for (const part of PARTS) {
          const away = Math.hypot(parts[part].x - screw.x, parts[part].y - screw.y);
          assert.ok(
            away >= screw.reach + MISSES,
            `accident ${i + 1}, ${tick / 50} s: ${part} is ${away.toFixed()} px from the screw`,
          );
        }
      }
  });

  test(`${name}: the dial, the screw and every hole take a finger, and every hole is on the screen`, () => {
    for (const run of moments)
      for (const moment of [run[0], run.at(-1)]) {
        if (!moment) throw new Error('no moment');
        const { dial, screw, parts } = spotsIn(layout, frame, moment);
        assert.ok(dial.reach >= 70 && screw.reach >= 44);
        for (const part of PARTS) {
          const { x, y, reach } = parts[part];
          assert.ok(reach >= 44, `${part} reaches ${reach}`);
          assert.ok(x > 0 && x < width && y > 0 && y < height, `${part} is at ${x}, ${y}`);
        }
      }
  });

  test(`${name}: the town keeps out of the place for the buttons`, () => {
    for (const run of moments)
      for (const moment of run.filter((_, i) => i % 50 === 0))
        for (const [part, at] of Object.entries(holesOn(layout, moment))) {
          const [x, y] = project(view, at);
          const free = width < height ? y >= 64 - 4 : x <= width - 234 || y >= 100;
          assert.ok(free, `the hole of the ${part} is at ${x.toFixed()}, ${y.toFixed()}`);
        }
  });
}

for (const [width, height] of [
  [390, 844],
  [844, 390],
  [1280, 800],
] as const)
  test(`${width} x ${height}: the camera shows every crash and every part`, () => {
    const { view } = frameFor(layout, width, height);
    for (const accident of accidents) {
      for (const look of crashSeen(layout, accident, view))
        assert.ok(isPlain(look), `${look.accident}: ${look.part} ${look.share}`);
      for (const look of leastSeen(layout, accident, view, answers(layout, accident)))
        assert.ok(look.share >= OPEN_AT_LEAST, `${look.accident}: ${look.part} ${look.share}`);
    }
    for (const part of PARTS) assert.ok(tapSize(layout, view, part) >= 44, part);
  });

test('on the desktop the late boat and the bridge that it hits are open to the eye', () => {
  const { view } = frameFor(layout, 1280, 800);
  const boat = accidents.find(({ id }) => id === 'the late boat');
  assert.ok(boat);
  const [one, other] = crashSeen(layout, boat, view);
  assert.ok((one?.share ?? 0) >= 0.79 && (other?.share ?? 0) >= 0.9, `${one?.share} ${other?.share}`);
});
