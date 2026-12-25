import assert from 'node:assert/strict';
import { test } from 'node:test';
import { turned } from '../src/play/dial.ts';
import { learnDial, THERE, TOUCHES_DOWN } from '../tools/dial-step.ts';

const LAST = 12.72;

/** A dial that shows 20 s on some of its degrees. Off them it goes on, and one whole round is worth 20 s or 40 s. */
function dialOf(sweep: number, start: number) {
  return (degrees: number): number => {
    if (sweep === 360) return ((((degrees - start) % 360) + 360) % 360) / 18;
    const turned = degrees - start - sweep / 2;
    const off = turned - 360 * Math.round(turned / 360);
    const half = sweep / 2;
    if (Math.abs(off) <= half) return 10 + (off / sweep) * 20;
    return 10 + Math.sign(off) * 10 * (1 + (Math.abs(off) - half) / (180 - half));
  };
}

/** Turns the hand as tools/browser-player.ts does, and returns the moves it took. */
function movesTo(want: number, from: number, secondAt: (degrees: number) => number): number {
  const next = learnDial();
  let [hand, angle] = [from, TOUCHES_DOWN];
  const at = () => ({ second: secondAt((angle * 180) / Math.PI), far: 0.75 });
  for (let moves = 0; moves < 60; moves++) {
    const gap = want - Number(hand.toFixed(2));
    if (Math.abs(gap) < THERE) return moves;
    const before = at();
    angle += next(gap);
    hand = Math.min(Math.max(hand + turned(before, at()), 0), LAST);
  }
  return Number.POSITIVE_INFINITY;
}

for (const [name, sweep, start] of [
  ['the whole round', 360, 0],
  ['154 degrees, as the fan of white paper on a phone', 154, 103],
  ['100 degrees, as the same fan on a desktop', 100, 163],
] as const)
  test(`the test player stops at any second of a dial that shows its 20 s on ${name}`, () => {
    const slow: string[] = [];
    for (const from of [0, 5, LAST])
      for (let want = 0; want <= LAST; want += 0.1) {
        const moves = movesTo(want, from, dialOf(sweep, start));
        if (moves > 30) slow.push(`from ${from} to ${want.toFixed(1)}: ${moves}`);
      }
    assert.deepEqual(slow, []);
  });
