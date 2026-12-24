import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { filmOf } from '../src/play/film.ts';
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

for (const [i, accident] of accidents.entries())
  test(`accident ${i + 1} ends as the page says, for every part at every moment`, () => {
    const windows = windowsOf(i + 1);
    assert.ok(windows.length > 9, `${windows.length} rows read`);
    const alone = filmOf(accident);
    let screws = 0;
    for (const part of PARTS)
      for (let tick = 0; tick < alone.last; tick++) {
        const rows = windows.filter((row) => row.part === part && row.from <= tick && tick <= row.to);
        assert.equal(rows.length, 1, `${part} at ${tick / 50} stands in ${rows.length} rows`);
        const { ending } = filmOf(accident, { part, tick }, alone);
        const want = rows[0]?.line ?? '';
        assert.equal(ending.line, want, `${part} at ${tick / 50}`);
        assert.equal(ending.result, resultOf(want), `${part} at ${tick / 50}`);
        screws++;
      }
    assert.equal(screws, ([636, 668, 366][i] ?? 0) * 7);
  });
