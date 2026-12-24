import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { Spot } from '../src/play/look.ts';
import { pick } from '../src/play/pick.ts';
import { PARTS } from '../src/rules/answers.ts';
import type { PartId } from '../src/rules/town.ts';

const far: Spot = { x: 1000, y: 1000, reach: 44 };
const spots = (some: Partial<Record<PartId, Spot>>) =>
  Object.fromEntries(PARTS.map((part) => [part, some[part] ?? far])) as Record<PartId, Spot>;

const two = spots({ tram: { x: 100, y: 100, reach: 60 }, bridge: { x: 160, y: 100, reach: 44 } });

test('the part whose hole is nearest wins', () => {
  assert.equal(pick(two, 120, 100), 'tram');
  assert.equal(pick(two, 140, 100), 'bridge');
});

test('a finger outside the reach of every part picks nothing', () => {
  assert.equal(pick(two, 100, 161), undefined);
  assert.equal(pick(two, 100, 159), 'tram');
  assert.equal(pick(two, 205, 100), undefined);
});

test('a lit part gives way only to a hole that is 8 px nearer', () => {
  assert.equal(pick(two, 133, 100, 'tram'), 'tram');
  assert.equal(pick(two, 135, 100, 'tram'), 'bridge');
  assert.equal(pick(two, 127, 100, 'bridge'), 'bridge');
  assert.equal(pick(two, 125, 100, 'bridge'), 'tram');
});

test('a lit part goes out when the finger leaves its reach', () => {
  assert.equal(pick(two, 100, 162, 'tram'), undefined);
});
