import assert from 'node:assert/strict';
import { test } from 'node:test';
import { crashMark, dialSpot, onDial, ROUND } from '../src/night-lanterns/clock.ts';
import { frame, viewFor } from '../src/night-lanterns/framing.ts';
import { standsOff } from '../src/night-lanterns/glows.ts';
import { planOf } from '../src/night-lanterns/plans.ts';
import { HUB } from '../src/play/dial.ts';
import { filmOf } from '../src/play/film.ts';
import { pick } from '../src/play/pick.ts';
import { PARTS } from '../src/rules/answers.ts';
import { accidents } from '../town/accidents.ts';
import { spotsOf } from '../town/holes.ts';
import { layout, type View } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { project } from '../town/tap.ts';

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
  [430, 932],
  [844, 390],
  [667, 375],
  [932, 430],
  [1280, 800],
  [1024, 768],
  [1920, 1080],
] as const;
/** docs/PLAY.md names 70 px for its four windows. In what is smaller, a small phone or a short window that also has a
 * host's bar, the hub alone sets how small the dial may be. */
const least = (width: number, height: number): number =>
  Math.min(width, height) < 390 || (width < height && height < 664) ? 60 : 70;
const moments = accidents.flatMap((accident) => {
  const { states, last } = filmOf(accident);
  return states.slice(0, last).map((state) => momentOf(layout, accident, state));
});

function standsIn(width: number, height: number) {
  const plan = planOf(layout, viewFor(width, height));
  const { view } = frame(plan.view, plan.plate, width, height);
  const [x, y] = project(view, plan.post.at);
  return { view, plan, dial: dialSpot(view, plan.dial), screw: { x, y } };
}
/** docs/PLAY.md, "What a look must offer": what the page keeps for its buttons and its words. */
const isKept = (width: number, height: number, x: number, y: number): boolean =>
  height > width ? y < 64 : x > width - 234 && y < 100;

test('a halo is a flat card, and no camera sees it cut into the stones under its lamp', () => {
  // seven tenths of the way out a halo has a fiftieth of its light left
  const wide = 0.95;
  for (const name of ['phone', 'sideways', 'desktop'] as const) {
    const { at, lookAt } = planOf(layout, name).view;
    const long = Math.hypot(at[0] - lookAt[0], at[1] - lookAt[1], at[2] - lookAt[2]);
    const steep = Math.asin((at[2] - lookAt[2]) / long);
    const lowest = standsOff(wide) * Math.sin(steep) - 0.7 * wide * Math.cos(steep);
    assert.ok(lowest >= 0, `${name}: ${lowest.toFixed(2)} m`);
  }
});

for (const [width, height] of WINDOWS) {
  const size = `${width} x ${height}`;
  const { view, plan, dial, screw } = standsIn(width, height);

  test(`the button to the next accident, which lies on the screw, leaves the dial free at ${size}`, () => {
    // as wide as its words are in Chinese
    const [halfWide, halfHigh] = [48, 23];
    const across = Math.max(Math.abs(dial.x - screw.x) - halfWide, 0);
    const down = Math.max(Math.abs(dial.y - screw.y) - halfHigh, 0);
    const free = Math.hypot(across, down) - dial.reach;
    assert.ok(free >= 1, `${free.toFixed(1)} px`);
    assert.ok(screw.x >= halfWide && screw.y + halfHigh <= height, `${screw.x}, ${screw.y}`);
  });

  test(`the dial and the screw stand clear of the words, of each other and of the edge at ${size}`, () => {
    assert.ok(dial.reach * 2 * HUB >= 44, `the hub is ${dial.reach * 2 * HUB} px`);
    if (Math.min(width, height) < 500)
      assert.ok(dial.reach >= least(width, height), `the dial's radius is ${dial.reach}`);
    for (let i = 0; i < 32; i++) {
      const [c, s] = [Math.cos((i * Math.PI) / 16), Math.sin((i * Math.PI) / 16)];
      const rim = plan.dial.middle.map(
        (v, k) => v + c * (plan.dial.right[k] ?? 0) + s * (plan.dial.up[k] ?? 0),
      );
      for (const [x, y] of [
        project(view, rim as unknown as View['at']),
        [screw.x + 22 * c, screw.y + 22 * s] as const,
      ]) {
        assert.ok(x >= 0 && x <= width && y >= 0 && y <= height, `${x}, ${y} is off the screen`);
        assert.ok(!isKept(width, height, x, y), `${x}, ${y} is under the words`);
      }
    }
    const { far } = onDial(view, plan.dial, screw.x, screw.y);
    assert.ok(far > 1.3, `a finger on the screw is ${far} radii out and turns the dial`);
  });

  test(`the mark of a crash is plain at a glance, wherever it stands on the dial, at ${size}`, () => {
    // the smallest phones have the smaller dial
    const wanted = least(width, height) < 70 ? 18 : 24;
    const { middle, right, up } = plan.dial;
    for (let second = 0; second < ROUND; second += 0.5) {
      const { at, reach } = crashMark(second);
      assert.ok(Math.hypot(...at) - reach > 0.78, 'it covers a number, and they end at three quarters');
      const seen = Array.from({ length: 32 }, (_, i) => {
        const angle = (i * Math.PI) / 16;
        const [x, y] = [at[0] + reach * Math.cos(angle), at[1] + reach * Math.sin(angle)];
        const on = middle.map((m, k) => m + x * (right[k] ?? 0) + y * (up[k] ?? 0));
        return project(view, on as unknown as View['at']);
      });
      const across = [0, 1].map((k) => {
        const all = seen.map((point) => point[k] ?? 0);
        return Math.max(...all) - Math.min(...all);
      });
      assert.ok(Math.min(...across) >= wanted, `at ${second} s it is ${Math.min(...across).toFixed(1)} px`);
      for (const [x, y] of seen) {
        assert.ok(x >= 0 && x <= width && y >= 0 && y <= height, `at ${second} s it is off the screen`);
        assert.ok(!isKept(width, height, x, y), `at ${second} s it is under the words`);
        // the Next button comes only after a save, when the mark is out, so the screw is its only neighbour
        assert.ok(Math.hypot(x - screw.x, y - screw.y) > 22, `at ${second} s it touches the screw`);
      }
    }
  });

  test(`16 px off its hole a finger still picks the right part, and never the dial or the screw, at ${size}`, () => {
    const wrong = new Set<string>();
    for (const moment of moments) {
      const spots = spotsOf(layout, view, moment);
      for (const part of PARTS)
        for (let i = 0; i < 16; i++) {
          const { x, y } = spots[part];
          const angle = (i / 16) * 2 * Math.PI;
          const [fx, fy] = [x + 16 * Math.cos(angle), y + 16 * Math.sin(angle)];
          const found = pick(spots, fx, fy);
          if (found !== part) wrong.add(`${part} gives ${found}`);
          if (onDial(view, plan.dial, fx, fy).far <= 1.3) wrong.add(`${part} gives the dial`);
          if (Math.hypot(fx - screw.x, fy - screw.y) < 48) wrong.add(`${part} gives the screw`);
        }
    }
    const tramUnderBridge = ['tram gives bridge', 'bridge gives tram'];
    assert.deepEqual(
      [...wrong].filter((pair) => !tramUnderBridge.includes(pair)),
      [],
    );
  });
}
