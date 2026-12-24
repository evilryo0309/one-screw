import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { type Film, filmOf } from '../src/play/film.ts';
import { paceAt, speedUp } from '../src/play/pace.ts';
import { PARTS } from '../src/rules/answers.ts';
import type { PartId } from '../src/rules/town.ts';
import { accidents } from '../town/accidents.ts';

const page = readFileSync(new URL('../docs/PLAY.md', import.meta.url), 'utf8');
const NAMES: Record<string, PartId> = {
  Tram: 'tram',
  'Flour cart': 'flour',
  Boat: 'boat',
  Bridge: 'bridge',
  Crane: 'crane',
  Mill: 'mill',
  Signal: 'signal',
};
const cells = (row: string): string[] =>
  row
    .split('|')
    .slice(1, -1)
    .map((cell) => cell.trim().replaceAll(/\*\*|`/g, ''));

interface Window {
  readonly part: PartId;
  readonly from: number;
  readonly to: number;
  readonly line: string;
  readonly says: string;
}

/** The windows of one accident, as docs/PLAY.md prints them. */
function windowsOf(number: number): Window[] {
  const text = page.split(`### Accident ${number},`)[1]?.split('\n#')[0] ?? '';
  return text.split('\n').flatMap((row) => {
    const [name = '', at = '', says = '', line = ''] = cells(row);
    const part = NAMES[name];
    if (!part) return [];
    const [from = Number.NaN, to = from] = at.split(' to ').map((v) => Math.round(Number(v) * 50));
    return [{ part, from, to, says, line }];
  });
}

const RESULT: Record<string, string> = { same: 'same', saved: 'saved', crash: 'crash' };
const resultOf = (line: string): string => {
  const [first = '', second = ''] = line.split('.');
  return RESULT[first] ?? RESULT[second] ?? 'undone';
};

/** Watches a run from the screw to its end, and returns the real seconds it takes and the fastest beat in it. */
function watch(film: Film, alone: Film, from: number): { real: number; fastestBeat: number } {
  let [hand, speed, frames, fastestBeat] = [from / 50, 0, 0, 0];
  while (hand < film.last / 50) {
    speed = speedUp(speed, paceAt(film, alone, hand), 1 / 60);
    const to = hand + speed / 60;
    if (film.beats.some((tick) => tick > from && hand < tick / 50 && to >= tick / 50))
      fastestBeat = Math.max(fastestBeat, speed);
    hand = to;
    frames++;
  }
  return { real: frames / 60, fastestBeat };
}

for (const [i, accident] of accidents.entries())
  test(`accident ${i + 1} ends as the page says within 12 s, for every part at every moment`, () => {
    const windows = windowsOf(i + 1);
    assert.ok(windows.length > 9, `${windows.length} rows read`);
    const alone = filmOf(accident);
    let screws = 0;
    let longest = 0;
    for (const part of PARTS)
      for (let tick = 0; tick < alone.last; tick++) {
        const rows = windows.filter((row) => row.part === part && row.from <= tick && tick <= row.to);
        assert.equal(rows.length, 1, `${part} at ${tick / 50} stands in ${rows.length} rows`);
        const film = filmOf(accident, { part, tick }, alone);
        const { ending } = film;
        const want = rows[0]?.line ?? '';
        assert.equal(ending.line, want, `${part} at ${tick / 50}`);
        assert.equal(ending.result, resultOf(want), `${part} at ${tick / 50}`);
        const { real, fastestBeat } = watch(film, alone, tick);
        assert.ok(real <= 12, `${part} at ${tick / 50} takes ${real} s`);
        assert.ok(fastestBeat <= 1, `${part} at ${tick / 50} rushes through something`);
        longest = Math.max(longest, real);
        screws++;
      }
    assert.equal(screws, ([636, 668, 366][i] ?? 0) * 7);
    assert.ok(longest > 8, `the longest run takes ${longest} s, so something is not watched`);
  });
